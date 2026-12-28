# Repository file guide

Browse all 200 tracked files. Use Ctrl+F or ⌘F to find a filename, tool or physical quantity.

To update this index, edit the English file descriptions in the relevant README, stage new files and run `python scripts/file_guide.py` from the repository root.

## Repository root

| File | Purpose |
| --- | --- |
| [`.gitattributes`](.gitattributes) | Normalize source line endings while preserving the exact bytes of CIF, JSON, JSONL and CSV files. |
| [`.gitignore`](.gitignore) | Exclude credentials, workspaces, ledgers, test evidence and local builds from Git. |
| [`CITATION.cff`](CITATION.cff) | Provide GitHub with the software title, version and citation credits. |
| [`FILES.md`](FILES.md) | Search all tracked files by name, scientific quantity or purpose. |
| [`LICENSE`](LICENSE) | Set the MIT license terms for the original software. |
| [`README.md`](README.md) | Install the server, connect a client, try DeepSeek and interpret benchmark results. |
| [`THIRD_PARTY.md`](THIRD_PARTY.md) | Identify the licenses for benchmark data, structures, force fields and protocol fixtures. |
| [`pyproject.toml`](pyproject.toml) | Define Python requirements, optional dependencies, package data and the `porous-mcp` command. |
| [`requirements.lock`](requirements.lock) | Pin Python packages for the verification environment. Install external engines separately. |
| [`server.py`](server.py) | Launch the stdio server from a source checkout through `porous.main`. |
| [`start.ps1`](start.ps1) | Start the server from Windows through Ubuntu WSL and forward profile flags. |

## .github/workflows

| File | Purpose |
| --- | --- |
| [`ci.yml`](.github/workflows/ci.yml) | Build the wheel, check documentation, replay offline results, run tests and verify exports on pushes and pull requests. |

## benchmark

| File | Purpose |
| --- | --- |
| [`CITATION.cff`](benchmark/CITATION.cff) | Provide the benchmark version and authorship for citation. |
| [`LICENSE.md`](benchmark/LICENSE.md) | Define the attribution and reuse terms for original tasks, labels and records. |
| [`README.md`](benchmark/README.md) | Replay DeepSeek results and inspect tool failures. |
| [`RESULTS.md`](benchmark/RESULTS.md) | Review the original paired results, regressions, statistical conditions and costs. |
| [`__init__.py`](benchmark/__init__.py) | Expose the benchmark commands through `python -m benchmark.<module>`. |
| [`audit.py`](benchmark/audit.py) | Replay tool calls offline and check arguments, responses and final answers. |
| [`compare.py`](benchmark/compare.py) | Compare accuracy and cost across two complete paired runs of the same model. |
| [`ground.py`](benchmark/ground.py) | Bind labelled inputs, ask DeepSeek to choose an operation and return its MCP field for one question or a full suite. |
| [`provider.py`](benchmark/provider.py) | Filter outgoing requests, reserve the estimated API cost and record token usage. |
| [`reference.py`](benchmark/reference.py) | Calculate independent reference values and assign method labels using the standard library. |
| [`run.py`](benchmark/run.py) | Run the baseline and tool-assisted arms in a fixed order over local stdio. |
| [`score.py`](benchmark/score.py) | Validate answer types and IDs, then compute paired scores by split and task. |
| [`submission.py`](benchmark/submission.py) | Export prompts for a split or score a set of predictions from another model. |
| [`verify_ground.py`](benchmark/verify_ground.py) | Reconstruct routing choices and check input bindings, baseline hashes and delivered fields. |

## benchmark/data

| File | Purpose |
| --- | --- |
| [`README.md`](benchmark/data/README.md) | Find the main prompts, answer keys, source cells and original tool definitions. |
| [`answers.jsonl`](benchmark/data/answers.jsonl) | Supply reference answers, units and tolerances for scoring only. |
| [`cells.json`](benchmark/data/cells.json) | Trace public lattice parameters to versioned structures and checksums. |
| [`questions.jsonl`](benchmark/data/questions.jsonl) | Store each prompt with its ID, split, task, inputs, material family, source and requested unit. |
| [`tools.json`](benchmark/data/tools.json) | Preserve the original tool definitions for compatibility replay. |

