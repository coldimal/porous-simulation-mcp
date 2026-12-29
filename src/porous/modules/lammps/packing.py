"""Pack neutral single-site guests at a confirmed integer loading."""

import numpy as np

from porous.modules.engines import require


def pack(s, a, keys):
    guest = a.get("guest")
    if not guest:
        return []
    t = guest["type"]
    types = a["types"]
    require(
        t in types and t not in keys and types[t]["charge"] == 0,
        "Provide a separate neutral united-atom guest type.",
    )
    count = guest["molecules"]
    if "mean_absolute_per_box" in guest:
        require(
            count == int(guest["mean_absolute_per_box"] + 0.5) and guest.get("rounding_confirmed"),
            "Confirm nearest-integer absolute molecules for this supercell.",
        )
    rng = np.random.default_rng(guest["seed"])
    coords = list(s.frac_coords)
    supplied = guest.get("fractional_positions")
    require(supplied is None or len(supplied) == count, "One position per molecule.")
    radii = [types[k]["sigma"] for k in keys]
    for i in range(count):
        for _ in range(1 if supplied else 500):
            x = np.asarray(supplied[i]) % 1 if supplied else rng.random(3)
            d = s.lattice.get_all_distances([x], coords)[0]
            if np.all(d >= 0.45 * (np.array(radii) + types[t]["sigma"])):
                coords.append(x)
                radii.append(types[t]["sigma"])
                break
        else:
            require(False, "Guest overlap. Reduce loading or supply equilibrated positions.")
    return coords[len(s) :]
