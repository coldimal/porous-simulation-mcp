# Service and verification scripts · 启动、验证与发布脚本

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Run commands from the repository root. Start a service with `bash scripts/serve.sh`. Check recorded results with [offline scoring](../benchmark/README.md) without running a simulation.

## 中文

在仓库根目录运行。接入客户端时选 `serve.sh`。只想核对模型成绩时，参见 [PorousBench 离线评分](../benchmark/README.md)，无需启动模拟。

## File guide

### Setup

| File or directory | Purpose |
| --- | --- |
| [`serve.sh`](serve.sh) | Select Python and the workspace, forward profile flags and start the stdio server. |
| [`build_mofid.sh`](build_mofid.sh) | Download and build MOFid and its dependencies with a local compiler. |

### Service verification

| File or directory | Purpose |
| --- | --- |
| [`verify.sh`](verify.sh) | Run the isolated service, reference structures, ADK checks and pytest in a fresh evidence directory. |
| [`guards.py`](guards.py) | Exercise confirmation, duplicate submission, expiration and reconnection on the isolated service. |
| [`reference_run.py`](reference_run.py) | Copy reference CIFs to a test workspace and record real stdio responses and timings. |
| [`adk_check.py`](adk_check.py) | Forward the original verification command to the Google ADK example. |
| [`index_run.py`](index_run.py) | Index an existing run, including its environment, results, inputs and hashes. |

### Simulation and release

| File or directory | Purpose |
| --- | --- |
| [`verify_simulations.py`](verify_simulations.py) | Run real CPU simulations, including adsorption and MD, after explicit confirmation. |
| [`check_simulations.py`](check_simulations.py) | Check raw engine output and MSD tables without launching the engine again. |
| [`export_release.py`](export_release.py) | Export reviewed project and benchmark archives with secret checks and SHA-256 manifests. |
| [`file_guide.py`](file_guide.py) | Generate the file index from README tables and detect missing, duplicate or broken entries. |
