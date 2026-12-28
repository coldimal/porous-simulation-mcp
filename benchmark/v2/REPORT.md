# Planning evaluation · P0–P2

**Development checks only.** The new records test planning and diagnostics. No new model responses, engine jobs, training or independent property measurements were collected.

## P0 · Baseline

The [snapshot](legacy.sha256) records 80 files from commit `722f1f3`. Verify it against that revision. The former two-file inventory in `datasets/dataset.json` has since been replaced by simulation examples. The original structures and hashes remain in [references](../../references/README.md).

| Evidence | Verified scope | Limitation |
| --- | --- | --- |
| Structure inventory | Two reference CIFs and checksums | No measured uptake labels |
| PorousBench | 8 development and 32 test questions, including 6 test method questions | No autonomous workflow graph |
| DeepSeek Flash, original | Plain 15/32, tool access 28/32. Follow-up 4/12 and 12/12 | Historical paired answers |
| DeepSeek Flash, field delivery | Plain 15/32, field 32/32. Follow-up 3/12 and 12/12 | Constrained extraction. Both verification reports reproduced byte for byte |
| L3 engineering | 28/32 complete comparisons, 25/28 in agreement. One partial and three unstarted | Agreement between runs cannot establish experimental accuracy |
| MCP | Core contracts, calculation registry and domain schemas reviewed | Planning annotations stay outside the server |

The local blind audit joined 64/64 responses to 16 prompts, the original masked grades and 43/43 recorded attempts across both models. It found 12 successful calls, 26 invalid arguments, 3 invalid tool or file references and 2 justified refusals when a Henry interval included zero. The 17 repeated errors are a subset of the 29 invalid calls. A successful tool response does not settle the answer grade. DeepSeek passed 10/16 without tools and 11/16 with tools, including 10/14 in both arms on self-contained prompts. The raw blind logs and cross-model audit stay outside this distribution. This was a record reconciliation with the original rubric. Independent expert review remains open.

## P1 · Task dataset

Four Draft 2020-12 schemas cover scenario provenance, tasks, workflows and parameters. The [data dictionary](data/README.md) describes all fields. There are 24 distinct development requests in six template groups. Each group includes MOF and COF contexts. Neither the 24 requests nor their template variants constitute independent confirmation data. All structure identifiers refer to hypothetical cases. All scientific result references are null.

## P2 · Acceptance

Run `python -m benchmark.v2 --check` and `python -m pytest -q tests/test_planning.py`. The checks run offline on Python 3.12. Generated examples probe rule consistency. The tests also use separately written plans and corrupt inputs.

| Contract probe | Expected behavior verified |
| --- | --- |
| Canonical and alternate routes | 24/24 and 12/12 accepted |
| Wrong method and reversed dependencies | 24/24 and 24/24 rejected |
| Missing fixed values and missed questions | 71/71 and 6/6 rejected |
| Temperature, pressure and length conversion | 3/3 accepted |
| Additional tests | 20/20 passed, including basis errors, swapped fractions, invalid bounds, unsupported reasoning and split leakage |
| Portable repository suite | 111 passed including the 20 above, 1 live integration check skipped. Science integration file excluded as in CI |

A pass means the submitted fields meet the requested planning contracts. The scorer uses a finite vocabulary of choices and reasons. It cannot evaluate free-form scientific explanations, validate a particular force field for a real structure, or certify convergence. Only the planned dimensions are scored. No six-dimensional or model accuracy score is available.

## Next decisions

1. Review allowed alternatives and reason codes with domain experts. Add independently sourced structures, near-duplicate grouping and a frozen confirmation set before generalization tests.
2. For P3, capture raw tool requests and responses, distinguish replay from live execution and compare matched control arms. Test fixed-condition locks, repeat suppression, status checks and evidence-based success claims. Add tool use, analysis and recovery denominators.
3. Require separate authorization for inference and simulations. Consider training only after replicated errors remain with correct evidence.

## 中文摘要

旧数据已按清单核验，原 8/32 题、开放 16 题及其评分均保留。开放盲测共核对 64 份原答与 43 次尝试，其中 12 次调用成功、29 次参数或文件错误、2 次科学条件不足而合理拒绝。17 次重复错误已计入 29 次。核对范围为记录与原评分的一致性，独立专家复审仍待完成。

新增 24 道开发题，六个任务族各四题。任务理解、工作流、参数可分开评分。24 条标准路线和 12 条替代路线均通过合成检查。错误方法、颠倒依赖、遗漏工况和遗漏追问均被拒绝。开发自检不能据此推断模型提升、未见结构泛化或实际力场精度。

下一阶段先复核规则与独立确认集，再接入工具执行、科学分析和错误恢复。模型调用、真实计算与训练另行决策。
