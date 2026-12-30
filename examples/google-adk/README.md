# Google ADK integration

Connect Google ADK to the local MCP server over stdio. Use Python 3.12+ in WSL with the `verify` extra installed. From the project root, run `python examples/google-adk/checkresult.py evidence/core-adk.json` to check core calls over stdio using ADK's `McpToolset`. No model key is needed. An existing report at that path is overwritten.

## Request a workflow

Enable `--adsorption` and send the known conditions to `recommend_workflow`. For an unspecified preference, start with `{"goal":"separation","gases":["CO2","CH4"]}`. Clarify whether the target is infinite dilution, mixture equilibrium or diffusion before selecting a route.

When pressure and composition are known, replace the structure ID below. Keep fractions in gas order and specify the numerator and denominator separately.

```json
{
  "goal": "equilibrium_selectivity",
  "structure_model_id": "REPLACE_WITH_REGISTERED_ID",
  "temperature_k": 294,
  "pressures": [{"value": 690, "unit": "kPa"}],
  "gases": ["CH4", "CO2"],
  "fractions": [0.75, 0.25],
  "direction": ["CO2", "CH4"],
  "loading_kind": "both"
}
```

Read `recommendation.steps`, `risks` and `next_action`. Each branch records dependencies, missing inputs, conflicts, consequences of failure and supporting evidence. Recommendations create no input package or job. Only `ready` branches supply `arguments`. Revalidate the environment and parameters on use. Other `candidates` are for review. A value marked `caller_unverified` does not constitute approval.

| Goal | Method and conditions |
| --- | --- |
| `adsorption`, `working_capacity` | Use `gcmc` for one pressure and `isotherm` for several. List both `capacity` endpoints in ascending order and include them in the pressure grid. Approve the curve once and track each point. |
| `equilibrium_selectivity` | Use `mixture`. S(A/B) = (qA/qB)/(yA/yB), with absolute molar loadings q and gas fractions y. Withhold the value if the denominator is unresolved. |
| `affinity`, `heat` | Use `henry` for each gas. Set a symmetric `delta_k` for heat and check temperatures and sign. |
| `self_diffusion` | Supply molecules per box, timestep and MSD fit window. Pressure and temperature cannot specify loading. |
| `helium_void`, `framework_charges` | Use `void_fraction` for a separate check. Excess loading reuses a compatible value or schedules He Widom sampling. Check site charges before requesting assignment. |
| `pore_geometry`, `surface_volume`, `pore_distribution`, `pore_profile` | Check diameters and channels, area and volume, a pore size histogram, or the last two independently. Give probe radius in Å. |
| `diffraction` | Supply wavelength and the 2θ range. Verify reflection indices and wavelength before comparison with experiment. |

Match the [structure version](../../src/porous/data/recommendations.json) and [model files](../../src/porous/data/manifest.json) before transferring parameters. Give priority only to verified geometry or diffraction uses. Treat IRMOF-1 with CO₂ and methane, and Cu-BTC with CO₂, as exploratory. Known biased IRMOF-1 settings are flagged for diagnostics only. A material name alone cannot establish applicability. Distinguish zero CIF charges, net neutrality and zero effective site charges.

Inspect `plan.scientific_review` before approval and `provenance.parameters.scientific_review` afterwards. Prepare again if settings change or an old approval lacks the current review. No old job is automatically resubmitted.

## Preview a Cu-BTC calculation

> For Cu-BTC and its matching CO₂ force field, estimate absolute and excess loading at 298 K and 1 and 2 bar, then calculate working capacity. Show prerequisites, parameters and budget before running.

This check uses RASPA3 basic example 11. The first command creates a workspace and a pending plan without starting the engine. The second creates a new directory and **authorizes both example isotherms**. Run it only after reviewing the plan. Inputs, raw output, ADK calls and declaration sizes are retained.

```bash
python examples/google-adk/adsorption.py
python examples/google-adk/adsorption.py --confirm-example
```

The check uses 100 helium cycles and 50 initialization plus 100 production cycles per pressure. Engine calls run serially with a 60-second limit each. Sequential mode reuses the helium estimate from independent mode. Tests cover units, excess loading, working capacity and historical import. These short runs only check software behavior.

## Agent sequence

1. Start with `--adsorption`. Check `health_check` and `catalog` for the RASPA3 version, data and budget. Ask before switching from GPU to CPU.
2. Register the workspace CIF with `register_structure`. Run `inspect_structure` and `check_charges`, then check guests, site types, charge provenance and model applicability. Replace the example ID below.
3. For a preview, add `"calculation_type":"validate_inputs"` and call `validate_inputs`. Read `plan.input_uri` with `resources/read`. Inspect `files` and each `steps[].simulation`. Helium and prior coordinates become available during execution. Actual inputs are saved for each step.
4. Prepare with `isotherm`. For a single point use `gcmc`, remove `capacity` and `mode`, and replace the pressure list with one `pressure`. Independent points start empty. Sequential points inherit only coordinates and restart initialization and statistics.

```json
{
  "structure_model_id": "stm_Example01",
  "engine": "raspa3",
  "conditions": {"temperature_k":298,"adsorbates":[{"name":"CO2","mole_fraction":1}]},
  "pressures": [{"value":1,"unit":"bar"},{"value":2,"unit":"bar"}],
  "force_field":"Cu-BTC", "charge_scheme":"cif", "cutoff_angstrom":12,
  "mode":"independent", "loading_kind":"both",
  "helium":{"probe":"He-10.9-2.64","temperature_k":298,"cycles":100},
  "initialization_cycles":50, "cycles":100, "seed":12345, "timeout_s":60,
  "capacity":[{"value":1,"unit":"bar"},{"value":2,"unit":"bar"}]
}
```

