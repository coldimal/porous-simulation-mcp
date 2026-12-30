# Choosing tests · 如何选择测试

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Run `python -m pytest -q tests/test_analysis.py` from the repository root for numerical tools or `python -m pytest -q` for the local suite. Some integration tests require fresh run records.

## 中文

在仓库根目录运行 `python -m pytest -q tests/test_analysis.py` 即可单独验证数值工具。要检查全部本地用例，运行 `python -m pytest -q`。部分集成用例需要先生成本机记录。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`test_contract.py`](test_contract.py) | Check MCP negotiation, tool contracts, payload limits and validation-only jobs. |
| [`test_science.py`](test_science.py) | Test structure formats, occupancies, guests, stacking and reference structures. |
| [`test_adsorption.py`](test_adsorption.py) | Test plans, confirmation, concurrency, failures and parsing with controlled inputs. |
| [`test_tasks.py`](test_tasks.py) | Check model data, selectivity direction, heat signs, MSD fits and unresolved results. |
| [`test_planning.py`](test_planning.py) | Exercise offline scoring, alternative workflows and invalid scientific inputs. |
| [`test_dataset.py`](test_dataset.py) | Round-trip simulation inputs, descriptions and CIF records. |
| [`test_recommendations.py`](test_recommendations.py) | Verify that recommendations are read-only and flag conflicting evidence or cutoffs. |
| [`test_research.py`](test_research.py) | Check tutorial inputs, model preparation, state dependencies, postprocessing and conversion fidelity. |
| [`test_analysis.py`](test_analysis.py) | Test numerical tools, paired scoring and real stdio replay. |
| [`test_grounding.py`](test_grounding.py) | Check input binding, field extraction, transcription errors and single-request routing. |
| [`budget.json`](budget.json) | Set tool-list byte and ADK token thresholds independently of API spending. |
| [`fixtures/`](fixtures/README.md) | Browse protocol examples, invalid inputs and the upstream schema. |
| [`integrate_test/`](integrate_test/README.md) | Check prerequisites and commands for integration tests and opt-in engine runs. |

### Software integration

| File | Purpose |
| --- | --- |
| [`test_multiengine.py`](test_multiengine.py) | Check profile isolation, dual-material inputs, synthetic observables and recovery. |
| [`test_design.py`](test_design.py) | Check design profiles, edit guards, model job controls and optional assembly round trips. |
