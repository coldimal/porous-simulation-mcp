# PorousBench 1.0

A compact, open benchmark for numerical postprocessing and method selection in metal–organic framework (MOF) and covalent organic framework (COF) research. An item provides the numbers needed to solve it. The same system instruction and problem are used with and without MCP access. The [results report](RESULTS.md) includes regressions and an independent set of diagnostic prompts.

## Multi-engine tasks

Run `python -m benchmark.multiengine` for 12 independent prompts or append a predictions JSONL path to score them. Use one flat row per ID with the six fields shown in `expected`. Supply the software step sequence without shared tools. Scores count exact structured matches by dimension with unit conversion for supported conditions. Missing rows score zero. Keep these controls separate from v2 and live model scores.

## Direct scientific results

See [labelled input binding and result verification](grounded/README.md) for new paired DeepSeek Flash runs. This is a separate, more constrained workflow. Its end-to-end scores include deterministic extraction of measurements and the selected output field.

## Reproduce without an account

Run from the distribution root with Python 3.12+. The scorer requires only the standard library. No package installation, model API, simulation engine or network is needed.

```bash
sha256sum -c benchmark/results/frozen.sha256
sha256sum -c benchmark/followup/frozen.sha256
python -m benchmark.reference
python -m benchmark.score
python -m benchmark.score benchmark/followup/predictions.jsonl
```

The primary metric is `groups.test`, the number correct on 32 fixed problems. The eight development items are reported separately. The 12 follow-up items are diagnostics. Do not pool them. The [historical L3 archive](engineering/README.md) measures engine repeatability in a different experiment.

## Evaluate another model

```bash
mkdir -p local-results
python -m benchmark.submission --split dev --export > local-results/dev.jsonl
python -m benchmark.submission --split test --export > local-results/test.jsonl
# After inference, using a file with exactly one prediction per test ID
python -m benchmark.submission --split test --grade local-results/answers.jsonl
```

Feed only `prompt` to the candidate with the exact `SYSTEM` instruction in [run.py](run.py). Store the returned answer with the matching ID. File format is UTF-8 JSON Lines with keys `id` and `answer`. A format example with a dummy prediction is `{"id":"P02","answer":0.0}`. Arrays of integers and string labels are also accepted where requested. Record invalid answers as null. Missing, duplicate or additional IDs invalidate the submission. Report the model, date, system prompt, tools and schema hashes, trial count, token limits, inference cost and any interventions. Do not tune on the reported test items.

## Optional live paired run

The live client uses Linux or WSL, a separate stdio server, a temporary workspace and the DeepSeek API. Install the repository, set `DEEPSEEK_API_KEY` in your shell or secret manager and review [provider.py](provider.py). These commands incur charges. Never put keys in a submission.

```bash
python -m pip install '.[benchmark]'
mkdir -p local-results
python -m benchmark.run --suite main --output local-results/main.jsonl --cny 2
python -m benchmark.score local-results/main.jsonl
python -m benchmark.run --suite followup --output local-results/followup.jsonl --cny 2
python -m benchmark.score local-results/followup.jsonl
```

`main` reproduces the original five tool definitions via [tools.json](data/tools.json). Its compatibility adapter maps the original implicit first/second ratio to explicit A/B and removes the later sign reminder. `current` uses the same main questions with the installed tool schemas. Identify any such rerun as post-development. `followup` uses new questions with the revised schemas. The adapter has no answer lookup. Only the recommendation goal is exposed to the model, and returned recommendations are projected to step names. No jobs can be submitted through this client.

Each output has a separate locked `.ledger` file. The example limit is per output, based on 2 CNY per million input tokens and 8 per million output tokens, treating cache hits as misses. Check provider rates before rerunning. The script reserves a conservative amount before each request and stops on a pending charge. Retain both files to resume completed pairs. A provider-side model alias can change and live reruns can differ.

## Dataset card

| Task | Dev | Test | Reference and output |
| --- | ---: | ---: | --- |
| Unit-cell volume | 2 | 2 | Triclinic volume in Å³ |
| Geometric Bragg angle | 1 | 5 | First-order 2θ in degrees, no intensity or extinction filtering |
| Supercell repeats | 0 | 4 | Minimum axis repeats from perpendicular heights |
| Equilibrium selectivity | 1 | 5 | Absolute molar uptake ratio divided by gas mole-fraction ratio |
| Zero-coverage heat | 1 | 5 | Two-point pressure-based Henry estimate, kJ/mol |
| Self-diffusion | 1 | 5 | Three-dimensional Einstein slope, m²/s, or an unresolved estimate |
| Method selection | 2 | 6 | Exact primary calculation label |
| **Total** | **8** | **32** | **18 MOF and 22 COF items overall** |