## benchmark/engineering

| File | Purpose |
| --- | --- |
| [`README.md`](benchmark/engineering/README.md) | Inspect the separate comparison of engine runs and direct recalculations. |
| [`cases.csv`](benchmark/engineering/cases.csv) | Track the conditions, status and resource use of every engine case, including failures. |
| [`values.csv`](benchmark/engineering/values.csv) | List per-seed values, interval half widths and agreement flags for a subset of completed cases. |

## benchmark/followup

| File | Purpose |
| --- | --- |
| [`README.md`](benchmark/followup/README.md) | Diagnose selectivity direction and heat signs on 12 separate questions. |
| [`answers.jsonl`](benchmark/followup/answers.jsonl) | Specify the expected direction, signed values and tolerances. |
| [`frozen.sha256`](benchmark/followup/frozen.sha256) | Verify frozen diagnostic inputs from the repository root. |
| [`predictions.jsonl`](benchmark/followup/predictions.jsonl) | Record paired model responses and tool calls for offline scoring. |
| [`questions.jsonl`](benchmark/followup/questions.jsonl) | Define the conditions and inputs of the 12 diagnostic questions. |
| [`summary.json`](benchmark/followup/summary.json) | Break down diagnostic scores by task. |
| [`tools.json`](benchmark/followup/tools.json) | Preserve the revised tool schemas used by the diagnostics. |

## benchmark/grounded

| File | Purpose |
| --- | --- |
| [`README.md`](benchmark/grounded/README.md) | Compare the routing pilot with direct delivery of verified MCP fields. |
| [`deepseek-followup.json`](benchmark/grounded/deepseek-followup.json) | Summarize diagnostic argument checks and scores. |
| [`deepseek-followup.jsonl`](benchmark/grounded/deepseek-followup.jsonl) | Record revised diagnostic calls and delivered fields. |
| [`deepseek-main.json`](benchmark/grounded/deepseek-main.json) | Summarize main-suite scores, argument checks and replays. |
| [`deepseek-main.jsonl`](benchmark/grounded/deepseek-main.jsonl) | Record the revised main-suite choices, delivered fields and baseline provenance. |
| [`pilot-followup.json`](benchmark/grounded/pilot-followup.json) | Summarize diagnostic pilot abstentions and scores by group. |
| [`pilot-followup.jsonl`](benchmark/grounded/pilot-followup.jsonl) | Supply diagnostic pilot attempts and baseline answers for hash verification. |
| [`pilot-main.json`](benchmark/grounded/pilot-main.json) | Count main pilot abstentions, transcription mismatches and scores. |
| [`pilot-main.jsonl`](benchmark/grounded/pilot-main.jsonl) | Keep the pilot attempts and original plain answers for main-suite baseline verification. |

## benchmark/results

| File | Purpose |
| --- | --- |
| [`README.md`](benchmark/results/README.md) | Inspect the original paired predictions, aggregate scores and checksums. |
| [`frozen.sha256`](benchmark/results/frozen.sha256) | Check the frozen main-suite inputs from the repository root. |
| [`predictions.jsonl`](benchmark/results/predictions.jsonl) | Keep both arms of the original evaluation, including tool calls and token usage. |
| [`summary.json`](benchmark/results/summary.json) | Summarize accuracy by split and task, including paired gains and losses. |

## benchmark/v2

