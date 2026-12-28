"""Read prepared inputs without executing simulation commands."""

from hashlib import sha256
from functools import lru_cache
from io import StringIO
import json
import math
from pathlib import Path
import re

from benchmark.v2.catalog import check, parse


def digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    return sha256(raw).hexdigest()


def text(value):
    return isinstance(value, str) and bool(value.strip())


def positive(value):
    return type(value) in (int, float) and 0 < value < math.inf


def raspa(data, stem):
    check(isinstance(data, dict), "expected a RASPA3 JSON object")
    systems, gases = data.get("Systems"), data.get("Components")
    check(isinstance(systems, list) and len(systems) == 1, "require one framework system")
    system = systems[0]
    check(isinstance(system, dict) and system.get("Type") == "Framework"
          and system.get("Name") in (stem, stem + ".cif"), "framework/CIF mismatch")
    check(data.get("SimulationType") in ("MonteCarlo", "MolecularDynamics"), "unsupported simulation")
    check(isinstance(gases, list) and gases, "missing components")
    check(all(isinstance(g, dict) and text(g.get("Name")) for g in gases), "invalid component")
    check(len({g["Name"] for g in gases}) == len(gases), "duplicate component")
    temperature = system.get("ExternalTemperature")
    check(positive(temperature), "invalid temperature")
    conditions = {"temperature_K": temperature, "components": [g["Name"] for g in gases]}
    if "ExternalPressure" in system:
        check(positive(system["ExternalPressure"]), "invalid pressure")
        conditions["pressure_Pa"] = system["ExternalPressure"]
    if "NumberOfUnitCells" in system:
        cells = system["NumberOfUnitCells"]
        check(isinstance(cells, list) and len(cells) == 3
              and all(type(n) is int and n > 0 for n in cells), "invalid replication")
    for key in ("CutOffVDW", "CutOffCoulomb"):
        if key in system:
            check(positive(system[key]), "invalid cutoff")
    for key in ("NumberOfCycles", "NumberOfInitializationCycles"):
        if key in data:
            check(type(data[key]) is int and data[key] >= 0, "invalid cycle count")
    if any("MolFraction" in g for g in gases) or (len(gases) > 1 and "pressure_Pa" in conditions):
        fractions = [g.get("MolFraction") for g in gases]
        check(all(positive(x) and x <= 1 for x in fractions)
              and abs(sum(fractions) - 1) <= 1e-12, "invalid gas fractions")
        conditions["mole_fractions"] = fractions
    return conditions


def zeopp(argv, filename):
    if isinstance(argv, dict):
        tool, args = argv.get("tool"), argv.get("args")
        check(isinstance(args, dict) and args.get("engine") == "zeopp" and filename == "input.cif",
              "expected a Zeo++ request and input.cif")
        flags = {"pore_geometry": ["-res"], "pore_surface_volume": ["-sa", "-vol"],
                 "pore_size_distribution": ["-psd"]}
        check(tool in flags, "unsupported geometry request")
        settings = {}
        if tool != "pore_geometry":
            r = args["probe"]["radius_angstrom"]
            n = args.get("engine_options", {}).get("zeopp", {}).get("sampling_points", 10000)
            check(positive(r) and type(n) is int and n > 0, "invalid radius or samples")
            settings = dict(channel_radius_A=r, probe_radius_A=r, sampling_points=n)
        if tool == "pore_size_distribution":
            check(args.get("bin_width_angstrom", 0.1) == 0.1, "unsupported PSD bin width")
        return {"high_accuracy": True, "operations": {flag: settings for flag in flags[tool]}}
    check(isinstance(argv, list) and len(argv) >= 3 and all(map(text, argv))
          and argv[-1] == filename, "expected Zeo++ arguments ending with the CIF name")
    high = argv[0] == "-ha"
    i = int(high)
    operations = {}
    while i < len(argv) - 1:
        flag = argv[i]
        check(flag in ("-res", "-sa", "-vol", "-psd") and flag not in operations,
              "unsupported or repeated Zeo++ option")
        i += 1
        settings = {}
        if flag != "-res":
            check(i + 3 < len(argv) - 1, "missing Zeo++ arguments")
            channel, probe, count = float(argv[i]), float(argv[i+1]), int(argv[i+2])
            check(0 <= channel < math.inf and 0 <= probe < math.inf and count > 0,
                  "invalid probe or sampling count")
            settings = dict(channel_radius_A=channel, probe_radius_A=probe, sampling_points=count)
            i += 3
        check(i < len(argv)-1 and not argv[i].startswith("-"), "missing output name")
        operations[flag] = settings
        i += 1
    return {"high_accuracy": high, "operations": operations}


