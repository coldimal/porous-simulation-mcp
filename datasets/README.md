# RASPA3 and Zeo++ examples

Use `create-data.py` to export a prepared job as JSON. From the repository root, pass the job directory as the first argument.

```bash
python datasets/create-data.py ./job -d "Estimate CO2 uptake in Cu-BTC at 323 K and 0.1 bar."
```

The script writes `job-data.json` without running a simulation. Omit `-d` to generate a description. Use `-o` to select a new file. Each record pairs `description` and `engine` with the native `input` and CIF lines in `stru`.

- **RASPA3** reads `simulation.json` and the named framework CIF. `model` identifies a [bundled parameter set](../src/porous/data/manifest.json) when the local force field and molecule files match. Keep custom parameter files with the job.
- **Zeo++** reads `zeopp.json` containing an argument list ending in the CIF filename, or a project `request.json` with `input.cif`.

The [RASPA3 v3.0.28 examples](../src/porous/data/manifest.json) retain their [MIT notice](../src/porous/data/LICENSE.md). The [COF-5 structure](../references/README.md) comes from CURATED-COFs. These examples contain inputs only.

## File guide

| File | Purpose |
| --- | --- |
| [`create-data.py`](create-data.py) | Export a prepared job as one JSON example. |
| [`dataset.json`](dataset.json) | Reuse the Cu-BTC pure CO2 and IRMOF-1 binary adsorption inputs. |
| [`COF-5.json`](COF-5.json) | Estimate accessible surface area and pore volume using Zeo++. |
