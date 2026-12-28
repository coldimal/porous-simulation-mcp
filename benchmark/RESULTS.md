# DeepSeek Flash with and without MCP

**On 32 test items, the original read-only MCP interface increased correct answers from 15 to 28.** The largest differences were in Bragg angles and diffusion fitting. In the same run, selectivity got worse. The revised interface was evaluated on a separate diagnostic suite.

| Main test, one paired attempt per question | No tools | MCP available | Net correct |
| --- | ---: | ---: | ---: |
| Cell volume | 2/2 | 2/2 | 0 |
| Bragg angle | 0/5 | 5/5 | +5 |
| Minimum repeats | 1/4 | 4/4 | +3 |
| Equilibrium selectivity | 4/5 | 2/5 | −2 |
| Zero-coverage heat | 1/5 | 4/5 | +3 |
| Self-diffusion | 1/5 | 5/5 | +4 |
| Method selection | 6/6 | 6/6 | 0 |
| **Test** | **15/32 (46.875%)** | **28/32 (87.5%)** | **+13 (+40.625 pp)** |

By family, MOF went from 6/13 to 11/13 and COF from 9/19 to 17/19. Of the 32 pairs, 12 were correct in both arms, 16 only with tools, 3 only without tools and 1 in neither. The unadjusted two-sided exact McNemar p-value is 0.00443. Shared cells, templates and related simulations reduce independence, so this is descriptive. Development items scored 4/8 and 8/8. Across all 40 main pairs the counts were 19 and 36.

## Failure analysis and follow-up

The model supplied correct input arrays to the original calculator on P15, P17 and P19, then reported the first-over-second result for a second-over-first question. On P19 the requested denominator was unresolved, so a numeric result was inappropriate. On P26 the tool returned −7.20793 kJ/mol and the model dropped the sign. None of the four failures was a transport error.

The revised tool requires two distinct species names and an explicit numerator/denominator pair. The heat result now includes a sign reminder. Twelve **new synthetic** items target these issues.

| Diagnostic set | No tools | Revised MCP |
| --- | ---: | ---: |
| Selectivity | 4/6 | 6/6 |
| Signed heat | 0/6 | 6/6 |
| **Total** | **4/12** | **12/12** |

The follow-up was designed after error analysis. It cannot isolate the effect of the interface change because the questions also changed. The main score retains all original errors. A new full main run on the revised interface is not reported.

## Experimental and statistical conditions

- 2026-12-27 UTC, local Ubuntu WSL host, Python 3.12, DeepSeek chat completions, provider-reported model `deepseek-flash`. Same system instruction, user text, temperature 0, thinking disabled, non-streaming, up to 1,800 output tokens per request. No training or manual repairs. Seed 127 shuffles items, with alternating arm order. Fresh messages per item and arm.
- Baseline receives no tools. MCP can call `cell_metrics`, `binary_selectivity`, `heat_from_henry`, `msd_fit` or the goal-only `recommend_workflow` through local stdio. Up to two tool rounds and a final answer. A tool call adds context and a model request. These arms have different compute costs. No full RASPA jobs or private CIFs are sent to the model.
- One paired trial per item. The scripted client evaluates final answers in the unit requested. Prompt, schema hashes, token counts, elapsed times, final text and tool arguments/results are included. The records omit credentials, provider request identifiers and internal reasoning. Vendor aliases can change.
- The numerical tools and questions were designed within this project. The comparison tests use of those tools on aligned tasks. It cannot attribute gains to the MCP transport alone, compare against a generic calculator, or establish end-to-end physical accuracy. Seven of eight main method questions were answered without calling the recommendation tool in the assisted arm.

| Suite and arm | Questions | API requests | Tool calls | Input / output tokens | Sum of item times | Estimated CNY |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Main plain | 40 | 40 | 0 | 7,329 / 347 | 26.50 s | 0.017434 |
| Main MCP | 40 | 73 | 33 | 134,255 / 4,292 | 68.35 s | 0.302846 |
| Follow-up plain | 12 | 12 | 0 | 2,116 / 102 | 9.78 s | 0.005048 |
| Follow-up MCP | 12 | 24 | 12 | 48,618 / 1,657 | 23.87 s | 0.110492 |

All 45 tool calls returned without protocol errors. All 149 API requests were reconciled against local usage logs. Total estimated cost is 0.435820 CNY at the [documented accounting assumptions](README.md#optional-live-paired-run), before cache discounts. Timings include model requests, tool execution and local logging within each item. They exclude server startup and earlier simulation costs.

[Main predictions](results/predictions.jsonl) · [Main scores](results/summary.json) · [Diagnostic predictions](followup/predictions.jsonl) · [Diagnostic scores](followup/summary.json) · [Reproduction](README.md)
