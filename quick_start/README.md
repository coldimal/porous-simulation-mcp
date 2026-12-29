# Quick start · 快速启动

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

The 41 original rows and ADK demo use `--compat legacy`. The 19 rows marked `profile=modern` use the corresponding software switches. They are schema examples. Replace example parameters with reviewed values before any run.

Install the `verify` extra in Ubuntu WSL, then run this from the repository root in PowerShell.

```powershell
wsl.exe -d Ubuntu -- bash quick_start/quick_start.sh
```

ADK starts a temporary service, lists ten tools, checks health and disconnects without a model key. For persistent connections see the [main guide](../README.md).

Pass an existing directory to `toolset(workspace)` and call `await client.close()` when finished. Configure models and install external engines separately.

Run `python -m pytest -q tests/test_research.py` with pytest installed. This checks every [example](cases.jsonl), prepares plans for two MOFs and round-trips COF-5 without submitting simulations. Each line maps a request to an input and an expected response key. Apply `invalid` as a shallow override to reproduce `INVALID_ARGUMENT`. Workflow rows also list the expected tools after inspection and site checks.

The examples are independent. Replace sample IDs, files and confirmation tokens with local results. For a safe first task, call `binary_selectivity` with its example input under `--analysis`. Expect N₂/H₂ = 2 and no numerical uncertainty. Never replay submission or cancellation examples without authorization.

## 中文

原有 41 行和 ADK 演示使用 `--compat legacy`。带 `profile=modern` 的 19 行按工具前缀启用相应软件。示例用于验证接口，计算前须换成经过核实的模型和参数。

在 Ubuntu WSL 中安装 `verify` 依赖后，在仓库根目录的 PowerShell 中检查工具列表和服务状态。

```powershell
wsl.exe -d Ubuntu -- bash quick_start/quick_start.sh
```

脚本使用本机已有的 WSL 环境，创建临时工作区，通过 Google ADK 列出 10 个工具并调用健康检查，随后关闭服务。无需填写模型密钥。需要持续连接时按[主说明](../README.md)配置 stdio 客户端。

[agent.py](agent.py) 提供可复用的 `toolset(workspace)`。传入已存在的数据目录，使用结束后调用 `await client.close()`。尚未绑定聊天模型或自动准备所有外部引擎，环境步骤见主说明。

安装 pytest 后运行 `python -m pytest -q tests/test_research.py`。测试覆盖[教学数据](cases.jsonl)全部输入契约、两种 MOF 的计划准备及 COF-5 格式往返，不提交模拟。每行将需求映射到标准输入和预期返回字段。用 `invalid` 覆盖输入的同名顶层字段应得到 `INVALID_ARGUMENT`。工作流另列出结构及位点检查之后的目标步骤。

各行独立使用，需把示例 ID、文件和确认令牌替换为本地结果。入门时启用 `--analysis`，将 `binary_selectivity` 行的 `input` 传给同名工具，预期 N₂/H₂ 为 2，无数值误差估计。未经授权不得执行提交和取消操作。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`quick_start.sh`](quick_start.sh) | Select a Python environment and run the ADK connection check. |
| [`cases.jsonl`](cases.jsonl) | Map research requests to MCP arguments, expected response fields, workflow steps and invalid overrides. |
| [`agent.py`](agent.py) | Create a temporary workspace and an MCP toolset, list core tools and call `health_check`. |
