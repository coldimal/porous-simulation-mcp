"""Reviewed type library for a restricted real-units LJ model."""

from porous.contracts import num, obj, text
from porous.modules.engines import require

TYPE = obj(
    dict(
        element=text("Element symbol"),
        mass=num("amu", 0.1, 500),
        epsilon=num("kcal/mol", 0, 500),
        sigma=num("angstrom", 0.01, 50),
        charge=num("e", -10, 10),
    ),
    ["element", "mass", "epsilon", "sigma", "charge"],
)


def parameters(s, a):
    from ase.data import atomic_masses, atomic_numbers

    types = a["types"]
    mapping = a.get("site_types", [site.specie.symbol for site in s])
    require(len(mapping) == len(s), "Map each expanded site in the registered CIF.")
    for site, key in zip(s, mapping):
        t = types.get(key)
        element = site.specie.symbol
        require(
            t
            and t["element"] == element
            and abs(t["mass"] - atomic_masses[atomic_numbers[element]]) < 0.2,
            "Missing or incompatible type for " + site.label,
        )
    return mapping