| File | Purpose |
| --- | --- |
| [`README.md`](benchmark/v2/README.md) | Grade task understanding, workflow order and parameter choices offline. |
| [`REPORT.md`](benchmark/v2/REPORT.md) | Summarize the baseline, acceptance checks and deferred work. |
| [`__main__.py`](benchmark/v2/__main__.py) | Export prompts, validate the catalog and grade JSONL submissions. |
| [`cases.jsonl`](benchmark/v2/cases.jsonl) | Supply natural-language requests and case IDs only. |
| [`catalog.py`](benchmark/v2/catalog.py) | Check schemas, references, scientific constraints and split isolation. |
| [`legacy.sha256`](benchmark/v2/legacy.sha256) | Record the pre-change hashes of legacy data, source modules and schemas. |
| [`method_context.jsonl`](benchmark/v2/method_context.jsonl) | Provide a method hint for the parameter control only. |
| [`references.jsonl`](benchmark/v2/references.jsonl) | Link case IDs to scoring fields in the development catalog. |
| [`scorers.py`](benchmark/v2/scorers.py) | Diagnose intent, workflow and parameter errors independently. |
| [`selfcheck.py`](benchmark/v2/selfcheck.py) | Probe the scorers with synthetic valid and invalid plans. |
| [`split_manifest.json`](benchmark/v2/split_manifest.json) | Track group membership and reserve empty training and test splits. |
| [`vocabulary.json`](benchmark/v2/vocabulary.json) | List response labels without case mappings, pairings or step order. |

## datasets

| File | Purpose |
| --- | --- |
| [`README.md`](datasets/README.md) | Browse reference structures and planning tasks. |
| [`__init__.py`](datasets/__init__.py) | Expose dataset preparation as a local Python package. |
| [`create_data.py`](datasets/create_data.py) | Build planning snapshots and append prepared jobs to new collections. |
| [`dataset.json`](datasets/dataset.json) | Map each reference sample to its material class, relative path and SHA-256 checksum. |
| [`jobs.py`](datasets/jobs.py) | Parse CIF, RASPA3 and Zeo++ inputs and verify record identity. |
| [`validate_data.py`](datasets/validate_data.py) | Validate a repository, planning snapshot or candidate collection offline. |

## datasets/v2

| File | Purpose |
| --- | --- |
| [`README.md`](datasets/v2/README.md) | Define planning tasks, workflow dependencies and parameter constraints. |
| [`parameters.jsonl`](datasets/v2/parameters.jsonl) | Specify physical conditions, model choices, reasons and numerical bounds. |
| [`provenance.jsonl`](datasets/v2/provenance.jsonl) | Identify each hypothetical material, original case, license and split group. |
| [`tasks.jsonl`](datasets/v2/tasks.jsonl) | Map requests to intent, missing fields, outputs and scoring references. |
| [`workflows.jsonl`](datasets/v2/workflows.jsonl) | Define acceptable methods, prerequisite edges, inputs and forbidden shortcuts. |

## datasets/v2/schema

| File | Purpose |
| --- | --- |
| [`parameter.json`](datasets/v2/schema/parameter.json) | Validate canonical units, physical domains and decision rules. |
| [`structure.json`](datasets/v2/schema/structure.json) | Validate the provenance of a hypothetical material. |
| [`task.json`](datasets/v2/schema/task.json) | Validate task metadata, goals and planning scope. |
| [`workflow.json`](datasets/v2/schema/workflow.json) | Validate method routes and dependency pairs. |

## examples

| File | Purpose |
| --- | --- |
| [`README.md`](examples/README.md) | Walk through structure registration and adsorption planning with Google ADK. |

## examples/google-adk

| File | Purpose |
| --- | --- |
| [`README.md`](examples/google-adk/README.md) | Connect Google ADK, reuse compatible prerequisites and confirm adsorption plans. |
| [`adsorption.py`](examples/google-adk/adsorption.py) | Preview the RASPA3 example and run it only with explicit `--confirm-example` approval. |
| [`checkresult.py`](examples/google-adk/checkresult.py) | Check tool discovery, declarations and core calls through ADK and write a verification record. |

## examples/google-adk/strus

| File | Purpose |
| --- | --- |
| [`README.md`](examples/google-adk/strus/README.md) | Locate the original MOF and COF samples used in temporary workspaces. |

## quick_start

| File | Purpose |
| --- | --- |
| [`README.md`](quick_start/README.md) | Check that Google ADK can connect to MCP without a model key. |
| [`agent.py`](quick_start/agent.py) | Create a temporary workspace and an MCP toolset, list core tools and call `health_check`. |
| [`quick_start.sh`](quick_start/quick_start.sh) | Select a Python environment and run the ADK connection check. |

