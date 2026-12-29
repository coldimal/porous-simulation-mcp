"""Real subprocess run. An incomplete run retains its error responses and timings."""

import json, subprocess, sys, shutil, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
out = ROOT / "evidence" / sys.argv[1]
out.mkdir(parents=True, exist_ok=True)
if (out / ".porous").exists():
    raise SystemExit("Use a fresh evidence directory")
for f in ("mof", "cof"):
    shutil.copyfile(ROOT / "references" / f"{f}.cif", out / f"{f}.cif")
p = subprocess.Popen(
    [sys.executable, "server.py", "--compat", "legacy", "--workspace", str(out)],
    cwd=ROOT,
    text=True,
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
)


def rpc(method, params):
    params["_meta"] = {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientInfo": {"name": "reference", "version": "1"},
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    p.stdin.write(json.dumps(dict(jsonrpc="2.0", id=1, method=method, params=params)) + "\n")
    p.stdin.flush()
    return json.loads(p.stdout.readline())["result"]


def call(n, **a):
    t = time.monotonic()
    r = rpc("tools/call", dict(name=n, arguments=a))
    dt = time.monotonic() - t
    rec = dict(tool=n, arguments=a, elapsed_s=dt, response=r)
    (out / (family + "-" + n + ".json")).write_text(json.dumps(rec, indent=2, ensure_ascii=False))
    print(family, n, round(dt, 3), r["isError"], r["content"][0]["text"][:240], flush=True)
    if r["isError"]:
        return {}
    data = r["structuredContent"]
    if "resource_uri" in data:
        read = rpc("resources/read", dict(uri=data["resource_uri"]))
        (out / (family + "-" + n + "-resource.json")).write_text(read["contents"][0]["text"])
    return data


try:
    family = "service"
    call("health_check")
    (out / "core-tools.json").write_text(
        json.dumps(rpc("tools/list", {}), ensure_ascii=False, indent=2)
    )
    for family in ("mof", "cof"):
        m = call(
            "register_structure",
            source={"kind": "path", "path": family + ".cif"},
            material_class_hint=family,
        )
        if not m:
            continue
        kw = dict(structure_model_id=m["structure_model"]["structure_model_id"])
        call("inspect_structure", **kw)
        q = {"probe": {"name": "geometric-sphere", "radius_angstrom": 1.2}, "engine": "zeopp"}
        call("pore_geometry", **kw, **q)
        call("identify_material", **kw)
        for tool in ("pore_surface_volume", "pore_size_distribution"):
            call(tool, **kw, **q, engine_options={"zeopp": {"sampling_points": 10000}})
        call("simulate_pxrd", **kw, wavelength_angstrom=1.5406, two_theta_range=[2, 40])
        call("list_objects", object_type="calculation")
        assert not m["structure_model"]["transformations"]
        file = rpc("resources/read", dict(uri=m["structure_model"]["resource_uri"] + "/file"))
        import base64

        assert base64.b64decode(file["contents"][0]["blob"]) == (out / f"{family}.cif").read_bytes()
finally:
    p.stdin.close()
    p.wait()
