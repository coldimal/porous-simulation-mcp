import json

from porous.env import CHECK

from ..engines import execute


def checker(wd, path):
    program = """import json,sys
from mofchecker import MOFChecker
m=MOFChecker.from_cif(sys.argv[1],symprec=0.01)
print(json.dumps({k:bool(getattr(m,k)) for k in ('has_atomic_overlaps','has_carbon','has_metal','has_hydrogen','has_lone_molecule')}))
"""
    raw = execute([CHECK, "-I", "-c", program, path], wd)
    return json.loads(raw.strip().splitlines()[-1])