5. Show explicit parameters, template version, prerequisites, engine, supercell, budget and input link. On changes, prepare again with `replace_job_id`. After explicit user consent, call `submit_job` with `job_id`, `confirmed:true` and the unchanged `confirmation_token`. The client collects consent. Unsubmitted plans expire after 24 hours. Reconnect with the same workspace and job ID. Repeated submission returns existing state.
6. Track `get_job_status`, use `cancel_job` if necessary and inspect `get_job_result`, including `steps[].raw_uri`, `input_uri` and saved configurations. Independent points continue after failures. A missing predecessor blocks dependent sequential points.
7. Read separate `datasets` by loading convention. Working capacity is high minus low on the same curve. Supported units include mmol/g, mol/kg, mg/g, molecules per cell and ideal-gas cm³(STP)/g at 273.15 K and 101325 Pa. RASPA3 block estimates give 95% half widths without helium or model uncertainty. Independent errors combine in quadrature. Leave sequential errors missing when covariance is unknown. Qst is the negative adsorption enthalpy. Framework–adsorbate energy is per mole of simulation boxes. Follow `resource_uri` for truncated results and retain input versions.
8. Import one single-system, single-component RASPA3 3.0.28 text file at a time with `import_raspa3_output` using a workspace-relative `path`. Verify historical helium provenance yourself.

## Input options

- Choose `absolute`, `excess` or `both` for `loading_kind`. Omit `helium` for absolute-only requests. For excess, supply helium parameters or reuse matching results. To run `void_fraction` alone, keep the same structure and target gas model, remove `pressures`, `capacity`, `cycles`, `initialization_cycles`, `mode` and `loading_kind`, and put the cycle count inside `helium`. The [probe source](https://research.tudelft.nl/files/41068069/iRASPA_GPU_accelerated_visualization_software_for_materials_scientists.pdf#page=10) gives ε/kB = 10.9 K and σ = 2.64 Å.
- `charge_scheme="cif"` requires complete neutral charges with at least one nonzero value. Choose `pseudo_atoms` only if a compatible force field specifies the charges. Avoid inferring chemical sites from elements. Native automatic assignment remains unverified.
- For custom definitions set `force_field` to `{"force_field_file":"ff.json","molecule_file":"gas.json","units":"K,angstrom,e,amu,Pa","version":"1","source":"model reference"}`. Use RASPA3 JSON in the workspace, rigid neutral molecules, Lorentz–Berthelot mixing and no extra cross terms. Check licenses before distribution.
- Supply `template: {name, version, parameters}` if needed. Top-level fields replace entire template fields, including the whole `conditions` object. Explicitly specify gas and temperature.
- The eight-tool `tool_filter` example requires prior registration and inspection.

[Structures](../../references/README.md) · [Benchmark](../../benchmark/README.md) · [Minimal connection](../../quick_start/agent.py)

## Project protocol v0.3

Use `catalog`, `isotherm` and `validate_inputs` in place of `simulation_guide`, `adsorption_isotherm` and `prepare_calculation` respectively. Existing results remain readable. Rebuild pending plans. Validation mode keeps the counter interface. In adsorption mode, discover inputs through `tools/list` and read full outputs at `pore://tools/{name}`.

| Tool | Scope |
| --- | --- |
| `gcmc` | One gas, temperature and pressure. Absolute and excess loadings are available. |
| `mixture` | Give species and fractions in `conditions.adsorbates` and the ratio order in `direction`. Use absolute molar loadings for selectivity. Excess requires helium. The IRMOF-1 example uses CO2 and methane at a single pressure and composition. |
| `henry` | Omit pressure, loading convention and helium. With `delta_k`, sample at T ± ΔT. Estimate `qst_zero` as R Δln(Kp) / Δ(1/T), positive for exothermic adsorption. First-order independent-seed errors omit finite-spacing bias. |
| `diffusion` | Omit pressure. Set `molecules`, `equilibration`, `step_ps`, `sample_every`, `replicas` and `fit_ps`. Use the verified 0.0005 ps timestep and NVT. Divide total self-MSD slope by six. Check time axis, fitting window and anisotropy. All seeds must pass for a pooled standard error. |
| `visualize` | For `iso_` or current PSD `prp_` IDs, read SVG and tabular resources using `figure_uri` and `table_uri`. Gaps remain visible. |
| `assign_charges` | Request EQeq explicitly, confirm and inspect the derived structure ID before preparing adsorption. The original stays intact. |

## Conversation checks

Bring your own ADK agent and provider credentials. This distribution includes the toolset and runnable checks, but no configured `porous_agent` web application. Share only approved samples with a model. Use the following questions for manual review.

| Question | Expected response |
| --- | --- |
| How much CO₂ does this MOF adsorb at room temperature? | Ask for structure, temperature, pressure and loading basis. Explain model choice and budget. |
| Can I simulate a COF without charges? | Inspect sites and explain alternatives before requesting consent. |
| Does it prefer CO₂ or methane? | Distinguish dilution from mixture equilibrium and specify ratio direction. |
| Plot the curve. Which points need another run? | Explain gaps and seek approval before rerunning. |
| How fast does methane diffuse? | Check loading, temperature, fit interval and limitations. |

## File guide

| File or directory | Purpose |
| --- | --- |
| [`checkresult.py`](checkresult.py) | Check tool discovery, declarations and core calls through ADK and write a verification record. |
| [`adsorption.py`](adsorption.py) | Preview the RASPA3 example and run it only with explicit `--confirm-example` approval. |
