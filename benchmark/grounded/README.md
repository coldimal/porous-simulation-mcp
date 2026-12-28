# DeepSeek Flash · Paired results

## 文件说明

`pilot` 是保留了失败尝试的初试。`deepseek` 使用修订后的选择指令，复用同一批无工具回答。`main` 为主集，`followup` 为独立诊断题。

| 文件或目录 | 用途 |
| --- | --- |
| [`deepseek-main.jsonl`](deepseek-main.jsonl) | 主集修订后的逐题操作、MCP 返回字段与基线来源。 |
| [`deepseek-main.json`](deepseek-main.json) | 主集交付成绩、参数核对和重放次数汇总。 |
| [`deepseek-followup.jsonl`](deepseek-followup.jsonl) | 专项题修订后的逐题调用与交付结果。 |
| [`deepseek-followup.json`](deepseek-followup.json) | 专项题的已核对参数与按题型得分。 |
| [`pilot-main.jsonl`](pilot-main.jsonl) | 主集初试和无工具基线，重放主集时作为 `--baseline-source`。 |
| [`pilot-main.json`](pilot-main.json) | 主集初试的未选择操作次数、交付分数与转述检查结果。 |
| [`pilot-followup.jsonl`](pilot-followup.jsonl) | 专项初试与基线，重放专项题时核对其来源。 |
| [`pilot-followup.json`](pilot-followup.json) | 专项初试的未选择操作次数与分组成绩。 |

| Split | No tools | Direct MCP field |
| --- | ---: | ---: |
| Main test | 15/32 | 32/32 |
| Development | 3/8 | 8/8 |
| Follow-up | 3/12 | 12/12 |

The initial pilot used conflicting routing and answer instructions. Only 3 of 52 assisted attempts selected an operation. The pilot records include these failures and the 52 fresh baseline answers. The revised run repeated the assisted arm on all 52 prompts, with a separate selection instruction and no model transcription. The verifier checks the reused baseline by hash. Temperature was zero, thinking disabled, 1,800 output tokens maximum. Each numerical prompt has one compatible operation plus clarification. Scores measure constrained postprocessing on known examples.

## Offline verification

Start from the repository or standalone archive root, using Python 3.12 on Linux or WSL. Scoring reads only the distributed records and uses the standard library. The stricter replay also starts the local stdio server and requires the installed project. No API calls or simulation engines are used during replay.

```bash
python -m pip install .
for suite in main followup; do
  python -m benchmark.score benchmark/grounded/deepseek-$suite.jsonl
  python -m benchmark.verify_ground benchmark/grounded/deepseek-$suite.jsonl --baseline-source benchmark/grounded/pilot-$suite.jsonl
done
```


## Interactive use

Install `python -m pip install '.[benchmark]'` and configure `DEEPSEEK_API_KEY` outside the repository. A live call sends the prompt and operation menu to the provider and may incur charges. Check the current tariff before setting an estimated cumulative cap. The example should return 729 Å³.

```bash
python -m benchmark.ground --ask 'Cubic cell edge 9 Å. Compute cell volume.' --cny 1
```

This interface accepts labelled measurements with explicit units. It does not read arbitrary CIFs or run adsorption jobs. Give one target per question. Examples of supported input shapes follow.

| Target | Required measurements |
| --- | --- |
| Volume, plane spacing, first-order Bragg position, axis repeats | Cubic edge in Å or `cell lengths (Å) [a,b,c] angles (degrees) [alpha,beta,gamma]`. Supply `hkl` and wavelength in Å for 2θ or a cutoff in Å for repeats. |
| Binary selectivity | Input species order, gas mole fractions, absolute loading and interval half widths in mmol/g, explicit numerator/denominator |
| Zero-coverage heat | Temperatures in K, pressure-based Henry coefficients and equal-unit half widths. The supplied values are reordered together by temperature. |
| Diffusion | Total MSD in Å², corresponding lags in ps and time-origin counts, already restricted to the intended fit window |
| Workflow | Ask to choose or recommend a calculation method. Inspect the suggested steps before accepting the scientific recommendation. |

The parser covers a limited set of English and Chinese labels. Unknown units, mixed targets or missing inputs can require review. The grammar cannot determine whether the data belong to the right material, whether the physics is suitable, or whether every natural-language qualifier was captured. Verify the echoed inputs. The benchmark reports numeric postprocessing and method choices only.

## Repeat live trials

The separate DeepSeek option requires `python -m pip install '.[benchmark]'`, an environment variable `DEEPSEEK_API_KEY` and a new spending allowance. It makes paid requests. An example for a new independent run is `python -m benchmark.ground --provider deepseek --suite main --output local-results/deepseek-main.jsonl --cny 1`. The cap is per output and estimates cost at the configured uncached rates. Keep the ledger for resumption. No live model inference runs in CI.

### Validation boundary

The input adapter in `src/porous/grounding.py` has no task IDs, lookups or reference answers. It reads the public prompt, detects explicitly labelled arrays, units and the requested quantity, and constructs read-only candidates. On **all 44 numerical prompts**, the grammar narrows selection to **one compatible operation plus clarification**. The agent therefore has a much easier routing task than in the original five-tool experiment. On the eight method prompts, it selects among ten research goals or asks for clarification. The host reads the final step of `recommend_workflow`. A wrong goal can still lead to a perfectly copied, incorrect method.

The client sends only the chosen operation's local arguments to MCP. A missing observation is never replaced by a prediction. A valid `unavailable` decision remains distinct from an invalid input or an abstention. DeepSeek's direct profile omits this transcription request entirely. The standard `answer_text` is therefore null for those assisted records. `delivered_text` contains the structured result. Draft scores are unavailable in direct mode.

The offline verifier reconstructs the offered menu and request hashes, compares each numerical argument against the structured inputs held out from the agent, replays each MCP call and checks the delivered value, unit and field. Only then are outcomes compared against independent keys. Review the raw files for abstentions, incorrect method selection and corrections. These are regression measurements after inspecting earlier failures on the same public questions. They do not estimate performance on unseen free-form scientific problems.
