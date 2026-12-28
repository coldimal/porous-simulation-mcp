# 源码入口

从 [porous 包](porous/README.md) 进入服务实现。排查工具调用时，先看 [请求分派](porous/init_mcp.py)，再看 [服务路由](porous/service.py) 和 [对应的科学模块](porous/modules/README.md)。

| 常见问题 | 追踪路径 |
| --- | --- |
| 客户端看不到工具 | [启动开关](porous/main.py) → [服务组装](porous/service.py) → [吸附工具表](porous/modules/registry.py) |
| 输入参数被拒绝 | [核心契约](porous/contracts.py) → [领域对象](porous/schemas/README.md) → [模块校验](porous/modules/README.md) |
| 需要确认或恢复作业 | [确认与状态](porous/modules/util/comm.py) → [执行进程](porous/modules/util/worker.py) → [资源存储](porous/modules/util/store.py) |
| 数值与回答不一致 | [单位和参数绑定](porous/grounding.py) → [计算](porous/modules/analysis.py) → [结果核对](../benchmark/verify_ground.py) |

| 目录 | 用途 |
| --- | --- |
| [`porous/`](porous/README.md) | 服务启动、请求处理、科学模块和数据定义的逐文件导览。 |
