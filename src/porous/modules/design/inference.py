"""Prepare bounded local inference and import only per-sample CIF files."""

import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path

from ase import Atoms
from pymatgen.core import Structure

from porous.contracts import num, text
from porous.core.results import register
from porous.modules.engines import require
from porous.modules.util.comm import prepare
from porous.modules.util.common import dump, token

from .candidates import publish

RUNNER = Path(__file__).with_name("runner.py")
TASKS = {
    "mofflow2": ["known_blocks", "unconditional", "conditional"],
    "mofdiff": ["unconditional", "optimize"],
}


def config(name):
    def setting(key):
        var = name.upper() + "_" + key
        path = Path(os.environ.get(var, ""))
        require(
            path.is_absolute() and path.exists(),
            "Configure " + var + " with an absolute path.",
            "CAPABILITY_UNAVAILABLE",
        )
        return path

    root = setting("ROOT")
    python = setting("PYTHON")
    require(
        python.is_file() and os.access(python, os.X_OK),
        "Model interpreter missing.",
        "CAPABILITY_UNAVAILABLE",
    )
    return root, python


@lru_cache(maxsize=64)
def checksum(path, mtime, ctime, size):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def identity(name):
    root, python = config(name)
    files = [python, RUNNER]
    modes = []
    predictors = []
    if name == "mofflow2":
        common = [
            root / "data/metals/gen/metal_lib_train.pkl",
            root / "models/flow_module.py",
            root / "data/sampler.py",
            root / "data/dataset_gen.py",
        ]
        for model in ("gen", "csp"):
            folder = root / "logs" / model / "sp_module"
            assets = [*common, folder / "ckpt.pt", folder / "config.yaml"]
            if all(f.is_file() for f in assets):
                predictors.append(model)
                files.extend(assets)
        if predictors:
            modes.append("known_blocks")
        for mode, subdir in zip(TASKS[name][1:], ["gen/seq_module_uncond", "gen/seq_module_cond"]):
            paths = [
                *common,
                root / "logs" / subdir / "ckpt.pt",
                root / "logs" / subdir / "config.yaml",
            ]
            paths.extend(
                [
                    root / "logs/gen/sp_module/ckpt.pt",
                    root / "logs/gen/sp_module/config.yaml",
                    root / "data/seqs/vocab.json",
                    root / "models/seq_module.py",
                ]
            )
            if all(p.is_file() for p in paths):
                modes.append(mode)
                files.extend(paths)
    else:
        model = root / "pretrained/mofdiff_ckpt"
        ckpts = [*model.glob("*epoch*.ckpt"), *model.glob("state_dict.pt")]
        cache = root / "pretrained/bb_emb_space.pt"
        paths = [
            cache if cache.is_file() else root / "pretrained/bb_compact.npz",
            root / "pretrained/bbencoder_ckpt/hparams.yaml",
            root / "pretrained/bbencoder_ckpt/type_mapper.pt",
            *(root / "pretrained/bbencoder_ckpt").glob("*.pt"),
            *(root / "pretrained/bbencoder_ckpt").glob("*epoch*.ckpt"),
            root / "mofdiff/scripts/sample.py",
            root / "mofdiff/scripts/assemble.py",
            model / "hparams.yaml",
            model / "lattice_scaler.pt",
            *model.glob("*.pt"),
            *ckpts,
        ]
        encoder = root / "pretrained/bbencoder_ckpt"
        has_encoder = (encoder / "state_dict.pt").is_file() or any(encoder.glob("*epoch*.ckpt"))
        if ckpts and has_encoder and all(p.is_file() for p in paths):
            files.extend(paths)
            modes.append("unconditional")
            dataset = root / "data/MetalOxo.lmdb"
            script = root / "mofdiff/scripts/optimize.py"
            if dataset.is_file() and script.is_file() and cache.is_file():
                modes.append("optimize")
                files.extend([dataset, script])
    require(
        modes,
        "Missing checkpoint, configuration or matched model data for " + name,
        "CAPABILITY_UNAVAILABLE",
    )
    checks = []
    for p in sorted(set(files)):
        stat = p.stat()
        checks.append((str(p), checksum(p, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size)))
    return {
        "name": name,
        "modes": modes,
        "structure_predictors": predictors,
        "fingerprint": token([name, modes, checks]),
        "gpu_required": True,
        "runtime": "Files detected. GPU and model execution require a confirmed job.",
    }