## references

| File | Purpose |
| --- | --- |
| [`CURATED-COFs-LICENSE.txt`](references/CURATED-COFs-LICENSE.txt) | Retain the MIT license distributed with the CURATED-COFs structure. |
| [`MOFid-LICENSE.txt`](references/MOFid-LICENSE.txt) | Retain the GPL v2 license distributed with the MOFid structure. |
| [`README.md`](references/README.md) | Inspect the two original CIFs, their provenance and upstream licenses. |
| [`cof.cif`](references/cof.cif) | Use the original COF-5 structure to check layer topology, stacking and interlayer distance. |
| [`mof.cif`](references/mof.cif) | Use the original P1-IRMOF-1 structure to check registration, geometry and MOF identification. |

## scripts

| File | Purpose |
| --- | --- |
| [`README.md`](scripts/README.md) | Start the service, build dependencies, run checks and export releases. |
| [`adk_check.py`](scripts/adk_check.py) | Forward the original verification command to the Google ADK example. |
| [`build_mofid.sh`](scripts/build_mofid.sh) | Download and build MOFid and its dependencies with a local compiler. |
| [`check_simulations.py`](scripts/check_simulations.py) | Check raw engine output and MSD tables without launching the engine again. |
| [`export_release.py`](scripts/export_release.py) | Export reviewed project and benchmark archives with secret checks and SHA-256 manifests. |
| [`file_guide.py`](scripts/file_guide.py) | Generate the file index from README tables and detect missing, duplicate or broken entries. |
| [`guards.py`](scripts/guards.py) | Exercise confirmation, duplicate submission, expiration and reconnection on the isolated service. |
| [`index_run.py`](scripts/index_run.py) | Index an existing run, including its environment, results, inputs and hashes. |
| [`reference_run.py`](scripts/reference_run.py) | Copy reference CIFs to a test workspace and record real stdio responses and timings. |
| [`serve.sh`](scripts/serve.sh) | Select Python and the workspace, forward profile flags and start the stdio server. |
| [`verify.sh`](scripts/verify.sh) | Run the isolated service, reference structures, ADK checks and pytest in a fresh evidence directory. |
| [`verify_simulations.py`](scripts/verify_simulations.py) | Run real CPU simulations, including adsorption and MD, after explicit confirmation. |

## src

| File | Purpose |
| --- | --- |
| [`README.md`](src/README.md) | Start here for the Python package, request routing and scientific modules. |

## src/porous

| File | Purpose |
| --- | --- |
| [`README.md`](src/porous/README.md) | Trace server startup, request handling, scientific modules and domain schemas. |
| [`__init__.py`](src/porous/__init__.py) | Expose the server version for initialization and provenance. |
| [`adk_guard.py`](src/porous/adk_guard.py) | Check whether an ADK turn changes the requested pore-size histogram resolution. |
| [`contracts.py`](src/porous/contracts.py) | Define core and validation-only tool contracts and shared fields. |
| [`env.py`](src/porous/env.py) | Locate Zeo++, MOFid and the structure worker from configuration and installed packages. |
| [`grounding.py`](src/porous/grounding.py) | Bind labelled measurements to read-only operations and extract fields with units. |
| [`init_mcp.py`](src/porous/init_mcp.py) | Handle MCP initialization, tool discovery and calls, resources and prompts. |
| [`main.py`](src/porous/main.py) | Parse workspace and profile options and read newline-delimited JSON-RPC requests. |
| [`manuals.json`](src/porous/manuals.json) | Record upstream documentation sources, versions and licensing notes. |
| [`prompt.py`](src/porous/prompt.py) | Maintain shared Chinese and English agent instructions and discoverable MCP prompts. |
| [`server.py`](src/porous/server.py) | Support `python -m porous.server` and the earlier Python import paths. |
| [`service.py`](src/porous/service.py) | Assemble the enabled tools, validate inputs and return structured results or errors. |

## src/porous/data

