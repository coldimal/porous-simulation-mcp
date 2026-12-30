# Scientific tools

## Designing a MOF

Run the following from the repository root on Linux or WSL. Choose only the profiles you need. Keep the server in modern mode.

```bash
python -m pip install '.[design]'
mkdir -p workspace
porous-mcp --workspace workspace --mofun --autografs --pormake
```

1. Call `autografs_slots` with `{"topology":"pcu"}`. Inspect the returned slot order. For the bundled six- and two-connected slots, try `autografs_build` with the input below. An invalid combination returns its own failure alongside successful items.

```json
{"combinations":[{"topology":"pcu","blocks":["Zn_mof5_octahedral","Benzene_linear"]}]}
```

2. Expect a registered candidate with composition Zn4 C24 H12 O13, a CIF resource and a native framework URI. Keep the native URI for slot edits. Use `autografs_edit` with `operation="defect"`, `indices=[1]`, a chemical rationale in `basis` and explicit `confirmed=true` for a single uncapped vacancy. Inspect coordination before choosing compensation.
3. Pass the original structure ID to `autografs_deconstruct`. Review the inferred bonds, guests and periodic mapping. Use `pormake_build` with the following input after replacing the two placeholders. Without confirmation, inferred blocks are rejected.

```json
{"combinations":[{"topology":"pcu","nodes":["NODE_URI"],"linker":"LINKER_URI","confirmed":true}]}
```

**Building blocks.** Import installed names via `autografs_import` or `pormake_import`. For `mof_import_block`, supply name, role, source, license, version and sites such as `[{"element":"X","xyz":[0,0,0]},{"element":"C","xyz":[1,0,0]},{"element":"X","xyz":[2,0,0]}]`. This example tests geometry only. X marks an attachment point. Unknown charge stays unknown. `mof_find_blocks` groups matching ordered geometry, charge, role and bond indices. Rotations and atom permutations may remain separate. `mof_convert_block` exports geometry to XYZ. It cannot certify compatibility with a trained model.

**Local edits.** Use `mofun_match` to locate a periodic pattern. For `mofun_edit`, supply zero-based parent model indices to remove and absolute Cartesian insert sites in angstroms. Preview first and repeat with a reviewed basis and confirmation. Metal substitution takes a metal symbol. Mixing takes complete eligible groups and an exactly attainable fraction. Coordinated guest removal, detached replacements and overlapping sites are rejected. The site editor uses ASE geometry checks and MOFUN supplies pattern matching. Recheck charges and force fields after every edit.

### Local generation

