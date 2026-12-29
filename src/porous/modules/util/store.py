"""Persist domain objects and expose stored calculations, provenance and resources.

Resource readers use stable object identifiers rather than workspace file paths.
"""

import json
import re
from pathlib import Path

from porous import __version__
from porous.contracts import CORE
from porous.modules.engines import require
from porous.modules.util.common import (
    LIMIT,
    VERSION,
    digest,
    dump,
    iso,
    newid,
    size,
    token,
)


class Store:
    def now(self):
        return iso(self.clock())

    def put(self, key, kind, obj):
        self.db.execute("insert or replace into objects values(?,?,?)", (key, kind, dump(obj)))
        return obj

    def get(self, key, kind):
        row = self.db.execute(
            "select data from objects where id=? and kind=?", (key, kind)
        ).fetchone()
        require(row, "No matching " + kind, "NOT_FOUND", "Use list_objects for an existing ID.")
        return json.loads(row[0])

    def save(self, data):
        raw = dump(data)
        key = digest(raw.encode())
        self.db.execute("insert or ignore into resources values(?,?)", (key, raw))
        return "pore://results/" + key

    def resource(self, uri):
        m = re.fullmatch(r"pore://([a-z]+)/([A-Za-z0-9_.-]+)(/file)?", uri)
        require(m, "Bad resource path", "PATH_NOT_ALLOWED")
        group, key, suffix = m.groups()
        if group == "manuals":
            dirs = {
                "pore_geometry": "zeopp",
                "pore_surface_volume": "zeopp",
                "pore_size_distribution": "zeopp",
                "identify_material": "mofid",
                "inspect_structure": "mofchecker",
                "simulate_pxrd": "pymatgen",
                "curate_structure": "pymatgen",
                "register_structure": "ase",
            }
            key = self.names.get(key,key)
            folder = dirs.get(key, "model-context-protocol" if key in CORE else key)
            require(folder not in (".", ".."), "Unsafe path", "PATH_NOT_ALLOWED")
            manuals = json.loads(
                (Path(__file__).parents[2] / "manuals.json").read_text(encoding="utf8")
            )
            require(folder in manuals, "Manual not found", "NOT_FOUND")
            return dict(name=folder, source=manuals[folder], path="pore://manuals/" + folder)
        if group == "results":
            row = self.db.execute("select data from resources where id=?", (key,)).fetchone()
            require(row, "No result", "NOT_FOUND")
            return json.loads(row[0])
        kind = {
            "materials": "material",
            "structures": "structure_model",
            "isotherms": "isotherm_dataset",
            "jobs": "job",
            "properties": "property",
            "calculations": "calculation",
        }.get(group)
        require(kind, "Unknown collection", "NOT_FOUND")
        require(not suffix or kind == "structure_model", "Invalid file resource", "NOT_FOUND")
        if kind == "job" and (self.adsorption or self.packages):
            from porous.modules.util.comm import lock, refresh

            with lock(self):
                return refresh(self, self.get(key, kind))
        obj = self.get(key, kind)
        if kind == "structure_model" and suffix:
            return (self.base / key / "original").read_bytes()
        return obj

    def listing(self, a):
        k = a["object_type"]
        f = a.get("filter", {})
        limit = a.get("limit", 50)
        rows = []
        if k == "job" and (self.adsorption or self.packages):
            from porous.modules.util.comm import lock, refresh

            with lock(self):
                candidates = self.db.execute(
                    "select data from objects where kind='job' and json_extract(data,'$.state') in ('prepared','running','queued')"
                ).fetchall()
                for (data,) in candidates:
                    refresh(self, json.loads(data))
        for key, raw in self.db.execute(
            "select id,data from objects where kind=? order by id", (k,)
        ):
            data = json.loads(raw)
            if all(data.get(x) == v for x, v in f.items()):
                rows.append(
                    {
                        k + "_id": key,
                        **{
                            j: data[j]
                            for j in (
                                "name",
                                "material_id",
                                "material_class",
                                "state",
                                "formula",
                                "created_at",
                            )
                            if j in data
                        },
                    }
                )
        sig = token([k, f, [next(iter(r.values())) for r in rows]])[:18]
        cursor = a.get("cursor", sig + ".0")
        require(re.fullmatch(sig + r"\.[0-9]{1,12}", cursor), "Stale or invalid cursor")
        off = int(cursor.split(".")[1])
        require(off <= len(rows), "Invalid page")
        items = rows[off : off + limit]
        while True:
            end = off + len(items)
            more = end < len(rows)
            out = dict(
                objects=items,
                total_count=len(rows),
                returned_count=len(items),
                truncated=more,
                next_cursor=f"{sig}.{end}" if more else None,
            )
            if size(out) <= LIMIT:
                return out
            require(len(items) > 1, "Item exceeds summary size limit", "RESOURCE_EXHAUSTED")
            items.pop()

    def provenance(self, m, engine, version, params):
        return dict(
            engine=dict(name=engine, version=version),
            parameters=params,
            input_hashes=[
                m["content_hash"],
                "sha256:"
                + digest((self.base / m["structure_model_id"] / "model.cif").read_bytes()),
            ],
            created_at=self.now(),
            profile="core",
            server_version=__version__,
            protocol_version=VERSION,
        )

    def calculation(self, m, kind, prov, wd):
        key = wd.name
        self.put(
            key,
            "calculation",
            dict(
                calculation_id=key,
                calculation_type=kind,
                structure_model_id=m["structure_model_id"],
                status="succeeded",
                provenance=prov,
                created_at=prov["created_at"],
                finished_at=self.now(),
            ),
        )

    def prop(self, m, wd, prov, name, value, unit, method, conditions):
        key = newid("prp")
        return self.put(
            key,
            "property",
            dict(
                property_id=key,
                name=name,
                value=value,
                unit=unit,
                method=method,
                conditions=conditions,
                uncertainty={
                    "type": "not_applicable"
                    if method not in ("geometric_sampling", "geometric_histogram")
                    else "unknown"
                },
                material_id=m["material_id"],
                structure_model_id=m["structure_model_id"],
                calculation_id=wd.name,
                provenance=prov,
            ),
        )
