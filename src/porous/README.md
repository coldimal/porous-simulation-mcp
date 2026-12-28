# porous 服务包

## 服务如何响应请求

[启动](main.py) → [接收 JSON-RPC](init_mcp.py) → [选择实现](service.py) → [计算](modules/README.md) → [生成结果摘要](modules/util/summary.py)。

| 文件或目录 | 用途 |
| --- | --- |
| [`main.py`](main.py) | 解析工作区与功能开关，启动逐行读取请求的 stdio 循环。 |
| [`init_mcp.py`](init_mcp.py) | 处理协议初始化、工具发现与调用、资源读取和提示词请求。 |
| [`service.py`](service.py) | 组装 `App`，按启动配置注册工具，校验请求并返回结构化结果或错误。 |
| [`server.py`](server.py) | 兼容 `python -m porous.server` 以及旧版 Python 导入路径。 |
| [`contracts.py`](contracts.py) | 定义核心工具与隔离验证工具的输入、输出及公用字段。 |
| [`env.py`](env.py) | 从环境变量和已安装程序定位 Zeo++、MOFid 与结构处理器。 |
| [`__init__.py`](__init__.py) | 提供服务版本号，供初始化和结果溯源使用。 |


## 模型与科学工具

| 文件或目录 | 用途 |
| --- | --- |
| [`modules/`](modules/README.md) | 逐项查找结构、孔性质、吸附和扩散算法，以及任务执行组件。 |
| [`workflows/`](workflows/README.md) | 组合科研步骤，审查参数风险，汇总等温线与工作容量。 |
| [`schemas/`](schemas/README.md) | 查阅材料、计算、作业和结果等 JSON 对象的字段及约束。 |
| [`data/`](data/README.md) | 查阅随包模型、分子定义、哈希和推荐依据。 |
| [`prompt.py`](prompt.py) | 维护中英文 Agent 指令和 MCP 可发现的提示词。 |
| [`adk_guard.py`](adk_guard.py) | 检查 ADK 当前轮次是否擅自改变用户指定的孔径分布分辨率。 |
| [`grounding.py`](grounding.py) | 将带标签的测量值绑定到只读操作，挑选返回字段并保留单位。 |
| [`manuals.json`](manuals.json) | 记录外部程序的文档来源、版本和授权线索。当前安装版本由健康检查读取。 |

运行已安装的 `porous-mcp` 或仓库根目录的 `python server.py`。二者使用同一个命令行入口。
