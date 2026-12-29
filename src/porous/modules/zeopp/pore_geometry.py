"""Store pore metrics and distributions with their probe settings and structure policy.

Read the distribution resource for histogram rows omitted from the inline response.
"""

from porous.modules import engines as eng
from porous.modules.util.common import LIMIT, size


class Geometry:
    def geometry(self, n, a, wd, path, report, m):
        params, values, extra = eng.geometry(wd, path, n, a)
        params["structure_policy"] = a.get("structure_policy", "strict")
        if report["finite_components"]:
            params["warning"] = "Original guests retained"
        if n == "pore_size_distribution":
            params["distribution_uri"] = self.save(
                dict(
                    columns=["bin_angstrom", "count", "cumulative", "derivative_per_angstrom"],
                    rows=extra,
                )
            )
        prov = self.provenance(m, "zeopp", eng.zeoversion(), params)
        self.calculation(m, n, prov, wd)
        cond = {} if n == "pore_geometry" else {"probe": a["probe"]}
        method = {
            "pore_geometry": "voronoi_geometry",
            "pore_surface_volume": "geometric_sampling",
            "pore_size_distribution": "geometric_histogram",
        }[n]
        props = [self.prop(m, wd, prov, *row, method, cond) for row in values]
        if report["finite_components"]:
            for p in props:
                p["warnings"] = ["Original guest components retained by explicit request"]
                self.put(p["property_id"], "property", p)
        out = {"properties": props}
        if n == "pore_geometry" and extra:
            out["channels"] = extra
        elif n == "pore_size_distribution":
            out["resource_uri"] = self.save(
                dict(
                    columns=["bin_angstrom", "count", "cumulative", "derivative_per_angstrom"],
                    rows=extra,
                )
            )
            if size(out) > LIMIT:
                out.update(truncated=True, total_count=len(extra), returned_count=10)
                props[0]["value"] = props[0]["value"][:10]
        return out
