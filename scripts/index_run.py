"""Read-only indexing of one evidence store, with a file map for reviewers."""

from pathlib import Path
import os, sys, hashlib, json, sqlite3, platform, subprocess, datetime
from xml.etree import ElementTree
from importlib.metadata import version, PackageNotFoundError

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from porous.modules import engines as eng
from porous.contracts import wrap, ref
from jsonschema import Draft202012Validator as Validator

run = Path(sys.argv[1]).resolve()


def put(name, obj):
    (run / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def packages():
    result = {}
    for name in (
        "mcp",
        "google-adk",
        "pymatgen",
        "pymatgen-core",
        "ase",
        "numpy",
        "scipy",
        "tiktoken",
        "pyzeo",
        "mofstructure",
        "mofchecker",
        "openbabel",
        "jdk4py",
    ):
        try:
            result[name] = version(name)
        except PackageNotFoundError:
            result[name] = None
    return result


checker = {}
if eng.CHECK.exists():
    raw = subprocess.check_output(
        [
            eng.CHECK,
            "-I",
            "-c",
            "import importlib.metadata as m,json;print(json.dumps({d.metadata['Name']:d.version for d in m.distributions() if d.metadata['Name'].lower() in ('mofchecker','openbabel','ase','pymatgen','pyzeo','mofstructure')}))",
        ],
        text=True,
    )
    checker = json.loads(raw)
env = dict(
    date=datetime.datetime.now().astimezone().isoformat(),
    system=platform.system(),
    kernel=platform.release(),
    python=platform.python_version(),
    cpu_count=os.cpu_count(),
    threads={k: os.getenv(k) for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS")},
    packages=packages(),
    checker=checker,
    engines=eng.inventory(),
    memory=Path("/proc/meminfo").read_text().splitlines()[0].split(":")[1].strip(),
    cpu=next(
        l.split(":")[1].strip()
        for l in Path("/proc/cpuinfo").read_text().splitlines()
        if l.startswith("model name")
    ),
    binaries={
        k: sha(v)
        for k, v in {"zeopp": eng.ZEO, "sbu": eng.MID / "bin/sbu", "java": eng.java()}.items()
        if v.is_file()
    },
)
put("environment.json", env)
db = sqlite3.connect((run / ".porous/objects.db").as_uri() + "?mode=ro", uri=True)
records = {}
for kind in ("structure_model", "material", "calculation", "property"):
    schema = Validator(wrap({"object": ref(kind)}, ["object"]))
    records[kind] = {}
    for key, raw in db.execute("select id,data from objects where kind=?", (kind,)):
        x = json.loads(raw)
        schema.validate({"object": x})
        records[kind][key] = x
db.close()
put("objects.json", records)
index = {}
for kind in ("mof", "cof"):
    f = run / (kind + ".cif")
    assert sha(f) == sha(root / "references" / f.name)
    seq = []
    for name in (
        "register_structure",
        "inspect_structure",
        "pore_geometry",
        "identify_material",
        "pore_surface_volume",
        "pore_size_distribution",
        "simulate_pxrd",
        "list_objects",
    ):
        file = run / (kind + "-" + name + ".json")
        msg = json.loads(file.read_text())
        d = msg["response"]["structuredContent"]
        assert not msg["response"]["isError"], d
        if name == "register_structure":
            sid = d["structure_model"]["structure_model_id"]
            assert sha(run / ".porous" / sid / "original") == sha(f)
        cids = [
            cid
            for cid, rec in records["calculation"].items()
            if rec["structure_model_id"] == sid
            and rec["calculation_type"]
            == dict(
                inspect_structure="structure_inspection",
                identify_material="identification",
                simulate_pxrd="pxrd_simulation",
            ).get(name, name)
        ]
        item = dict(
            tool=name,
            response=file.name,
            elapsed_s=msg["elapsed_s"],
            structure_model_id=sid,
            property_ids=[p["property_id"] for p in d.get("properties", [])],
        )
        if cids:
            assert len(cids) == 1
            folder = run / ".porous" / cids[0]
            item.update(
                calculation_id=cids[0],
                files=[str(t.relative_to(run)) for t in sorted(folder.iterdir()) if t.is_file()],
                provenance=records["calculation"][cids[0]]["provenance"],
            )
        if "resource_uri" in d:
            item["resource"] = file.stem + "-resource.json"
            assert (run / item["resource"]).is_file()
        seq.append(item)
    index[kind] = dict(
        input=f.name,
        raw_sha256=sha(f),
        model=records["structure_model"][sid],
        steps=seq,
        chain_elapsed_s=sum(x["elapsed_s"] for x in seq[:4]),
    )
put("index.json", index)
if (run / "tests.xml").exists():
    tests = ElementTree.parse(run / "tests.xml").findall(".//testcase")
    cases = [
        dict(
            name=t.attrib["name"],
            module=t.attrib["classname"],
            elapsed_s=float(t.attrib["time"]),
            status=next((e.tag for e in t if e.tag in ("failure", "error", "skipped")), "pass"),
        )
        for t in tests
    ]
    put("cases.json", cases)
    print(len(cases), "test cases", sum(t["name"].startswith("test_l0") for t in cases), "L0 cases")
paths = [
    p
    for folder in ["src", "quick_start", "examples", "datasets", "scripts", "tests", "references"]
    for p in (root / folder).rglob("*")
    if p.is_file() and "__pycache__" not in p.parts
]
paths.extend([root / "requirements.lock", root / "start.ps1", root / "pyproject.toml", root / "server.py"])
put("source-hashes.json", {str(p.relative_to(root)): sha(p) for p in sorted(paths)})
print("Raw input, object schemas and two reference chains verified.")
