# 快速启动

在项目根目录的 PowerShell 执行下面一行。

```powershell
wsl.exe -d Ubuntu -- bash quick_start/quick_start.sh
```

脚本使用本机已有的 WSL 环境，创建临时工作区，通过 Google ADK 列出 10 个工具并调用健康检查，随后关闭服务。无需填写模型密钥。需要持续连接时按[主说明](../README.md)配置 stdio 客户端。

[agent.py](agent.py) 提供可复用的 `toolset(workspace)`。传入已存在的数据目录，使用结束后调用 `await client.close()`。尚未绑定聊天模型或自动准备所有外部引擎，环境步骤见主说明。
