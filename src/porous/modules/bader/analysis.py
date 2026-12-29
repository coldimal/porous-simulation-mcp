"""Read partition electron counts, check conservation and site mapping."""

import numpy as np

from porous.core.artifacts import crystal
from porous.modules.catalog import workspace_file
from porous.modules.engines import require


def parse(raw):
    rows = []
    vacuum = total = None
    for line in raw.splitlines():
        parts = line.split()
        if parts and parts[0].isdigit():
            require(int(parts[0]) == len(rows) + 1 and len(parts) >= 6, "Invalid ACF site index.")
            rows.append(list(map(float, parts[1:5])))
        elif "VACUUM CHARGE:" in line:
            vacuum = float(parts[-1])
        elif "NUMBER OF ELECTRONS:" in line:
            total = float(parts[-1])
    require(
        rows and np.isfinite(rows).all() and total is not None and np.isfinite(total),
        "Incomplete ACF.dat.",
    )
    counts = [r[3] for r in rows]
    residual = None if vacuum is None else total - sum(counts) - vacuum
    if residual is not None:
        require(abs(residual) < 0.001 + 0.00005 * len(rows), "Bader electron conservation failed.")
    return dict(
        positions_A=[r[:3] for r in rows],
        electrons=counts,
        total_e=total,
        vacuum_e=vacuum,
        residual_e=residual,
    )


def verify(s, xyz):
    require(len(s) == len(xyz), "Atom count mismatch.")
    delta = s.lattice.get_fractional_coords(xyz) - s.frac_coords
    require(
        np.max(abs((delta - np.round(delta)) @ s.lattice.matrix)) < 0.001,
        "ACF site order mismatch.",
    )


def analyze(app, a):
    from porous.core.artifacts import read

    require(("file" in a) != ("acf_uri" in a), "Provide ACF.dat or a partition result URI.")
    r = parse(
        workspace_file(app, a["file"]).read_text()
        if "file" in a
        else read(app, a["acf_uri"], "acf")["text"]
    )
    if "structure_model_id" in a:
        verify(crystal(app, a["structure_model_id"]), r["positions_A"])
        if "zval" in a:
            require(len(a["zval"]) == len(r["electrons"]), "One ZVAL per mapped atom.")
            r["charge_e"] = [z - n for z, n in zip(a["zval"], r["electrons"])]
            if "guest_indices" in a:
                r["guest_net_charge_e"] = sum(r["charge_e"][i] for i in a["guest_indices"])
                r["sign"] = "Positive means electron loss relative to neutral guest atoms."
    if "charge_e" not in r:
        r["unavailable"] = "Net charge requires verified atom mapping and ZVAL."
    return r