Install [MOFFlow-2](https://github.com/nayoung10/MOFFlow-2/tree/385a5a7) or [MOFDiff](https://github.com/microsoft/MOFDiff/tree/e0b207e) in its own trusted environment. Set absolute paths for the selected model and point its upstream `.env` to the same root. Supply trusted weights locally.

| Profile | Environment variables | Tool and modes |
| --- | --- | --- |
| `--mofflow2` | `MOFFLOW2_ROOT`, `MOFFLOW2_PYTHON` | `mofflow2_generate` · `known_blocks`, `unconditional`, `conditional` |
| `--mofdiff` | `MOFDIFF_ROOT`, `MOFDIFF_PYTHON` | `mofdiff_generate` · `unconditional`, `optimize` |

- **MOFFlow-2** uses `data/metals/gen/metal_lib_train.pkl` and a `config.yaml` and `ckpt.pt` per model. For known blocks, separate metal tokens and linker SMILES with `<SEP>`. The default predictor uses `logs/csp/sp_module`. Explicit `predictor="gen"` selects `logs/gen/sp_module`. Sampling requires the latter, `data/seqs/vocab.json` and the matching `logs/gen/seq_module_{cond,uncond}`.
- **MOFDiff** uses `pretrained/mofdiff_ckpt`, its encoder and `pretrained/bb_emb_space.pt`. Unconditional sampling also accepts a matching `pretrained/bb_compact.npz` when the original cache is absent. Optimization starts from `data/MetalOxo.lmdb` and requires the original cache.

Check `catalog` for detected files. For example, plan conditional generation with `{"mode":"conditional","target_mmol_g":2,"count":1,"seed":42,"timeout_s":300}`. Only conditional generation and optimization accept a CO₂ vacuum-swing target. Verify GPU availability and confirm the budget before `submit_job`.

Read `samples_uri` from `get_job_result`. A failed step can retain complete samples. A successful job can yield zero candidates. Check short contacts, connectivity, coordination and charges before simulation. A target is not an adsorption result.

## Software profiles

Run `porous-mcp --workspace workspace --raspa3 --analysis --lammps --vasp --bader` or select a subset. The older examples below use `--compat legacy`. The default CLI translates these names. Shared tools keep their names. Never mix the two modes in one session.

| Legacy | Default |
| --- | --- |
| `diffusion` | `raspa3_diffusion` |
| `forcefield` | `raspa3_forcefield` |
| `gcmc` | `raspa3_gcmc` |
| `henry` | `raspa3_henry` |
| `import_raspa3_output` | `raspa3_import_output` |
| `isotherm` | `raspa3_isotherm` |
| `mixture` | `raspa3_mixture` |
| `pore_geometry` | `zeopp_pore_geometry` |
| `pore_size_distribution` | `zeopp_pore_size_distribution` |
| `pore_surface_volume` | `zeopp_pore_surface_volume` |
| `simulate_pxrd` | `pymatgen_simulate_pxrd` |
| `validate_inputs` | `raspa3_validate_inputs` |
| `void_fraction` | `raspa3_void_fraction` |

Start with `recommend_workflow` and `{"engine":"lammps","goal":"self_diffusion","gases":["CH4"],"temperature_k":298}`. Review each dependency. The following operations are experimental.

| Profile | Supported path | Limits |
| --- | --- | --- |
| LAMMPS | Build a rigid host or import reviewed bonded data. Pass `model_uri` to minimization, relaxation or dynamics. Inspect the plan and explicitly confirm before `submit_job`. Read `steps[0].result` via `get_job_result`. Use `relaxed_model_uri` when available after checking residuals. | [Real units](https://docs.lammps.org/units.html), full atom style, periodic 3D LJ, arithmetic sigma, geometric epsilon, no tail correction, optional PPPM. Host ID 0 first, single-site guest IDs positive and unique. Imported data require embedded coefficients, no image flags, harmonic bonds, angles and impropers, OPLS torsions, special scaling 0/0/0.5. No input scripts. |
| Trajectories | Pass `trajectory_uri` to diffusion or RDF. Pass multiple NPT `thermo_uri` values to thermal analysis. Use [paired strains](https://docs.lammps.org/Howto_elastic.html) and externally supplied stresses for elasticity. | Diffusion requires fixed host, fixed cell and unwrapped single-site trajectories. Thermal estimates use restricted box lengths. Check equilibrium and block independence. NPT temperature deviations above 5% are screened out. Fixed bonds cannot predict decomposition. |
| VASP | Choose `action=prepare` or `read`. Read `input_uri` for the files and potential order. Read static XML with a role and explicit neutrality confirmation to obtain `energy_uri`. For C, H, G, H_star and G_star use complex, relaxed host and gas, then frozen host and gas. | Only neutral collinear PBE inputs. No POTCAR redistribution or VASP execution. Supply uncompressed files. Match settings for all energy references, include all guests, and use zero-based host indices for frozen references. [CHGCAR](https://vasp.at/wiki/CHGCAR) grids must match. |
| Bader | Import ACF.dat or prepare local partition using CHGCAR plus a reference or [AECCAR0 and AECCAR2](https://vasp.at/wiki/LAECHG). Review and confirm. Forward `acf_uri` to `bader_analysis`. | Verify atom order and missing vacuum charge. Net charge requires mapped ZVAL values. Install [Bader](https://henkelmanlab.org/code/bader/) separately. |

[Schema examples](../../../quick_start/cases.jsonl) use placeholders. Numerical tests with synthetic forces and densities check interfaces only. Do not treat their outputs as converged MOF or COF properties.

With measurements, start with [numerical analysis](analysis/__init__.py). For new structures, [inspect them](structure_check.py) before requesting a [workflow](recommend_workflow.py). Review inputs and confirm before execution.

For selectivity discrepancies, check direction and absolute loadings in [mixture analysis](raspa3/mixture.py), then [recompute the ratio](analysis/__init__.py). Trace questionable loadings through the [parser](raspa3/import_raspa3_output.py) and [input builder](raspa3/gcmc.py).

## Structure workflow

Register a relative path or upload Base64 data up to 8 MiB. Never expose your whole home directory.

1. Call `health_check`, then `list_objects`. The default page has 50 entries and the maximum is 200. Keep filters unchanged when passing `next_cursor`.
2. Call `register_structure` with one of these examples.

```json
{"source":{"kind":"path","path":"mof.cif"},"material_class_hint":"mof"}
```

```json
{"source":{"kind":"path","path":"cof.cif"},"material_class_hint":"cof"}
```

3. Pass `structure_model.structure_model_id` to `inspect_structure`. If needed, register the same content again with its verified material class. Overlaps, disorder or missing periodic frameworks block downstream analysis.
4. For `curate_structure`, specify complete guest indices, retained elements for disordered sites or fractional hydrogen coordinates. Steps use zero-based indices on the current structure. Retain the original and recheck the new ID. Geometry is strict by default. Explicit `structure_policy="as_is"` retains isolated components with a warning.
5. `pore_geometry` returns global diameters and, with a probe, channel information. `pore_surface_volume` and `pore_size_distribution` require a probe. The native histogram bin width is 0.1 Å. Replace the ID below. This geometric sphere represents no specific gas.

```json
{"structure_model_id":"stm_Example01","engine":"zeopp","probe":{"name":"geometric-sphere","radius_angstrom":1.2}}
```

6. Use `identify_material` in `auto` mode and review `complete` and `warnings`. For `simulate_pxrd` provide `wavelength_angstrom` and an increasing `two_theta_range`, such as 1.5406 and [2,40]. With a successful inspection, independent geometry and diffraction can proceed even if identity is unresolved.
7. Inspect `isError` and `structuredContent`. For truncated output, paginate or read `resource_uri` with `resources/read`. Resources include `pore://structures/{structure_model_id}/file`, `pore://properties/{property_id}`, `pore://calculations/{calculation_id}` and `pore://manuals/{tool}`.

The adsorption adapter targets RASPA3 3.0.28 with rigid frameworks, Lennard-Jones interactions and Lorentz–Berthelot mixing. Set `RASPA3_BIN` and `RASPA3_DATA` for the executable and data directory. Check site compatibility before selecting a [model](../data/README.md). Native RASPA3 charge assignment failed site verification in this version. Use explicit EQeq only on ordered neutral P1 inputs with unique labels. Report absolute and excess loadings separately. Excess loading requires a matching helium void fraction.

With `--adsorption`, `convert_structure` exports registered geometry as `cif`, `poscar`, periodic extended `xyz` or `lammps_data` (atomic style, metal units). Read `conversion.resource_uri` to obtain `content`. Each export is parsed again and checked for composition, lattice metric and periodic site displacement ≤ 10⁻⁵ Å. Inspect `losses` and recheck labels before assigning a force field. Stripping detected charges, constraints or topology requires `allow_lossy=true`. Keep the original for non-geometric metadata.

Use `get_job_result(job_id, direction)` to evaluate an existing mixture point without resubmission. For external absolute loadings, `binary_selectivity` accepts omitted `halfwidths`. A zero denominator or an interval spanning zero prevents a ratio. Marginal widths alone do not determine the ratio uncertainty.

## File guide

### Structure and pores

| File or directory | Purpose |
| --- | --- |
| [`structure_check.py`](structure_check.py) | Register and curate structures, coordinate checks, identify MOFs and assess COF stacking. |
| [`structure_worker.py`](structure_worker.py) | Use ASE and pymatgen in a separate process to handle cells, atomic sites and connectivity. |
| [`zeopp/pore_geometry.py`](zeopp/pore_geometry.py) | Store pore dimensions, surface area, volume and size distributions with probe settings. |
| [`pymatgen/pxrd.py`](pymatgen/pxrd.py) | Simulate powder diffraction over a specified 2θ range and retain peak positions and intensities. |
| [`charges.py`](charges.py) | Map CIF sites to the expanded cell, check charges and repeats, and support optional EQeq assignment. |
| [`raspa3/forcefield.py`](raspa3/forcefield.py) | Validate force field sites and rigid molecules and add the helium probe when required. |

### Simulation and analysis

| File or directory | Purpose |
| --- | --- |
| [`raspa3/gcmc.py`](raspa3/gcmc.py) | Expand templates, convert pressures and build reviewable RASPA3 input bundles. |
| [`raspa3/void_fraction.py`](raspa3/void_fraction.py) | Prepare helium Widom calculations and check cached void fractions for compatibility. |
| [`raspa3/mixture.py`](raspa3/mixture.py) | Set up one mixture state and calculate directional selectivity from absolute molar loadings. |
| [`raspa3/henry.py`](raspa3/henry.py) | Sample the dilute limit at specified temperatures and estimate Henry coefficients and zero-coverage heat. |
| [`raspa3/diffusion.py`](raspa3/diffusion.py) | Prepare NVT trajectories, check the diffusive regime and fit three-dimensional self MSD. |
| [`raspa3/import_raspa3_output.py`](raspa3/import_raspa3_output.py) | Parse RASPA3 text and verify conditions, cutoffs, loading conventions and statistics. |
| [`analysis/__init__.py`](analysis/__init__.py) | Calculate cell metrics, selectivity, heat and MSD fits from measurements without a simulation job. |
| [`visualize.py`](visualize.py) | Plot stored results while preserving point order and gaps. |

### Discovery and execution

| File or directory | Purpose |
| --- | --- |
| [`recommend_workflow.py`](recommend_workflow.py) | Accept research goals and return a read-only plan for review. |
| [`registry.py`](registry.py) | Define adsorption tool contracts and dispatch preparation, submission and result requests. |
| [`catalog.py`](catalog.py) | Locate RASPA3 and its examples and validate bundled model checksums. |
| [`engines.py`](engines.py) | Detect dependencies, run local programs and handle versions, timeouts and geometric results. |
| [`health.py`](health.py) | Report enabled profiles, engine availability and setup diagnostics. |
| [`util/`](util/README.md) | Trace job confirmation, storage, execution, summaries and isolated checks. |
| [`__init__.py`](__init__.py) | Declare the scientific adapter package. Register new tools in the relevant tool table. |

### Structure and analysis packages

| File | Purpose |
| --- | --- |
| [`raspa3/__init__.py`](raspa3/__init__.py) | Group the RASPA3 calculation adapters. |
| [`zeopp/__init__.py`](zeopp/__init__.py) | Group Zeo++ pore analysis. |
| [`ase/__init__.py`](ase/__init__.py) | Validate periodic extended XYZ and geometry-only LAMMPS conversions. |
| [`pymatgen/__init__.py`](pymatgen/__init__.py) | Group pymatgen structure tools. |
| [`mofid/__init__.py`](mofid/__init__.py) | Run the isolated MOF topology adapter. |
| [`mofchecker/__init__.py`](mofchecker/__init__.py) | Run overlap and component checks in the configured interpreter. |
| [`analysis/charge_difference.py`](analysis/charge_difference.py) | Verify frozen fragment mapping and integrate signed density differences. |

### LAMMPS

| File | Purpose |
| --- | --- |
| [`lammps/__init__.py`](lammps/__init__.py) | Define the opt-in LAMMPS contracts and allowed model settings. |
| [`lammps/prepare.py`](lammps/prepare.py) | Expand registered sites and construct a restricted triclinic data file. |
| [`lammps/forcefield.py`](lammps/forcefield.py) | Match reviewed Lennard-Jones types to framework sites and masses. |
| [`lammps/topology.py`](lammps/topology.py) | Check periodic widths, charge, bonds and atom identities. |
| [`lammps/packing.py`](lammps/packing.py) | Place single-site guests at an approved absolute loading. |
| [`lammps/import_model.py`](lammps/import_model.py) | Rebuild full-style data from numeric tables without executing imported commands. |
| [`lammps/dynamics.py`](lammps/dynamics.py) | Prepare minimization, cell relaxation and MD jobs and collect trajectories. |
| [`lammps/diffusion.py`](lammps/diffusion.py) | Project unwrapped displacements and calculate guest pair distributions. |
| [`lammps/thermal.py`](lammps/thermal.py) | Screen NPT blocks and estimate thermal response with fit errors. |
| [`lammps/mechanical.py`](lammps/mechanical.py) | Generate signed strains and estimate stiffness from supplied stresses. |

### VASP and Bader

| File | Purpose |
| --- | --- |
| [`vasp/__init__.py`](vasp/__init__.py) | Define separate file preparation and read modes. |
| [`vasp/inputs.py`](vasp/inputs.py) | Produce PBE input files and an ordered list of required potentials. |
| [`vasp/outputs.py`](vasp/outputs.py) | Check OUTCAR and XML convergence and import comparable static energies. |
| [`vasp/adsorption_energy.py`](vasp/adsorption_energy.py) | Separate relaxed, interaction and deformation energies. |
| [`vasp/electronic.py`](vasp/electronic.py) | Parse DOS and estimate sampled band edges with occupation checks. |
| [`bader/__init__.py`](bader/__init__.py) | Define the independent partition and import operations. |
| [`bader/partition.py`](bader/partition.py) | Verify a reference grid, run a confirmed partition and store ACF output. |
| [`bader/analysis.py`](bader/analysis.py) | Map electron counts to atoms and check charge conservation. |

### MOF design

| File or directory | Purpose |
| --- | --- |
| [`design/__init__.py`](design/__init__.py) | Detect optional packages and model assets. |
| [`design/library.py`](design/library.py) | Store Cartesian fragments, anchor sites, source versions and geometry exports. |
| [`design/candidates.py`](design/candidates.py) | Screen periodic contacts and register candidate CIFs with provenance. |
| [`design/inference.py`](design/inference.py) | Bind model inputs to confirmation and recover individual sample outcomes. |
| [`design/runner.py`](design/runner.py) | Run upstream model scripts in their dedicated interpreters. |
| [`mofun/__init__.py`](mofun/__init__.py) | Find periodic patterns and preview or apply explicit site edits. |
| [`autografs/__init__.py`](autografs/__init__.py) | Build frameworks, edit native slots and extract provisional fragments. |
| [`pormake/__init__.py`](pormake/__init__.py) | Assemble node and edge combinations on installed nets. |
| [`mofflow2/__init__.py`](mofflow2/__init__.py) | Register known-block prediction and unconditional or conditional generation. |
| [`mofdiff/__init__.py`](mofdiff/__init__.py) | Register sampling and latent property optimization. |
