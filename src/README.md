# Source tree · 源码入口

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

The [planning scorers](../benchmark/v2/README.md) run outside the server. Keep answer keys out of tool responses.

Start with the [package overview](porous/README.md). Follow a call through [dispatch](porous/init_mcp.py), [routing](porous/service.py) and [scientific tools](porous/modules/README.md).

| Symptom | Trace |
| --- | --- |
| Missing tool | [Flags](porous/main.py) → [service](porous/service.py) → [registry](porous/modules/registry.py) |
| Rejected arguments | [Contracts](porous/contracts.py) → [schemas](porous/schemas/README.md) → [checks](porous/modules/README.md) |
| Approval or recovery | [State](porous/modules/util/comm.py) → [execution](porous/modules/util/worker.py) → [storage](porous/modules/util/store.py) |
| Incorrect answer | [Bindings](porous/grounding.py) → [analysis](porous/modules/analysis.py) → [verification](../benchmark/verify_ground.py) |

## 中文

[规划评分器](../benchmark/v2/README.md#中文) 独立于服务运行。工具返回中不包含参考答案。

从 [porous 包](porous/README.md) 进入服务实现。排查工具调用时，先看 [请求分派](porous/init_mcp.py)，再看 [服务路由](porous/service.py) 和 [对应的科学模块](porous/modules/README.md)。

| 常见问题 | 追踪路径 |
| --- | --- |
| 客户端看不到工具 | [启动开关](porous/main.py) → [服务组装](porous/service.py) → [吸附工具表](porous/modules/registry.py) |
| 输入参数被拒绝 | [核心契约](porous/contracts.py) → [领域对象](porous/schemas/README.md) → [模块校验](porous/modules/README.md) |
| 需要确认或恢复作业 | [确认与状态](porous/modules/util/comm.py) → [执行进程](porous/modules/util/worker.py) → [资源存储](porous/modules/util/store.py) |
| 数值与回答不一致 | [单位和参数绑定](porous/grounding.py) → [计算](porous/modules/analysis.py) → [结果核对](../benchmark/verify_ground.py) |

## File guide

| File or directory | Purpose |
| --- | --- |
| [`porous/`](porous/README.md) | Trace server startup, request handling, scientific modules and domain schemas. |
