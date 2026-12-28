"""Pack a prepared RASPA3 or Zeo++ job into one JSON example. No engine is run."""

import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def collect(folder, description=None):
    configs = [folder / f for f in ("simulation.json", "zeopp.json") if (folder / f).is_file()]
    if not configs and (folder / "request.json").is_file():
        configs = [folder / "request.json"]
    if len(configs) != 1:
        raise ValueError("Provide one simulation.json or Zeo++ input")
    config = configs[0]
    params = read(config)
    if config.name == "simulation.json":
        engine = "raspa3"
        system, = params["Systems"]
        if system["Type"] != "Framework" or not params["Components"]:
            raise ValueError("Expected one framework and at least one component")
        name = system["Name"].removesuffix(".cif")
        filename = name + ".cif"
        if not description:
            gases = "/".join(g["Name"] for g in params["Components"])
            conditions = [f"{system[k]} {unit}" for k, unit in
                          (("ExternalTemperature", "K"), ("ExternalPressure", "Pa")) if k in system]
            state = " at " + ", ".join(conditions) if conditions else ""
            description = f"RASPA3 {params['SimulationType']} simulation of {gases} in {name}{state}."
    else:
        engine = "zeopp"
        if config.name == "request.json":
            if params["args"]["engine"] != "zeopp" or not params["tool"].startswith("pore_"):
                raise ValueError("Expected a Zeo++ pore analysis request")
            args = {k: v for k, v in params["args"].items() if k not in ("structure_model_id", "engine")}
            params = {"tool": params["tool"], "args": args}
            filename = "input.cif"
        else:
            if isinstance(params, dict):
                params = params["arguments"]
            if not isinstance(params, list) or not params or not all(isinstance(x, str) for x in params):
                raise ValueError("Expected an array of Zeo++ arguments ending in a CIF")
            filename = params[-1]
        if not description:
            operation = params["tool"] if isinstance(params, dict) else " ".join(params[:-1])
            description = f"Zeo++ analysis of {filename} using {operation}."

    cif = folder / filename
    if cif.name != filename or cif.suffix.lower() != ".cif" or cif.resolve().parent != folder.resolve():
        raise ValueError("Use a local CIF filename")
    lines = cif.read_text(encoding="utf-8-sig").splitlines()
    if not any(line.lower().startswith("data_") for line in lines):
        raise ValueError("Missing CIF data block")
    if not description.strip():
        raise ValueError("Description cannot be blank")
    case = {"description": description.strip(), "engine": engine}

    # Reference a packaged model only when its local parameter files actually match.
    library = Path(__file__).resolve().parents[1] / "src/porous/data"
    if engine == "raspa3" and (library / "manifest.json").exists():
        files = read(library / "manifest.json").get(name, {}).get("files", {})
        required = ["force_field.json", *(gas["Name"] + ".json" for gas in params["Components"])]
        if all(f in files and (folder / f).is_file()
               and read(folder / f) == read(library / files[f]["file"]) for f in required):
            case["model"] = name
    return {**case, "input": params, "stru": lines}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("-d", "--description", help="Research goal and conditions")
    parser.add_argument("-o", "--output", type=Path, help="New JSON file (default: <folder>-data.json)")
    args = parser.parse_args()
    try:
        example = collect(args.folder, args.description)
        output = args.output or Path(args.folder.resolve().name + "-data.json")
        raw = json.dumps([example], indent=2, ensure_ascii=False, allow_nan=False)
        with output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(raw + "\n")
        print(output)
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        parser.error(str(exc))
