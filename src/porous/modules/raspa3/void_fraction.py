"""Prepare and reuse compatible helium Widom estimates."""

from .forcefield import add_helium
from ..util.common import token


def helium_step(app, sid, ff, files, p, cells, gas, exe_hash, probe):
    from .gcmc import simulation

    void = None
    files["He.json"] = add_helium(ff)
    he = simulation(p, cells, gas, 0)
    cache_key = "he_" + token(["v1", sid, ff, files["He.json"], he, exe_hash])
    cached = app.db.execute(
        "select 1 from objects where id=? and kind='helium'", (cache_key,)
    ).fetchone()
    step = dict(id="he", method="Widom", simulation=he, depends_on=[])
    if cached and not probe:
        step["cached"] = app.get(cache_key, "helium")
        void = step["cached"]["value"]

    return step, cache_key, void
