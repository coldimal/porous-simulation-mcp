"""Render MCP results as text while preserving units, uncertainty and loading basis.

Clients needing the full dataset should follow its resource URI.
"""

from porous.modules.util.common import dump


def summarize(r):
    if "recommendation" in r:
        return dump(r)
    if "code" in r:
        return r["code"] + " " + r["message"] + " " + r.get("hint", "")
    if "job" in r:
        job = r["job"]
        lines = [job["job_id"] + " " + job["state"], job.get("progress", {}).get("message", "")]
        review = r.get("provenance", {}).get("parameters", {}).get("scientific_review")
        if review:
            lines.append(dump(review))
        if "plan" in r:
            lines += [
                job["confirmation"]["summary"],
                "Review input bundle before explicit approval: " + r["plan"]["input_uri"],
            ]
        for d in r.get("datasets", []):
            label = {"absolute": "Absolute uptake", "excess": "Excess uptake"}[d["loading_kind"]]
            lines.append(
                f"{label} {d['adsorbate']} {d['temperature_k']} K, {d['loading_unit']} (95% CI, block estimate)"
            )
            lines += [
                f"{pt['pressure']} Pa  {pt['loading']} ± {pt['loading_uncertainty']}"
                for pt in d["points"][:10]
            ]
            lines.append("pore://isotherms/" + d["isotherm_dataset_id"])
        for s in r.get("steps", []):
            if s.get("result") and s.get("method") not in ("GCMC", "Widom"):
                lines.append(dump(s["result"])[:1400])
            lines.append(s["id"] + " " + s["state"] + " " + s.get("reason", ""))
            if "helium" in s.get("result", {}):
                lines.append("He void fraction " + dump(s["result"]["helium"]))
        if r.get("capacity"):
            lines.append("Working capacity " + dump(r["capacity"]))
        return "\n".join(lines)[:5000]
    if "properties" in r:
        lines = []
        if r["properties"] and r["properties"][0].get("warnings"):
            lines.append(dump(r["properties"][0]["warnings"]))
        if "report" in r:
            lines.append(dump(r["report"]["issues"])[:750])
        for p in r["properties"]:
            val = p["value"]
            if isinstance(val, list):
                val = f"{len(val)} bins"
            lines.append(f"{p['structure_model_id']} {p['name']} {val} {p['unit']} ({p['method']})")
            if p["conditions"]:
                lines.append(dump(p["conditions"]))
        if "channels" in r:
            lines.append(dump(r["channels"]))
        return "\n".join(lines)
    if "structure_model" in r:
        return (
            r["structure_model"]["structure_model_id"]
            + " "
            + r["structure_model"]["material_id"]
            + " "
            + dump(r.get("warnings", []))[:500]
        )
    if "identification" in r:
        return (
            dump(r["material"]["identifiers"])
            + " "
            + dump(r["warnings"])
            + " "
            + dump({k: v for k, v in r["identification"].items() if k != "provenance"})[:1000]
        )
    if "objects" in r:
        return f"{len(r['objects'])}/{r['total_count']} " + dump(r["objects"][:3])[:550]
    if "peaks" in r:
        return (
            dump(r["conditions"])
            + f" {len(r['peaks'])} PXRD peaks, 2θ (degrees), "
            + dump(r["peaks"][:2])
        )
    return dump(r)[:3000]