@lru_cache(maxsize=8)
def validate_cif(cif):
    from ase.io import read

    check(sum(line.strip().lower().startswith("data_") for line in cif.splitlines()) == 1,
          "require a single CIF block")
    try:
        atoms = read(StringIO(cif), format="cif")
    except Exception as exc:
        raise ValueError("cannot parse the CIF structure") from exc
    check(len(atoms) and atoms.cell.rank == 3 and positive(float(atoms.get_volume()))
          and all(math.isfinite(x) for x in atoms.positions.flat), "invalid periodic structure")


def make_record(filename, cif, material, engine, data, source, license_id, description=None,
                reference_id=None, files=None):
    check(text(filename) and filename.lower().endswith(".cif") and "/" not in filename
          and "\\" not in filename and text(cif), "invalid CIF")
    check(material in ("mof", "cof") and text(source) and text(license_id), "missing provenance")
    check(description is None or text(description), "invalid description")
    check(reference_id is None or text(reference_id), "invalid reference")
    validate_cif(cif)
    if engine == "raspa3":
        conditions = raspa(data, Path(filename).stem)
    elif engine == "zeopp":
        conditions = zeopp(data, filename)
    else:
        check(engine == "structure" and data is None, "invalid engine or structure record")
        conditions = {}
    checksum = sha256(cif.encode()).hexdigest()
    if files is None:
        files = {}
    check(isinstance(files, dict), "expected file hashes")
    allowed = ({"force_field.json", *(name + ".json" for name in conditions["components"])}
               if engine == "raspa3" else set())
    check(files.keys() <= allowed and all(re.fullmatch("[0-9a-f]{64}", v) for v in files.values()),
          "invalid input file inventory")
    identity = digest([checksum, engine, data, files])
    return dict(id=identity, status="unreviewed", source=source, license=license_id,
                description=description, reference_id=reference_id, material_class=material,
                structure=dict(filename=filename, sha256=checksum, cif=cif),
                engine=engine, input=data, conditions=conditions, input_hashes=files)


def validate_records(bundle):
    check(isinstance(bundle, dict) and set(bundle) == {"version", "records", "sha256"}
          and bundle["version"] == "jobs-v1", "invalid dataset version")
    rows = bundle["records"]
    check(isinstance(rows, list) and rows and digest(rows) == bundle["sha256"], "invalid dataset hash")
    seen = set()
    materials = {}
    for row in rows:
        s = row["structure"]
        expected = make_record(s["filename"], s["cif"], row["material_class"], row["engine"],
                               row["input"], row["source"], row["license"], row["description"],
                               row["reference_id"], row["input_hashes"])
        if "also_from" in row:
            aliases = row["also_from"]
            check(isinstance(aliases, list) and aliases, "empty source list")
            origins = {(row["source"], row["reference_id"])}
            for alias in aliases:
                check(isinstance(alias, dict) and set(alias) == {"source", "reference_id"},
                      "invalid source metadata")
                name, ref = alias["source"], alias["reference_id"]
                check(text(name) and (ref is None or text(ref)) and (name, ref) not in origins,
                      "invalid or duplicate source")
                origins.add((name, ref))
            expected["also_from"] = aliases
        check(digest(row) == digest(expected), "inconsistent structure, input or metadata")
        check(row["id"] not in seen, "duplicate record")
        seen.add(row["id"])
        check(materials.setdefault(s["sha256"], row["material_class"]) == row["material_class"],
              "conflicting material classes")
    return len(rows)


def collect(directory, material, source, license_id, description=None, reference_id=None, cif=None):
    files = [directory / cif] if cif else sorted(directory.glob("*.cif"))
    check(len(files) == 1, "select one CIF using --cif")
    path = files[0]
    check(path.resolve().parent == directory.resolve(), "CIF outside job directory")
    candidates = [(name, directory / file) for name, file in (
        ("raspa3", "simulation.json"), ("zeopp", "zeopp.json")) if (directory / file).exists()]
    if not candidates and (directory / "request.json").exists() and path.name == "input.cif":
        candidates.append(("zeopp", directory / "request.json"))
    check(len(candidates) <= 1, "ambiguous job directory")
    hashes = {}
    engine, data = "structure", None
    if candidates:
        engine, config = candidates[0]
        check(config.resolve().parent == directory.resolve(), "input outside job directory")
        data = parse(config.read_text("utf8"))
        if engine == "raspa3":
            names = raspa(data, path.stem)["components"]
            for name in ["force_field", *names]:
                check("/" not in name and "\\" not in name, "unsafe component filename")
                file = directory / (name + ".json")
                if file.exists():
                    check(file.resolve().parent == directory.resolve(), "input outside job directory")
                    hashes[file.name] = sha256(file.read_bytes()).hexdigest()
        if engine == "zeopp" and isinstance(data, dict) and "arguments" in data:
            data = data["arguments"]
    return make_record(path.name, path.read_bytes().decode("utf8"), material, engine, data,
                       source, license_id, description, reference_id, hashes)