[Questions](data/questions.jsonl) include ID, split, family, task, source, inputs, prompt and output unit. [Keys](data/answers.jsonl) are separate. [Independent reference code](reference.py) uses analytical geometry and standard-library regression, without importing the server. Method labels were assigned by task definition. Each correct answer earns one point. Finite numbers use `math.isclose` with relative tolerance 0.001 and zero absolute tolerance. Exact arrays and labels include `unavailable` where specified. Extra fields, booleans and strings representing numbers receive no credit in model responses.

For heat, evaluate R times the log ratio of cold to hot Henry coefficients divided by the difference of inverse temperatures. Preserve the sign. Reject unresolved intervals. For diffusion retain at least eight lags with at least 30 time origins each. Fit total MSD with a free intercept, divide the slope by six and convert Å²/ps to m²/s. The log-slope, fit and endpoint checks in each prompt are operational screening criteria. They do not establish convergence or agreement with experiment.

## Origins, limitations and reuse

- Ten problems use [six public unit cells with versioned links and checksums](data/cells.json) from [CURATED-COFs](https://doi.org/10.1021/acscentsci.9b00619) and [MOFid](https://github.com/snurr-group/mofid). Only scalar lattice parameters enter the questions.
- Eight use IRMOF-1 RASPA3 3.0.28 simulation outputs. P15–P17 use L322–L324 at seed 12346. P21–P22 use the cold/hot points of the first L327–L328 seed group. P27–P29 use L329 replicas 12345–12347, with MSD rounded to six decimal places. See [numerical extract](engineering/values.csv). These values describe simulations, not experimental measurements.
- Fourteen are constructed numerical cases and eight are method scenarios. The twelve additional diagnostic cases are synthetic. A family tag on a constructed case supplies context only. Real COF data in this suite cover cell geometry. No claim about COF adsorption prediction follows.
- Development and test splits are by question, with shared structures and templates. Public sources may occur in model pretraining. Test labels are open for audit. This suite cannot establish blind generalization, autonomous simulation ability, or scientific validity of a force field. No private transfer-learning data were used.

See [license and attribution](LICENSE.md) and [citation metadata](CITATION.cff).

## Open questions

In a separate exploratory run, DeepSeek Flash passed 10/14 self-contained questions both without tools and with access to eight read-only operations. On two questions requiring local files the scores were 0/2 and 1/2. There was one attempt per condition. Preliminary grading checked the result, judgment and consistency. Only aggregate scores are available.

## File guide

### Datasets and results

| File or directory | Purpose |
| --- | --- |
| [`data/`](data/README.md) | Find the main prompts, answer keys, source cells and original tool definitions. |
| [`results/`](results/README.md) | Inspect the original paired predictions, aggregate scores and checksums. |
| [`followup/`](followup/README.md) | Diagnose selectivity direction and heat signs on 12 separate questions. |
| [`grounded/`](grounded/README.md) | Compare the routing pilot with direct delivery of verified MCP fields. |
| [`engineering/`](engineering/README.md) | Inspect the separate comparison of engine runs and direct recalculations. |
| [`RESULTS.md`](RESULTS.md) | Review the original paired results, regressions, statistical conditions and costs. |

### Evaluation and replay

| File or directory | Purpose |
| --- | --- |
| [`run.py`](run.py) | Run the baseline and tool-assisted arms in a fixed order over local stdio. |
| [`ground.py`](ground.py) | Bind labelled inputs, ask DeepSeek to choose an operation and return its MCP field for one question or a full suite. |
| [`provider.py`](provider.py) | Filter outgoing requests, reserve the estimated API cost and record token usage. |
| [`reference.py`](reference.py) | Calculate independent reference values and assign method labels using the standard library. |
| [`score.py`](score.py) | Validate answer types and IDs, then compute paired scores by split and task. |
| [`compare.py`](compare.py) | Compare accuracy and cost across two complete paired runs of the same model. |
| [`audit.py`](audit.py) | Replay tool calls offline and check arguments, responses and final answers. |
| [`verify_ground.py`](verify_ground.py) | Reconstruct routing choices and check input bindings, baseline hashes and delivered fields. |
| [`submission.py`](submission.py) | Export prompts for a split or score a set of predictions from another model. |
| [`__init__.py`](__init__.py) | Expose the benchmark commands through `python -m benchmark.<module>`. |
| [`CITATION.cff`](CITATION.cff) | Provide the benchmark version and authorship for citation. |
| [`LICENSE.md`](LICENSE.md) | Define the attribution and reuse terms for original tasks, labels and records. |

### Multi-engine extension

| File | Purpose |
| --- | --- |
| [`multiengine.jsonl`](multiengine.jsonl) | Define twelve independent MOF and COF tasks with structured six-axis targets. |
| [`multiengine.py`](multiengine.py) | Export prompts or score structured predictions without a provider. |