| File | Purpose |
| --- | --- |
| [`LICENSE.md`](src/porous/data/LICENSE.md) | Preserve attribution and licensing for bundled RASPA3 data. |
| [`README.md`](src/porous/data/README.md) | Inspect bundled model definitions, checksums and the evidence behind recommendations. |
| [`manifest.json`](src/porous/data/manifest.json) | Map each RASPA3 example to its sources, units, mixing rule, file paths and checksums. |
| [`recommendations.json`](src/porous/data/recommendations.json) | Link structure versions to scientific evidence, parameter choices and applicability warnings. |

## src/porous/data/forcefields

| File | Purpose |
| --- | --- |
| [`README.md`](src/porous/data/forcefields/README.md) | Locate framework atom types and force field parameters. |

## src/porous/data/forcefields/Cu-BTC

| File | Purpose |
| --- | --- |
| [`force_field.json`](src/porous/data/forcefields/Cu-BTC/force_field.json) | Define atom types, nonbonded interactions and mixing rules for the Cu-BTC CO₂ example. |

## src/porous/data/forcefields/IRMOF-1

| File | Purpose |
| --- | --- |
| [`force_field.json`](src/porous/data/forcefields/IRMOF-1/force_field.json) | Define atom types, nonbonded interactions and mixing rules for the IRMOF-1 CO₂ and methane example. |

## src/porous/data/molecules

| File | Purpose |
| --- | --- |
| [`README.md`](src/porous/data/molecules/README.md) | Locate gas models by framework and species. |

## src/porous/data/molecules/Cu-BTC

| File | Purpose |
| --- | --- |
| [`CO2.json`](src/porous/data/molecules/Cu-BTC/CO2.json) | Specify the CO₂ geometry and sites paired with the Cu-BTC example. |

## src/porous/data/molecules/IRMOF-1

| File | Purpose |
| --- | --- |
| [`CO2.json`](src/porous/data/molecules/IRMOF-1/CO2.json) | Specify the CO₂ model for the IRMOF-1 mixture. |
| [`methane.json`](src/porous/data/molecules/IRMOF-1/methane.json) | Specify the methane model for the IRMOF-1 mixture. |

## src/porous/modules

| File | Purpose |
| --- | --- |
| [`README.md`](src/porous/modules/README.md) | Find structure, pore, adsorption, diffusion and job execution code. |
| [`__init__.py`](src/porous/modules/__init__.py) | Declare the scientific adapter package. Register new tools in the relevant tool table. |
| [`analysis.py`](src/porous/modules/analysis.py) | Calculate cell metrics, selectivity, heat and MSD fits from measurements without a simulation job. |
| [`catalog.py`](src/porous/modules/catalog.py) | Locate RASPA3 and its examples and validate bundled model checksums. |
| [`charges.py`](src/porous/modules/charges.py) | Map CIF sites to the expanded cell, check charges and repeats, and support optional EQeq assignment. |
| [`diffusion.py`](src/porous/modules/diffusion.py) | Prepare NVT trajectories, check the diffusive regime and fit three-dimensional self MSD. |
| [`engines.py`](src/porous/modules/engines.py) | Detect dependencies, run local programs and handle versions, timeouts and geometric results. |
| [`forcefield.py`](src/porous/modules/forcefield.py) | Validate force field sites and rigid molecules and add the helium probe when required. |
| [`gcmc.py`](src/porous/modules/gcmc.py) | Expand templates, convert pressures and build reviewable RASPA3 input bundles. |
| [`health.py`](src/porous/modules/health.py) | Report enabled profiles, engine availability and setup diagnostics. |
| [`henry.py`](src/porous/modules/henry.py) | Sample the dilute limit at specified temperatures and estimate Henry coefficients and zero-coverage heat. |
| [`import_raspa3_output.py`](src/porous/modules/import_raspa3_output.py) | Parse RASPA3 text and verify conditions, cutoffs, loading conventions and statistics. |
| [`mixture.py`](src/porous/modules/mixture.py) | Set up one mixture state and calculate directional selectivity from absolute molar loadings. |
| [`pore_geometry.py`](src/porous/modules/pore_geometry.py) | Store pore dimensions, surface area, volume and size distributions with probe settings. |
| [`pxrd.py`](src/porous/modules/pxrd.py) | Simulate powder diffraction over a specified 2θ range and retain peak positions and intensities. |
| [`recommend_workflow.py`](src/porous/modules/recommend_workflow.py) | Accept research goals and return a read-only plan for review. |
| [`registry.py`](src/porous/modules/registry.py) | Define adsorption tool contracts and dispatch preparation, submission and result requests. |
| [`structure_check.py`](src/porous/modules/structure_check.py) | Register and curate structures, coordinate checks, identify MOFs and assess COF stacking. |
| [`structure_worker.py`](src/porous/modules/structure_worker.py) | Use ASE and pymatgen in a separate process to handle cells, atomic sites and connectivity. |
| [`visualize.py`](src/porous/modules/visualize.py) | Plot stored results while preserving point order and gaps. |
| [`void_fraction.py`](src/porous/modules/void_fraction.py) | Prepare helium Widom calculations and check cached void fractions for compatibility. |

