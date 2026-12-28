# 源码导航

根入口 `server.py` → [stdio](main.py) → [JSON-RPC](init_mcp.py) → [服务组装](service.py)。默认核心接口与验证服务使用 [contracts.py](contracts.py)，吸附接口单独加载，避免占用默认工具列表。项目协议 v0.3 的领域 Schema 位于 [schemas](schemas)。

| 模块 | 主要职责与入口 |
| --- | --- |
| 决策与知识 | [引擎与模型发现](modules/catalog.py)、[健康检查](modules/health.py) |
| 工作流推荐 | [只读入口](modules/recommend_workflow.py)、[目标与分支](workflows/recommendation.py)、[证据索引](data/recommendations.json)、[准备与提交复核](workflows/scientific_review.py) |
| 结构准备 | [注册、核查与身份](modules/structure_check.py)、[PXRD](modules/pxrd.py)、[电荷与超胞](modules/charges.py)、[独立结构进程](modules/structure_worker.py) |
| 孔几何 | [三项孔分析](modules/pore_geometry.py)，复用 [外部程序适配器](modules/engines.py) |
| 力场与分子 | [刚性分子、LJ 模型及氦探针](modules/forcefield.py) |
| 输入生成与校验 | [吸附工具契约](modules/registry.py)、[模板展开与输入快照](modules/gcmc.py) |
| 执行 | [准备、确认和取消](modules/util/comm.py)、[独立进程](modules/util/worker.py)、[隔离计数器](modules/util/validation.py) |
| 数值后处理 | [四项只读计算](modules/analysis.py)，由 --analysis 开启，无需第三方引擎 |
| 结果分析 | [文本解析和交叉核对](modules/import_raspa3_output.py)、[等温线与工作容量](workflows/isotherm.py)、[文本摘要](modules/util/summary.py) |
| 服务与对象 | [SQLite 和资源](modules/util/store.py)、[公共校验与序列化](modules/util/common.py)、[环境探测](env.py) |

运行 `python -m porous.server` 时在项目根设置 `PYTHONPATH=src`。直接运行根入口无需此步骤。

[工具注册表](modules/registry.py) 组装独立任务。[混合气](modules/mixture.py)、[Henry](modules/henry.py)、[自扩散](modules/diffusion.py) 各自提供参数、校验、输入生成和解析。单点 [GCMC](modules/gcmc.py) 与 [He 空隙率](modules/void_fraction.py) 支持[等温线](workflows/isotherm.py)。[绘图](modules/visualize.py) 只读已存数据。中英文提示由 [prompt.py](prompt.py) 集中维护。