def plan(app, args, name):
    mode = args["mode"]
    require(
        ("sequence" in args) == (mode == "known_blocks"),
        "Only known_blocks accepts a model-native sequence.",
    )
    if "sequence" in args:
        seq = args["sequence"]
        require(
            seq.count("<SEP>") == 1 and all(part.strip() for part in seq.split("<SEP>")),
            "Supply metal and linker tokens.",
        )
    require(
        ("target_mmol_g" in args) == (mode in ("conditional", "optimize")),
        "Supply CO2 vacuum-swing capacity in mmol/g only for conditional generation or optimization.",
    )
    info = identity(name)
    require(
        mode in info["modes"],
        "No matching checkpoint and data for this task.",
        "CAPABILITY_UNAVAILABLE",
    )
    params = dict(args)
    if name == "mofflow2":
        require(
            mode == "known_blocks" or "predictor" not in args,
            "Explicit predictor applies to known_blocks only.",
        )
        chosen = args.get("predictor", "csp" if mode == "known_blocks" else "gen")
        require(
            chosen in info["structure_predictors"],
            "Selected predictor is unavailable. Explicitly choose a supported predictor.",
            "CAPABILITY_UNAVAILABLE",
        )
        params["structure_checkpoint"] = chosen + "/sp_module"
    if "target_mmol_g" in args:
        params["property"] = "CO2 working_capacity_vacuum_swing [mmol/g]"
    bundle = {"name": name, "parameters": params, "fingerprint": info["fingerprint"]}
    p = {
        "engine": {"name": name, "version": "sha256:" + info["fingerprint"]},
        "parameters": params,
        "input_uri": app.save(bundle),
        "executable_sha256": info["fingerprint"],
        "template": None,
        "unit_cells": None,
        "resources": {"backend": "local_gpu", "gpu_required": True},
        "limits": [
            "Unrelaxed candidates only. Target is a model input, never an adsorption result."
        ],
        "budget": {"max_engine_seconds": args["timeout_s"], "samples": args["count"], "gpus": 1},
        "stages": [{"id": "local", "method": mode, "depends_on": []}],
    }
    return prepare(app, {}, name + "_generate", (p, {}))


def install(app, name):
    fields = {
        "mode": text("Native model task", *TASKS[name]),
        "count": num("Candidates", 1, 32, "integer"),
        "seed": num("Random seed", 0, 2**31 - 1, "integer"),
        "timeout_s": num("Total seconds", 1, 3600, "integer"),
    }
    optional = {"target_mmol_g": num("CO2 vacuum swing working capacity in mmol/g", 0, 100)}
    if name == "mofflow2":
        optional["predictor"] = text(
            "Known-block checkpoint: csp (default) or explicitly selected generation predictor",
            "gen",
            "csp",
        )
        optional["sequence"] = dict(
            text("Exact model-native metal tokens <SEP> linker SMILES"), maxLength=2048
        )
    register(
        app,
        name + "_generate",
        "Prepare local GPU inference. Confirm via submit_job. A requested target is not a prediction.",
        dict(fields, **optional),
        list(fields),
        lambda app, a: plan(app, a, name),
        True,
    )


def materialize(app, folder, bundle):
    root, python = config(bundle["name"])
    (folder / "request.json").write_text(dump(bundle))
    return [str(python), str(RUNNER), str(root)]


def collect(app, folder, bundle):
    rows = []
    seen = set()
    for index in range(bundle["parameters"]["count"]):
        f = folder / f"sample_{index}.cif"
        row = {"index": index, "status": "failed"}
        try:
            require(
                f.is_file() and not f.is_symlink() and f.stat().st_size <= 8 * 1024**2,
                "Sample absent or invalid after decoding/assembly.",
            )
            raw = f.read_text()
            row["raw_uri"] = app.save({"cif": raw})
            s = Structure.from_str(raw, fmt="cif", primitive=False)
            require(s.is_ordered, "Disordered output.")
            a = Atoms(
                [site.specie.symbol for site in s],
                positions=s.cart_coords,
                cell=s.lattice.matrix,
                pbc=True,
            )
            mapping = folder / f"sample_{index}.json"
            if bundle["name"] == "mofflow2":
                require(
                    mapping.is_file() and not mapping.is_symlink(),
                    "Missing decoded building block map.",
                )
                block_map = json.loads(mapping.read_text())
                require(
                    sum(block_map["atoms_per_block"]) == len(a),
                    "Cannot reconcile block atom counts.",
                )
                if bundle["parameters"]["mode"] == "known_blocks":
                    require(
                        block_map["sequence"] == bundle["parameters"]["sequence"],
                        "Wrong block sequence.",
                    )
                row["block_mapping_uri"] = app.save(block_map)
            row.update(
                publish(
                    app,
                    a,
                    dict(bundle, index=index, block_mapping_uri=row.get("block_mapping_uri")),
                )
            )
            sid = row["structure_model_id"]
            row["duplicate"] = sid in seen
            seen.add(sid)
        except Exception as exc:  # noqa: BLE001 - keep independent sample failures local
            row["reason"] = str(exc)[:220]
        rows.append(row)
    summary = {
        "requested": len(rows),
        "decoded": sum("raw_uri" in r for r in rows),
        "registered": sum("structure_model_id" in r for r in rows),
        "periodic": sum(any(r.get("periodic_dimensions", [])) for r in rows),
        "candidates": sum(r["status"] == "candidate" for r in rows),
        "rejected": sum(r["status"] == "rejected_geometry" for r in rows),
        "review": sum(r["status"] == "review_connectivity" for r in rows),
        "unique_exact": len(seen),
        "samples_uri": app.save({"samples": rows}),
    }
    summary["failed"] = len(rows) - summary["registered"]
    return summary
