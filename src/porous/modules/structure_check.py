"""Register, inspect and identify structures while retaining the original input and derived models.

Use the derived structure ID for subsequent checks after curation.
"""

import base64
import binascii
import re
import shutil
from pathlib import Path

from porous.modules import engines as eng
from porous.modules.engines import Fault, require
from porous.modules.util.common import digest


class Structures:
    def convert(self, structure_model_id, target_format, allow_lossy=False):
        from tempfile import TemporaryDirectory

        model = self.get(structure_model_id, "structure_model")
        source = self.base / structure_model_id / "original"
        with TemporaryDirectory(dir=self.base) as folder:
            target = Path(folder) / "converted"
            result = eng.worker(Path(folder), "convert", source, format=model["format"],
                                output_format=target_format, target=str(target),
                                allow_lossy=allow_lossy)
            require(target.stat().st_size <= 8 * 1024**2, "Converted file too large", "RESOURCE_EXHAUSTED")
            artifact = dict(structure_model_id=structure_model_id, format=target_format,
                            content=target.read_text(encoding="utf-8-sig"))
            return dict(result["result"], status="ok", resource_uri=self.save(artifact),
                        structure_model_id=structure_model_id, warnings=result["warnings"])

    def register(self, a, wd):
        src = a["source"]
        name = a.get("name", "")
        require(len(name) <= 256, "Name too long")
        if src["kind"] == "path":
            require(set(src) == {"kind", "path"}, "Supply path only")
            p = Path(src["path"])
            require(
                not p.is_absolute() and ".." not in p.parts and not re.search(r"\\|:|\x00", str(p)),
                "Invalid path",
                "PATH_NOT_ALLOWED",
            )
            path = (self.root / p).resolve()
            require(
                path.is_relative_to(self.root)
                and not any(
                    seg.startswith(".porous") for seg in p.parts + path.relative_to(self.root).parts
                )
                and not any((self.root / x).is_symlink() for x in [p, *p.parents]),
                "Outside workspace",
                "PATH_NOT_ALLOWED",
            )
            require(path.is_file(), "File not found", "NOT_FOUND")
            require(path.stat().st_size <= 8 * 1024**2, "File exceeds 8 MiB", "RESOURCE_EXHAUSTED")
            raw = path.read_bytes()
            label = path.name
        else:
            require(set(src) == {"kind", "content_base64"}, "Supply base64 only")
            require(
                len(src["content_base64"]) <= 11184812, "Payload too large", "RESOURCE_EXHAUSTED"
            )
            try:
                raw = base64.b64decode(src["content_base64"], validate=True)
            except binascii.Error:
                raise Fault("INVALID_ARGUMENT", "Bad base64")
            label = name or "upload"
        require(len(raw) <= 8 * 1024**2, "Content exceeds 8 MiB", "RESOURCE_EXHAUSTED")
        try:
            body = raw.decode("utf-8-sig").replace("\r\n", "\n").strip()
        except UnicodeError:
            raise Fault("INVALID_ARGUMENT", "UTF-8 structural data required")
        require(body and "\0" not in body, "Empty or binary input")
        fmt = (
            "cif"
            if "_cell_length_" in body.lower() or label.lower().endswith(".cif")
            else (
                "lammps_data"
                if re.search(r"(?m)^\s*\d+\s+atoms\b", body)
                else ("xyz" if body.splitlines()[0].strip().isdigit() else "poscar")
            )
        )
        path = wd / "source"
        path.write_bytes(raw)
        result = eng.worker(wd, "register", path, format=fmt, target=str(wd / "model.cif"))
        family = a.get("material_class_hint", "unknown")
        cellhash = digest((fmt + "\n" + body).encode())
        sid = "stm_" + cellhash
        mid = "mat_" + cellhash[:32]
        if (self.base / sid / "original").is_file():
            old = self.get(sid, "structure_model")
            mat = self.get(old["material_id"], "material")
            require(
                family in ("unknown", mat["material_class"]) or mat["material_class"] == "unknown",
                "Conflicting class for registered structure",
                "CONFLICT",
            )
            if mat["material_class"] == "unknown" and family != "unknown":
                mat["material_class"] = family
                self.put(mat["material_id"], "material", mat)
            return dict(material=mat, structure_model=old, warnings=result["warnings"])
        mat = dict(
            material_id=mid,
            name=(name or label)[:256],
            material_class=family,
            aliases=[],
            identifiers={},
            source=dict(kind="user_upload", ref=label),
            created_at=self.now(),
        )
        self.put(mid, "material", mat)
        m = self.store_model(sid, mid, fmt, raw, wd, result, family, [])
        return dict(material=mat, structure_model=m, warnings=result["warnings"])

    def store_model(self, sid, mid, fmt, raw, wd, result, family, ops, parent=None):
        loc = self.base / sid
        loc.mkdir(exist_ok=True)
        (loc / "original").write_bytes(raw)
        shutil.copyfile(wd / "model.cif", loc / "model.cif")
        (loc / "coverage").write_text(result["result"]["coverage"])
        m = dict(
            structure_model_id=sid,
            material_id=mid,
            kind="crystalline",
            format=fmt,
            content_hash="sha256:" + sid[4:],
            **result["result"]["model"],
            transformations=ops,
            resource_uri="pore://structures/" + sid,
            created_at=self.now(),
        )
        if parent:
            m.update(parent_structure_model_id=parent)
        return self.put(sid, "structure_model", m)

    def analyze(self, n, a, wd):
        sid = a["structure_model_id"]
        m = self.get(sid, "structure_model")
        mat = self.get(m["material_id"], "material")
        family = mat["material_class"]
        loc = self.base / sid
        path = loc / "model.cif"
        if n == "identify_material" and a.get("method") == "iza":
            raise Fault("CAPABILITY_UNAVAILABLE", "IZA is reserved")
        require(
            family in ("mof", "cof"),
            "Expected MOF or COF. Supply a verified material class hint.",
            "CAPABILITY_UNAVAILABLE",
            "Register with a verified material class.",
        )
        if n == "inspect_structure":
            rules = a.get("rule_set", "auto")
            require(
                family == "mof" or rules != "mofchecker",
                "MOFChecker requires a MOF",
                "NOT_APPLICABLE",
            )
            report = eng.worker(
                wd, "inspect", path, format="cif", coverage=(loc / "coverage").read_text()
            )["result"]
            if (
                family == "mof"
                and rules != "generic"
                and not any(x["severity"] == "error" for x in report["issues"])
            ):
                try:
                    report["mofchecker"] = eng.checker(wd, path)
                    if report["mofchecker"]["has_atomic_overlaps"]:
                        report["issues"].append(
                            dict(
                                code="MOFCHECKER_OVERLAP", severity="error", hint="Check atom sites"
                            )
                        )
                except Fault as e:
                    if rules == "mofchecker":
                        raise
                    report["issues"].append(
                        dict(code="MOFCHECKER_NOT_RUN", severity="warning", hint=str(e))
                    )
            if family == "cof" and report["connectivity_dimension"] == 2:
                m.update(kind="layered")
                self.put(sid, "structure_model", m)
            prov = self.provenance(
                m,
                "ase",
                eng.ver("ase"),
                dict(rule_set=rules, bond_rule=report["bond_rule"], pymatgen=eng.ver("pymatgen")),
            )
            self.calculation(m, "structure_inspection", prov, wd)
            self.put("check_" + sid, "report", report)
            return dict(
                report=report,
                properties=[
                    self.prop(
                        m,
                        wd,
                        prov,
                        "density",
                        report["density_g_cm3"],
                        "g/cm3",
                        "crystallographic_density",
                        {},
                    )
                ],
            )
        if n == "identify_material":
            method = a.get("method", "auto")
            if (method == "mofid" and family != "mof") or (
                method == "cof_stacking" and family != "cof"
            ):
                raise Fault(
                    "NOT_APPLICABLE",
                    method + " is not valid for " + family,
                    "Use method=auto or rcsr.",
                )
        try:
            report = self.get("check_" + sid, "report")
        except Fault:
            raise Fault(
                "VALIDATION_FAILED", "No check on this model", "Call inspect_structure first."
            )
        if n == "curate_structure":
            ops = a["operations"]
            data = eng.worker(
                wd, "curate", path, format="cif", operations=ops, target=str(wd / "model.cif")
            )
            raw = (wd / "model.cif").read_bytes()
            cid = "stm_" + digest(("cif\n" + raw.decode().strip()).encode())
            require(cid != sid, "Repair produced no change", "CONFLICT")
            if (self.base / cid / "original").exists():
                child = self.get(cid, "structure_model")
                require(
                    child.get("parent_structure_model_id") == sid,
                    "Derived model already registered with different lineage",
                    "CONFLICT",
                )
            else:
                changes = [
                    dict(
                        operation=o["operation"],
                        parameters={k: v for k, v in o.items() if k != "operation"},
                        engine="pymatgen",
                    )
                    for o in ops
                ]
                child = self.store_model(
                    cid,
                    mat["material_id"],
                    "cif",
                    raw,
                    wd,
                    data,
                    family,
                    m["transformations"] + changes,
                    sid,
                )
            recheck = eng.worker(
                wd, "inspect", self.base / cid / "model.cif", format="cif", coverage="missing"
            )["result"]
            self.put("check_" + cid, "report", recheck)
            return dict(structure_model=child, report=recheck)
        require(
            not any(i["severity"] == "error" for i in report["issues"]),
            "Model has unresolved structural errors",
            "VALIDATION_FAILED",
            "Inspect and explicitly repair a derived model.",
        )
        if (
            report["finite_components"]
            and n.startswith("pore_")
            and a.get("structure_policy", "strict") != "as_is"
        ):
            raise Fault(
                "VALIDATION_FAILED",
                "Unresolved isolated components",
                "Review components and use curate_structure or explicitly choose as_is.",
            )
        if n == "identify_material":
            method = {"mof": "mofid", "cof": "cof_stacking"}[family] if method == "auto" else method
            if family == "mof":
                raw = eng.mofid(wd, path)
                backend = "mofid"
                v = "1.1.0"
                ids = dict(
                    mofid=raw["mofid"],
                    mofkey=raw["mofkey"],
                    topology_rcsr=raw["topology"].split(",")[0],
                )
                evidence = dict(topology=raw["topology"])
            else:
                evidence = eng.worker(wd, "cof", path, format="cif")["result"]
                backend = "layer_graph"
                v = "1.0"
                ids = {k: evidence[k] for k in ["topology_rcsr"] if k in evidence}
                if method == "rcsr":
                    require(ids, "Unsupported topology", "VALIDATION_FAILED")
            complete = bool(ids) and (
                method != "cof_stacking" or evidence.get("stacking") != "undetermined"
            )
            prov = self.provenance(m, backend, v, {"method": method})
            self.calculation(m, "identification", prov, wd)
            if ids and not m.get("parent_structure_model_id"):
                mat["identifiers"].update(ids)
                self.put(mat["material_id"], "material", mat)
            return dict(
                material={**mat, "identifiers": ids},
                identification=dict(
                    structure_model_id=sid,
                    method=method,
                    calculation_id=wd.name,
                    confidence="high" if complete else "unknown",
                    complete=complete,
                    provenance=prov,
                    **evidence,
                ),
                warnings=[]
                if complete
                else ["Incomplete: unresolved topology or stacking. Do not assume a registry."],
            )
        if n == "simulate_pxrd":
            from .pymatgen.pxrd import simulate

            return simulate(self, a, wd, path, m, sid)
        return self.geometry(n, a, wd, path, report, m)
