"""Standalone model interpreter entry point. Never import torch in the MCP service."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def invoke(root, module, *args):
    subprocess.run([sys.executable, "-m", module, *map(str, args)], cwd=root, check=True)


def link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.symlink_to(src)


def flow(root, out, p):
    import random

    import hydra
    import numpy as np
    import torch
    from data.dataset_gen import MOFGenDataset
    from data.sampler import Sampler
    from models.flow_module import FlowModule
    from omegaconf import OmegaConf
    from utils.pyg_data import MOFDataLoader

    torch.manual_seed(p["seed"])
    np.random.seed(p["seed"])
    random.seed(p["seed"])
    torch.set_float32_matmul_precision("high")

    def multiply(expr):
        left, right = expr.split("*")
        return int(left) * int(right)

    OmegaConf.register_new_resolver("eval", multiply, replace=True)

    def config(subdir, name):
        folder = root / "logs" / subdir
        with hydra.initialize_config_dir(version_base=None, config_dir=str(root / "configs")):
            cfg = hydra.compose(config_name=name)
        OmegaConf.set_struct(cfg, False)
        cfg = OmegaConf.merge(cfg, OmegaConf.load(folder / "config.yaml"))
        cfg.inference.ckpt_path = str(folder / "ckpt.pt")
        cfg.inference.seed = p["seed"]
        return cfg

    n = p["count"]
    known = p["mode"] == "known_blocks"
    seq_path = out / "sequences.json"
    if known:
        seqs = [p["sequence"]] * n
    else:
        from data.tokenizer import SmilesTokenizer
        from models.seq_module import MOFSequenceModule
        from x_transformers import XLAutoregressiveWrapper

        cond = p["mode"] == "conditional"
        cfg = config("gen/seq_module_cond" if cond else "gen/seq_module_uncond", "inference_seq")
        if bool(cfg.model.get("conditional", False)) != cond:
            raise ValueError("Wrong sequence checkpoint type")
        tokenizer = SmilesTokenizer()
        tokenizer.load_vocab(str(root / "data/seqs/vocab.json"))
        module = (
            MOFSequenceModule.load_from_checkpoint(
                cfg.inference.ckpt_path, cfg=cfg, tokenizer=tokenizer
            )
            .cuda()
            .eval()
        )
        vocab = tokenizer.vocab
        wrapper = XLAutoregressiveWrapper(module.model, ignore_index=-100, pad_value=vocab["<PAD>"])
        seqs = []
        with torch.no_grad():
            for start in range(0, n, 4):
                size = min(n - start, 4)
                context = None
                if cond:
                    target = torch.full(
                        (size, 1), p["target_mmol_g"], device="cuda", dtype=torch.float32
                    )
                    context = (module.prop_linear(target) + module.prop_fourier(target)).unsqueeze(
                        1
                    )
                tokens = wrapper.generate(
                    torch.full((size, 1), vocab["<BOS>"], device="cuda", dtype=torch.long),
                    mask=None,
                    seq_len=cfg.model.max_seq_len,
                    eos_token=vocab["<EOS>"],
                    temperature=cfg.inference.temperature,
                    context=context,
                )
                seqs.extend("".join(tokenizer.decode(row.tolist())) for row in tokens)
        del wrapper, module
        torch.cuda.empty_cache()
    seq_path.write_text(json.dumps(seqs))
    ds = MOFGenDataset(
        metal_lib_path=str(root / "data/metals/gen/metal_lib_train.pkl"),
        mof_seqs_path=str(seq_path),
    )
    if not len(ds):
        raise ValueError("No compatible sequence or metal template")
    loader = MOFDataLoader(
        ds, batch_size=min(n, 4), exclude_keys=["rotable_atom_mask"], num_workers=0
    )
    cfg = config(p["structure_checkpoint"], "inference")
    cfg.inference.task = "gen"
    cfg.inference.num_devices = 1
    model = FlowModule.load_from_checkpoint(cfg.inference.ckpt_path, cfg=cfg).cuda().eval().model
    sampler = Sampler(cfg)
    with torch.no_grad():
        for batch in loader:
            units = batch.to_data_list()
            batch = batch.to("cuda")
            coords, lattice = sampler.sample(
                batch=batch, init_coords=batch.init_coords, model=model
            )
            sizes = batch.num_atoms.cpu().reshape(-1).tolist()
            write_samples(
                out,
                seqs,
                units,
                coords[-1].cpu().split(sizes),
                batch.atom_types.cpu().split(sizes),
                lattice[-1].cpu(),
            )


def write_samples(out, seqs, units, coords, species, cells):
    import torch
    from pymatgen.core import Lattice, Structure
    from pymatgen.io.cif import CifWriter

    for xyz, numbers, cell, unit in zip(coords, species, cells, units, strict=True):
        i = int(unit.data_idx)
        if not 0 <= i < len(seqs) or (out / f"sample_{i}.cif").exists():
            raise ValueError("Invalid sample identifier")
        try:
            if not torch.equal(numbers, unit.atom_types.cpu()) or int(unit.bb_num_vec.sum()) != len(
                numbers
            ):
                raise ValueError("Block atom mapping changed")
            s = Structure(
                Lattice.from_parameters(*cell.tolist()),
                numbers.tolist(),
                xyz.tolist(),
                coords_are_cartesian=True,
            )
            (out / f"sample_{i}.json").write_text(
                json.dumps({"sequence": seqs[i], "atoms_per_block": unit.bb_num_vec.tolist()})
            )
            tmp = out / f".partial_{i}.cif"
            tmp.write_text(str(CifWriter(s)))
            tmp.replace(out / f"sample_{i}.cif")
        except Exception as exc:  # noqa: BLE001 - keep independent sample failures local
            print("Invalid sample", i, exc, flush=True)


def compact_sample(root, out, p):
    """Read a packed npz building-block library without unpickling its contents."""
    import random

    import numpy as np
    import torch
    from mofdiff.common.atomic_utils import arrange_decoded_mofs, mof2cif_with_bonds
    from mofdiff.common.eval_utils import load_mofdiff_model
    from mofdiff.scripts.assemble import assemble_one
    from scipy.spatial import KDTree
    from torch_geometric.data import Data

    with np.load(root / "pretrained/bb_compact.npz", allow_pickle=False) as archive:
        arrays = {
            k: archive[k]
            for k in (
                "cell",
                "frac_coords",
                "atom_types",
                "is_anchor",
                "edge_index",
                "all_bb_emb",
                "bb_num_atoms",
                "bb_num_edges",
            )
        }
    atoms = np.r_[0, np.cumsum(arrays["bb_num_atoms"])]
    edges = np.r_[0, np.cumsum(arrays["bb_num_edges"])]

    class Blocks:
        def __len__(self):
            return len(atoms) - 1

        def __getitem__(self, i):
            sl = slice(atoms[i], atoms[i + 1])
            n = int(sl.stop - sl.start)
            return Data(
                num_nodes=n,
                num_atoms=n,
                fp=torch.zeros(1),
                cell=torch.tensor(arrays["cell"][i], dtype=torch.float32).reshape(3, 3),
                frac_coords=torch.tensor(arrays["frac_coords"][sl], dtype=torch.float32),
                atom_types=torch.tensor(arrays["atom_types"][sl], dtype=torch.long),
                is_anchor=torch.tensor(arrays["is_anchor"][sl], dtype=torch.bool),
                edge_index=torch.tensor(
                    arrays["edge_index"][:, edges[i] : edges[i + 1]], dtype=torch.long
                ),
            )

    n = p["count"]
    seed = p["seed"]
    torch.manual_seed(seed)
    random.seed(seed)
    np.random.seed(seed)
    model, _, encoder = load_mofdiff_model(root / "pretrained/mofdiff_ckpt")
    del encoder
    model = model.cuda().eval()
    tree = KDTree(arrays["all_bb_emb"])
    print("Block count", len(Blocks()), flush=True)
    z = torch.randn(n, model.hparams.latent_dim, generator=torch.Generator().manual_seed(seed))
    with torch.no_grad():
        prediction = model.sample(n, z.cuda(), save_freq=False)
    mofs = arrange_decoded_mofs({k: v.cpu() for k, v in prediction.items()}, tree, Blocks())
    for i, mof in enumerate(mofs):
        try:
            assembled = assemble_one(mof.detach().cpu(), verbose=False)
            if assembled is None:
                raise ValueError("Infeasible connection counts")
            tmp = out / f".partial_{i}.cif"
            mof2cif_with_bonds(assembled, tmp)
            tmp.replace(out / f"sample_{i}.cif")
        except Exception as exc:  # noqa: BLE001 - keep independent sample failures local
            print("Failed assembly", i, exc, flush=True)


def diffusion(root, out, p):
    if p["mode"] == "unconditional" and not (root / "pretrained/bb_emb_space.pt").is_file():
        return compact_sample(root, out, p)
    model = out / "model"
    for path in (root / "pretrained/mofdiff_ckpt").iterdir():
        if path.is_file():
            link(path, model / path.name)
    options = [
        "--model_path",
        model,
        "--bb_cache_path",
        root / "pretrained/bb_emb_space.pt",
        "--n_samples",
        p["count"],
        "--batch_size",
        p["count"],
        "--seed",
        p["seed"],
    ]
    if p["mode"] == "optimize":
        invoke(
            root,
            "mofdiff.scripts.optimize",
            *options,
            "--data_path",
            root / "data/MetalOxo.lmdb",
            "--property",
            "working_capacity_vacuum_swing [mmol/g]",
            "--target_v",
            p["target_mmol_g"],
        )
    else:
        invoke(root, "mofdiff.scripts.sample", *options)
    (samples,) = model.glob("*/samples.pt")
    invoke(root, "mofdiff.scripts.assemble", "--input", samples)
    for i in range(p["count"]):
        path = samples.parent / "cif" / f"sample_{i}.cif"
        if path.is_file():
            tmp = out / f".partial_{i}.cif"
            shutil.copyfile(path, tmp)
            tmp.replace(out / path.name)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    out = Path.cwd()
    cfg = json.loads((out / "request.json").read_text())
    os.environ.update(
        PROJECT_ROOT=str(root),
        PYTHONPATH=str(root),
        WANDB_MODE="disabled",
        CUDA_VISIBLE_DEVICES=os.getenv("CUDA_VISIBLE_DEVICES", "0").split(",")[0],
    )
    sys.path.insert(0, str(root))
    (flow if cfg["name"] == "mofflow2" else diffusion)(root, out, cfg["parameters"])