## src/porous/modules/util

| File | Purpose |
| --- | --- |
| [`README.md`](src/porous/modules/util/README.md) | Trace job confirmation, storage, execution, summaries and isolated checks. |
| [`__init__.py`](src/porous/modules/util/__init__.py) | Mark the shared utility package without starting background jobs on import. |
| [`comm.py`](src/porous/modules/util/comm.py) | Manage preparation, confirmation tokens, cancellation and idempotent job submission. |
| [`common.py`](src/porous/modules/util/common.py) | Share JSON validation, size limits, identifiers, hashes and timestamps. |
| [`store.py`](src/porous/modules/util/store.py) | Persist and retrieve structures, calculations and properties through resources and paginated lists. |
| [`summary.py`](src/porous/modules/util/summary.py) | Render structured results with units, uncertainty, loading basis and error guidance. |
| [`validation.py`](src/porous/modules/util/validation.py) | Exercise job transitions in an isolated counter without running a simulation. |
| [`worker.py`](src/porous/modules/util/worker.py) | Execute the local engine in a separate process, track timeouts and collect step results. |

## src/porous/schemas

| File | Purpose |
| --- | --- |
| [`README.md`](src/porous/schemas/README.md) | Check the fields and constraints of domain objects. |
| [`calculation.json`](src/porous/schemas/calculation.json) | Identify a calculation, its structure, calculation type and provenance. |
| [`conditions.json`](src/porous/schemas/conditions.json) | Define temperature, pressure, adsorbates and other calculation conditions. |
| [`error.json`](src/porous/schemas/error.json) | Specify error codes, explanations, retry guidance and alternatives. |
| [`isotherm_dataset.json`](src/porous/schemas/isotherm_dataset.json) | Group pressure points for one adsorbate and loading convention. |
| [`job.json`](src/porous/schemas/job.json) | Describe job state, confirmation and progress. |
| [`material.json`](src/porous/schemas/material.json) | Describe material identity, class, sources and external identifiers. |
| [`property.json`](src/porous/schemas/property.json) | Define the value, unit, method and conditions of a single property. |
| [`provenance.json`](src/porous/schemas/provenance.json) | Record engine versions, parameters and the basis for reproducing a result. |
| [`structure_model.json`](src/porous/schemas/structure_model.json) | Link a concrete structure version to its material, content hash and transformations. |

## src/porous/workflows

| File | Purpose |
| --- | --- |
| [`README.md`](src/porous/workflows/README.md) | Plan scientific steps, review risks and aggregate isotherms and working capacities. |
| [`__init__.py`](src/porous/workflows/__init__.py) | Expose planning and aggregation separately from individual calculations. |
| [`isotherm.py`](src/porous/workflows/isotherm.py) | Collect validated points and compute high-minus-low working capacity while preserving gaps. |
| [`recommendation.py`](src/porous/workflows/recommendation.py) | Map a research goal to steps, missing information and reusable prerequisite results. |
| [`scientific_review.py`](src/porous/workflows/scientific_review.py) | Recheck model applicability, parameter sources and scientific risks against the proposed settings. |

