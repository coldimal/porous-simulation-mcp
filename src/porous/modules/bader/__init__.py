"""Local charge partitioning, independent of the VASP executable."""

from porous.contracts import BOOLEAN, SID, arr, num, text
from porous.core.results import register


def install(app):
    from .analysis import analyze
    from .partition import prepare

    file = text("Uncompressed workspace file")
    fields = dict(
        file=file,
        acf_uri=text("Result URI from bader_partition"),
        structure_model_id=SID,
        zval=arr(num("POTCAR valence per atom", 0, 120)),
        guest_indices=dict(
            arr(num("Zero-based guest index", 0, 10**7, "integer")), uniqueItems=True, minItems=1
        ),
    )
    register(
        app,
        "bader_analysis",
        "Import ACF.dat. Charges require verified site mapping and valences.",
        fields,
        [],
        analyze,
    )
    fields = dict(
        structure_model_id=SID,
        chgcar=file,
        aeccar0=file,
        aeccar2=file,
        reference=file,
        static_confirmed=BOOLEAN,
        electrons=num("NELECT", 0, 1e7),
    )
    register(
        app,
        "bader_partition",
        "Prepare local Bader integration. Use matched AECCAR0 + AECCAR2 or a verified pre-summed reference.",
        fields,
        ["structure_model_id", "chgcar", "static_confirmed", "electrons"],
        prepare,
        True,
    )
