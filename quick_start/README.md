# Quick start · 快速启动

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Install the `verify` extra in Ubuntu WSL, then run this from the repository root in PowerShell.

```powershell
wsl.exe -d Ubuntu -- bash quick_start/quick_start.sh
```

ADK starts a temporary service, lists ten tools, checks health and disconnects without a model key. For persistent connections see the [main guide](../README.md).

Pass an existing directory to `toolset(workspace)` and call `await client.close()` when finished. Configure models and install external engines separately.

## 中文

在 Ubuntu WSL 中安装 `verify` 依赖后，在仓库根目录的 PowerShell 中检查工具列表和服务状态。

```powershell
wsl.exe -d Ubuntu -- bash quick_start/quick_start.sh
```

脚本使用本机已有的 WSL 环境，创建临时工作区，通过 Google ADK 列出 10 个工具并调用健康检查，随后关闭服务。无需填写模型密钥。需要持续连接时按[主说明](../README.md)配置 stdio 客户端。

[agent.py](agent.py) 提供可复用的 `toolset(workspace)`。传入已存在的数据目录，使用结束后调用 `await client.close()`。尚未绑定聊天模型或自动准备所有外部引擎，环境步骤见主说明。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`quick_start.sh`](quick_start.sh) | Select a Python environment and run the ADK connection check. |
| [`agent.py`](agent.py) | Create a temporary workspace and an MCP toolset, list core tools and call `health_check`. |