## tests

| File | Purpose |
| --- | --- |
| [`README.md`](tests/README.md) | Choose unit and integration checks for the component you changed. |
| [`budget.json`](tests/budget.json) | Set tool-list byte and ADK token thresholds independently of API spending. |
| [`test_adsorption.py`](tests/test_adsorption.py) | Test plans, confirmation, concurrency, failures and parsing with controlled inputs. |
| [`test_analysis.py`](tests/test_analysis.py) | Test numerical tools, paired scoring and real stdio replay. |
| [`test_contract.py`](tests/test_contract.py) | Check MCP negotiation, tool contracts, payload limits and validation-only jobs. |
| [`test_dataset.py`](tests/test_dataset.py) | Check byte-for-byte rebuilds, incremental imports and invalid job inputs. |
| [`test_grounding.py`](tests/test_grounding.py) | Check input binding, field extraction, transcription errors and single-request routing. |
| [`test_planning.py`](tests/test_planning.py) | Exercise offline scoring, alternative workflows and invalid scientific inputs. |
| [`test_recommendations.py`](tests/test_recommendations.py) | Verify that recommendations are read-only and flag conflicting evidence or cutoffs. |
| [`test_science.py`](tests/test_science.py) | Test structure formats, occupancies, guests, stacking and reference structures. |
| [`test_tasks.py`](tests/test_tasks.py) | Check model data, selectivity direction, heat signs, MSD fits and unresolved results. |

## tests/fixtures

| File | Purpose |
| --- | --- |
| [`MCP-LICENSE`](tests/fixtures/MCP-LICENSE) | Preserve the upstream license for the protocol schema. |
| [`README.md`](tests/fixtures/README.md) | Browse protocol examples, invalid inputs and the upstream schema. |
| [`mcp-schema.json`](tests/fixtures/mcp-schema.json) | Validate protocol messages against the upstream MCP schema. |

## tests/fixtures/examples

| File | Purpose |
| --- | --- |
| [`01_register_structure.json`](tests/fixtures/examples/01_register_structure.json) | Register a relative workspace path and distinguish the returned material and structure IDs. |
| [`02_pore_geometry.json`](tests/fixtures/examples/02_pore_geometry.json) | Illustrate pore dimensions, units, calculation methods and provenance. |
| [`03_identify_material.json`](tests/fixtures/examples/03_identify_material.json) | Show a material identification request and its identifiers. |
| [`04_bet_surface_area.json`](tests/fixtures/examples/04_bet_surface_area.json) | Illustrate a proposed BET surface area extension unavailable in the production tool list. |
| [`05_gcmc_prepare_submit.json`](tests/fixtures/examples/05_gcmc_prepare_submit.json) | Illustrate legacy isotherm preparation, approval, repeat submission and expiry. |
| [`06_guardrail_refusal.json`](tests/fixtures/examples/06_guardrail_refusal.json) | Show the expected `NOT_APPLICABLE` response when MOFid is requested for a COF. |
| [`07_health_check.json`](tests/fixtures/examples/07_health_check.json) | Illustrate service capabilities and engine versions. |
| [`README.md`](tests/fixtures/examples/README.md) | Inspect requests, successful responses, expected refusals and illustrative extensions. |

## tests/fixtures/invalid

| File | Purpose |
| --- | --- |
| [`01_register_structure.json`](tests/fixtures/invalid/01_register_structure.json) | Reject `kind=file` in place of `kind=path` for a relative workspace path. |
| [`02_pore_geometry.json`](tests/fixtures/invalid/02_pore_geometry.json) | Detect mismatched probe radii in the reported conditions and provenance. |
| [`README.md`](tests/fixtures/invalid/README.md) | Identify unsupported fields and obsolete request formats. |

## tests/integrate_test

| File | Purpose |
| --- | --- |
| [`README.md`](tests/integrate_test/README.md) | Check prerequisites and commands for integration tests and opt-in engine runs. |
