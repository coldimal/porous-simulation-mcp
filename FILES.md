# 文件用途索引

共 173 个文件。使用 Ctrl+F 或 ⌘F 搜索文件名、工具或物理量。点击文件名查看内容。

维护时先更新对应目录 README 的用途表，再暂存新增文件并在仓库根运行 `python scripts/file_guide.py`。

## 根目录

| 文件 | 用途 |
| --- | --- |
| [`.gitattributes`](.gitattributes) | 固定文本换行，保留 CIF、JSON、JSONL 和 CSV 数据的原始字节。 |
| [`.gitignore`](.gitignore) | 排除密钥、计算工作区、账本、测试记录和本地构建产物。 |
| [`CITATION.cff`](CITATION.cff) | 为 GitHub 的引用功能提供软件名称、版本和署名。 |
| [`FILES.md`](FILES.md) | 全仓文件索引，可在 GitHub 页内搜索文件名和科学术语。 |
| [`LICENSE`](LICENSE) | 原创软件的 MIT 许可。 |
| [`README.md`](README.md) | 服务安装、客户端配置、DeepSeek 示例、评测范围与项目授权。 |
| [`THIRD_PARTY.md`](THIRD_PARTY.md) | 区分原创代码、基准数据、结构、力场与协议样本的授权。 |
| [`pyproject.toml`](pyproject.toml) | 声明 Python 版本、可选依赖、包数据和 `porous-mcp` 命令。 |
| [`requirements.lock`](requirements.lock) | 记录验证环境的 Python 依赖版本，外部模拟程序需单独安装。 |
| [`server.py`](server.py) | 从源码启动 stdio 服务，转交给 Python 主入口。 |
| [`start.ps1`](start.ps1) | 在 Windows 通过 Ubuntu WSL 启动服务，转发标准输入和可选开关。 |

## .github/workflows

| 文件 | 用途 |
| --- | --- |
| [`ci.yml`](.github/workflows/ci.yml) | 推送和提交 PR 后构建安装包、重放离线成绩、运行测试并检查导出。 |

## benchmark

| 文件 | 用途 |
| --- | --- |
| [`CITATION.cff`](benchmark/CITATION.cff) | 描述 PorousBench 的名称、版本和署名，供引用基准时使用。 |
| [`LICENSE.md`](benchmark/LICENSE.md) | 说明原创题目、标注和示例记录的授权边界。 |
| [`README.md`](benchmark/README.md) | 复算 DeepSeek 成绩，按题查看工具请求、结果与失败。 |
| [`RESULTS.md`](benchmark/RESULTS.md) | 解释原版 DeepSeek 对照、回退题目、统计条件和费用。 |
| [`__init__.py`](benchmark/__init__.py) | 使评测程序可以通过 `python -m benchmark.<模块名>` 运行。 |
| [`audit.py`](benchmark/audit.py) | 重放原始工具调用，核对参数、返回值和最终回答。 |
| [`compare.py`](benchmark/compare.py) | 比较同一模型两次完整配对运行的正确性与开销。 |
| [`ground.py`](benchmark/ground.py) | 从有标签的数据绑定参数，由 DeepSeek 选择操作，直接提取结果。支持单题与成套评测。 |
| [`provider.py`](benchmark/provider.py) | 向 DeepSeek 发送请求，过滤敏感内容，预留预算并记录用量。 |
| [`reference.py`](benchmark/reference.py) | 使用标准库直接计算参考值，并给出方法题的参考标签。 |
| [`run.py`](benchmark/run.py) | 启动只读 MCP 客户端，按固定顺序比较无工具与允许模型选工具的回答。 |
| [`score.py`](benchmark/score.py) | 离线校验题号和答案类型，按划分与题型计算配对成绩。 |
| [`submission.py`](benchmark/submission.py) | 导出指定划分的题面，或给外部模型提交的单组答案评分。 |
| [`verify_ground.py`](benchmark/verify_ground.py) | 重建操作选项，复核参数绑定、基线来源、工具结果及交付字段。 |

## benchmark/data

| 文件 | 用途 |
| --- | --- |
| [`README.md`](benchmark/data/README.md) | 主评测的输入、参考答案、晶胞来源与工具定义。 |
| [`answers.jsonl`](benchmark/data/answers.jsonl) | 记录参考答案、单位和误差容限，只供评分使用。 |
| [`cells.json`](benchmark/data/cells.json) | 给出晶胞数据来源和文件摘要，用于追溯结构版本。 |
| [`questions.jsonl`](benchmark/data/questions.jsonl) | 逐题保存题号、划分、研究任务、已知条件和自然语言问题。 |
| [`tools.json`](benchmark/data/tools.json) | 保留原版实验向模型开放的工具定义，供兼容模式重放。 |

## benchmark/engineering

| 文件 | 用途 |
| --- | --- |
| [`README.md`](benchmark/engineering/README.md) | 查看实际引擎计算和直接复算的对照，单独统计。 |
| [`cases.csv`](benchmark/engineering/cases.csv) | 全部引擎任务的条件、完成状态和资源计数。统计失败率时以此为准。 |
| [`values.csv`](benchmark/engineering/values.csv) | 部分成功任务的逐种子计算量、区间半宽与复算一致性标志。 |

## benchmark/followup

| 文件 | 用途 |
| --- | --- |
| [`README.md`](benchmark/followup/README.md) | 专门检查组分方向和吸附热符号的 12 道诊断题。 |
| [`answers.jsonl`](benchmark/followup/answers.jsonl) | 逐题给出带方向或符号的参考值及容差。 |
| [`frozen.sha256`](benchmark/followup/frozen.sha256) | 校验专项题的冻结输入，在仓库根目录执行检查。 |
| [`predictions.jsonl`](benchmark/followup/predictions.jsonl) | 保存两组回答和工具调用记录，可用 `benchmark.score` 重算。 |
| [`questions.jsonl`](benchmark/followup/questions.jsonl) | 12 道专项题的工况、输入和问题。 |
| [`summary.json`](benchmark/followup/summary.json) | 汇总诊断集成绩，用于检查失误是否集中在某一类题。 |
| [`tools.json`](benchmark/followup/tools.json) | 记录专项题使用的修订工具参数与说明。 |

## benchmark/grounded

| 文件 | 用途 |
| --- | --- |
| [`README.md`](benchmark/grounded/README.md) | 对照路由初试与修订后按字段直接交付的结果。 |
| [`deepseek-followup.json`](benchmark/grounded/deepseek-followup.json) | 专项题的已核对参数与按题型得分。 |
| [`deepseek-followup.jsonl`](benchmark/grounded/deepseek-followup.jsonl) | 专项题修订后的逐题调用与交付结果。 |
| [`deepseek-main.json`](benchmark/grounded/deepseek-main.json) | 主集交付成绩、参数核对和重放次数汇总。 |
| [`deepseek-main.jsonl`](benchmark/grounded/deepseek-main.jsonl) | 主集修订后的逐题操作、MCP 返回字段与基线来源。 |
| [`pilot-followup.json`](benchmark/grounded/pilot-followup.json) | 专项初试的未选择操作次数与分组成绩。 |
| [`pilot-followup.jsonl`](benchmark/grounded/pilot-followup.jsonl) | 专项初试与基线，重放专项题时核对其来源。 |
| [`pilot-main.json`](benchmark/grounded/pilot-main.json) | 主集初试的未选择操作次数、交付分数与转述检查结果。 |
| [`pilot-main.jsonl`](benchmark/grounded/pilot-main.jsonl) | 主集初试和无工具基线，重放主集时作为 `--baseline-source`。 |

## benchmark/results

| 文件 | 用途 |
| --- | --- |
| [`README.md`](benchmark/results/README.md) | 原接口主评测的逐题记录、汇总和校验清单。 |
| [`frozen.sha256`](benchmark/results/frozen.sha256) | 校验冻结的主集输入。在仓库根运行 `sha256sum -c benchmark/results/frozen.sha256`。 |
| [`predictions.jsonl`](benchmark/results/predictions.jsonl) | 保存每道题无工具和有工具两组的原始回答、调用过程与用量。 |
| [`summary.json`](benchmark/results/summary.json) | 汇总各划分、任务和配对增减分，便于与离线重算对比。 |

## datasets

| 文件 | 用途 |
| --- | --- |
| [`README.md`](datasets/README.md) | 查找样本文件路径和 SHA-256。 |
| [`dataset.json`](datasets/dataset.json) | 给出每个参考结构的材料类别、相对路径和文件哈希，用于核对输入。 |

## examples

| 文件 | 用途 |
| --- | --- |
| [`README.md`](examples/README.md) | 查看从登记结构到准备吸附计算的示例。 |

## examples/google-adk

| 文件 | 用途 |
| --- | --- |
| [`README.md`](examples/google-adk/README.md) | 连接 Google ADK、复用前置计算并检查吸附作业的参数与确认步骤。 |
| [`adsorption.py`](examples/google-adk/adsorption.py) | 使用本地 RASPA3 示例检查吸附计划。真实执行需显式给出 `--confirm-example`。 |
| [`checkresult.py`](examples/google-adk/checkresult.py) | 用 ADK 连接服务并检查核心工具调用、可见工具和声明大小，输出核对记录。 |

## examples/google-adk/strus

| 文件 | 用途 |
| --- | --- |
| [`README.md`](examples/google-adk/strus/README.md) | 说明示例从哪里读取 MOF 和 COF，以及如何保留原始输入。 |

## quick_start

| 文件 | 用途 |
| --- | --- |
| [`README.md`](quick_start/README.md) | 用临时工作区验证 ADK 能否连接 MCP，无需模型密钥。 |
| [`agent.py`](quick_start/agent.py) | 创建临时工作区和 `McpToolset`，列出核心工具并调用 `health_check`。 |
| [`quick_start.sh`](quick_start/quick_start.sh) | 选择可用的 Python 环境，运行下方 ADK 连接检查。 |

## references

| 文件 | 用途 |
| --- | --- |
| [`CURATED-COFs-LICENSE.txt`](references/CURATED-COFs-LICENSE.txt) | 随 COF-5 结构保留的 CURATED-COFs MIT 许可。 |
| [`MOFid-LICENSE.txt`](references/MOFid-LICENSE.txt) | 随 MOFid 参考结构保留的 GPL v2 许可。 |
| [`README.md`](references/README.md) | 获取两份原始 CIF、材料身份依据和上游许可。 |
| [`cof.cif`](references/cof.cif) | COF-5 的原始结构，用于层内拓扑、堆积与层距检查。 |
| [`mof.cif`](references/mof.cif) | P1-IRMOF-1 的原始结构，用于 MOF 注册、几何和身份回归检查。 |

## scripts

| 文件 | 用途 |
| --- | --- |
| [`README.md`](scripts/README.md) | 启动服务、构建依赖、执行验证或导出发布包。 |
| [`adk_check.py`](scripts/adk_check.py) | 兼容入口，转交给 ADK 核对程序。 |
| [`build_mofid.sh`](scripts/build_mofid.sh) | 下载和构建 MOFid 及所需依赖。需要网络与本地编译环境。 |
| [`check_simulations.py`](scripts/check_simulations.py) | 读取已有模拟的原始输出与 MSD 表，独立复核数值，不会重跑引擎。 |
| [`export_release.py`](scripts/export_release.py) | 按允许的文件清单生成项目和独立基准压缩包，检查敏感内容并写入 SHA-256。 |
| [`file_guide.py`](scripts/file_guide.py) | 根据各目录的说明生成 文件索引，检查缺项、重复项或失效路径。 |
| [`guards.py`](scripts/guards.py) | 在隔离服务验证重复提交、确认、过期和重新连接行为。 |
| [`index_run.py`](scripts/index_run.py) | 索引已有验证记录，汇总环境、结果、输入文件与哈希。 |
| [`reference_run.py`](scripts/reference_run.py) | 将参考 CIF 复制到临时工作区，通过真实 stdio 子进程执行结构链并记录耗时。 |
| [`serve.sh`](scripts/serve.sh) | 选择 Python 解释器与数据目录，转发功能开关并启动 stdio 服务。 |
| [`verify.sh`](scripts/verify.sh) | 串联隔离测试、参考结构、ADK 调用和 pytest，把本次运行记录放入独立目录。 |
| [`verify_simulations.py`](scripts/verify_simulations.py) | 显式确认后启动真实 CPU 模拟，包括吸附和分子动力学。先阅读 资源和前提。 |

## src

| 文件 | 用途 |
| --- | --- |
| [`README.md`](src/README.md) | Python 源码入口。按协议、科学计算、任务执行和推荐流程查找实现。 |

## src/porous

| 文件 | 用途 |
| --- | --- |
| [`README.md`](src/porous/README.md) | 服务启动、请求处理、科学模块和数据定义的逐文件导览。 |
| [`__init__.py`](src/porous/__init__.py) | 提供服务版本号，供初始化和结果溯源使用。 |
| [`adk_guard.py`](src/porous/adk_guard.py) | 检查 ADK 当前轮次是否擅自改变用户指定的孔径分布分辨率。 |
| [`contracts.py`](src/porous/contracts.py) | 定义核心工具与隔离验证工具的输入、输出及公用字段。 |
| [`env.py`](src/porous/env.py) | 从环境变量和已安装程序定位 Zeo++、MOFid 与结构处理器。 |
| [`grounding.py`](src/porous/grounding.py) | 将带标签的测量值绑定到只读操作，挑选返回字段并保留单位。 |
| [`init_mcp.py`](src/porous/init_mcp.py) | 处理协议初始化、工具发现与调用、资源读取和提示词请求。 |
| [`main.py`](src/porous/main.py) | 解析工作区与功能开关，启动逐行读取请求的 stdio 循环。 |
| [`manuals.json`](src/porous/manuals.json) | 记录外部程序的文档来源、版本和授权线索。当前安装版本由健康检查读取。 |
| [`prompt.py`](src/porous/prompt.py) | 维护中英文 Agent 指令和 MCP 可发现的提示词。 |
| [`server.py`](src/porous/server.py) | 兼容 `python -m porous.server` 以及旧版 Python 导入路径。 |
| [`service.py`](src/porous/service.py) | 组装 `App`，按启动配置注册工具，校验请求并返回结构化结果或错误。 |

## src/porous/data

| 文件 | 用途 |
| --- | --- |
| [`LICENSE.md`](src/porous/data/LICENSE.md) | 随包分发的 RASPA3 参数和分子文件的许可与来源。 |
| [`README.md`](src/porous/data/README.md) | 查阅随包模型、分子定义、哈希和推荐依据。 |
| [`manifest.json`](src/porous/data/manifest.json) | 记录 RASPA3 版本、来源、单位、混合规则、相对路径和文件哈希。 |
| [`recommendations.json`](src/porous/data/recommendations.json) | 按结构版本记录证据、建议参数及风险，供只读推荐和计划复核使用。 |

## src/porous/data/forcefields

| 文件 | 用途 |
| --- | --- |
| [`README.md`](src/porous/data/forcefields/README.md) | 按框架查找原子类型和力场参数。 |

## src/porous/data/forcefields/Cu-BTC

| 文件 | 用途 |
| --- | --- |
| [`force_field.json`](src/porous/data/forcefields/Cu-BTC/force_field.json) | Cu-BTC 示例中的位点类型、非键相互作用与混合规则，配套 CO₂ 模型。 |

## src/porous/data/forcefields/IRMOF-1

| 文件 | 用途 |
| --- | --- |
| [`force_field.json`](src/porous/data/forcefields/IRMOF-1/force_field.json) | IRMOF-1 示例中的位点类型、非键相互作用与混合规则，配套 CO₂ 和甲烷模型。 |

## src/porous/data/molecules

| 文件 | 用途 |
| --- | --- |
| [`README.md`](src/porous/data/molecules/README.md) | 按框架查找配套的气体分子定义。 |

## src/porous/data/molecules/Cu-BTC

| 文件 | 用途 |
| --- | --- |
| [`CO2.json`](src/porous/data/molecules/Cu-BTC/CO2.json) | Cu-BTC 示例所用的 CO₂ 分子几何与位点定义。 |

## src/porous/data/molecules/IRMOF-1

| 文件 | 用途 |
| --- | --- |
| [`CO2.json`](src/porous/data/molecules/IRMOF-1/CO2.json) | IRMOF-1 混合气示例所用的 CO₂ 分子定义。 |
| [`methane.json`](src/porous/data/molecules/IRMOF-1/methane.json) | IRMOF-1 混合气示例所用的甲烷分子定义。 |

## src/porous/modules

| 文件 | 用途 |
| --- | --- |
| [`README.md`](src/porous/modules/README.md) | 逐项查找结构、孔性质、吸附和扩散算法，以及任务执行组件。 |
| [`__init__.py`](src/porous/modules/__init__.py) | 声明科学模块包。新增工具还需在对应工具表中注册。 |
| [`analysis.py`](src/porous/modules/analysis.py) | 从给定数值计算晶胞指标、二元选择性、吸附热和 MSD 拟合，无需提交模拟。 |
| [`catalog.py`](src/porous/modules/catalog.py) | 定位 RASPA3 程序、示例和包内模型，核对模型文件摘要。 |
| [`charges.py`](src/porous/modules/charges.py) | 将原始 CIF 位点映射到对称展开后的结构，核对电荷、扩胞并支持可选 EQeq 赋值。 |
| [`diffusion.py`](src/porous/modules/diffusion.py) | 准备单组分 NVT 轨迹，检查三维自 MSD 的扩散区间并拟合自扩散系数。 |
| [`engines.py`](src/porous/modules/engines.py) | 探测外部依赖，运行本地程序，处理版本、超时、错误和几何结果。 |
| [`forcefield.py`](src/porous/modules/forcefield.py) | 读取力场与刚性分子定义，检查位点和相互作用参数，按需加入氦探针。 |
| [`gcmc.py`](src/porous/modules/gcmc.py) | 展开模板与压力单位，生成单点或多阶段 RASPA3 输入及可审查快照。 |
| [`health.py`](src/porous/modules/health.py) | 汇总当前启用的工具和引擎可用性，为缺失能力给出诊断。 |
| [`henry.py`](src/porous/modules/henry.py) | 组织不同温度下的稀释极限采样，计算 Henry 系数与零覆盖吸附热。 |
| [`import_raspa3_output.py`](src/porous/modules/import_raspa3_output.py) | 解析 RASPA3 文本输出，核对模拟条件、截断半径、吸附口径和统计量。 |
| [`mixture.py`](src/porous/modules/mixture.py) | 组织混合气单点采样，按用户要求的组分方向计算绝对摩尔吸附选择性。 |
| [`pore_geometry.py`](src/porous/modules/pore_geometry.py) | 把孔径、表面积、孔体积和孔径分布整理为属性与可读取的分布数据。 |
| [`pxrd.py`](src/porous/modules/pxrd.py) | 按波长和 2θ 范围模拟粉末衍射，返回峰位、相对强度及计算条件。 |
| [`recommend_workflow.py`](src/porous/modules/recommend_workflow.py) | 接收研究目标与已知条件，调用只读推荐逻辑，返回建议步骤。 |
| [`registry.py`](src/porous/modules/registry.py) | 定义吸附工具参数与返回契约，分派准备、提交、查询和结果操作。 |
| [`structure_check.py`](src/porous/modules/structure_check.py) | 注册及整理结构，组织核查、MOF 身份识别和 COF 堆积判断。 |
| [`structure_worker.py`](src/porous/modules/structure_worker.py) | 在独立进程解析结构，利用 ASE 与 pymatgen 处理晶胞、位点和连通性。 |
| [`visualize.py`](src/porous/modules/visualize.py) | 从已有结果生成图表，保留数据顺序与缺失点信息。 |
| [`void_fraction.py`](src/porous/modules/void_fraction.py) | 准备氦 Widom 空隙率计算，检查已有估计是否与当前条件匹配。 |

## src/porous/modules/util

| 文件 | 用途 |
| --- | --- |
| [`README.md`](src/porous/modules/util/README.md) | 查看确认、持久化、执行、结果摘要和隔离测试的分工。 |
| [`__init__.py`](src/porous/modules/util/__init__.py) | 标记共享工具包，保持导入时不启动后台任务。 |
| [`comm.py`](src/porous/modules/util/comm.py) | 管理作业准备、确认令牌、状态转换、取消和幂等提交。 |
| [`common.py`](src/porous/modules/util/common.py) | 提供 JSON 序列化、大小限制、标识符、哈希、时间与校验工具。 |
| [`store.py`](src/porous/modules/util/store.py) | 保存并查询材料、结构、计算和属性，处理资源 URI 与分页列表。 |
| [`summary.py`](src/porous/modules/util/summary.py) | 把结构化结果转成客户端可读文本，保留吸附口径、单位、误差及错误提示。 |
| [`validation.py`](src/porous/modules/util/validation.py) | 隔离验证服务的计数器与状态机，用来验证过期和重复提交，不启动模拟。 |
| [`worker.py`](src/porous/modules/util/worker.py) | 在独立进程执行本地引擎，跟踪超时与各步骤结果，调用解析和汇总逻辑。 |

## src/porous/schemas

| 文件 | 用途 |
| --- | --- |
| [`README.md`](src/porous/schemas/README.md) | 查阅材料、计算、作业和结果等 JSON 对象的字段及约束。 |
| [`calculation.json`](src/porous/schemas/calculation.json) | 标识一次计算及其结构、计算类型和溯源信息。 |
| [`conditions.json`](src/porous/schemas/conditions.json) | 描述温度、压力、吸附质等计算条件。 |
| [`error.json`](src/porous/schemas/error.json) | 定义错误码、原因、可重试性和替代建议。 |
| [`isotherm_dataset.json`](src/porous/schemas/isotherm_dataset.json) | 保存同一组分和吸附口径下按压力组织的等温线点。 |
| [`job.json`](src/porous/schemas/job.json) | 描述作业状态、确认信息与执行进度。 |
| [`material.json`](src/porous/schemas/material.json) | 材料身份、类别、来源与外部标识。 |
| [`property.json`](src/porous/schemas/property.json) | 约定单个物性结果的数值、单位、方法和条件。 |
| [`provenance.json`](src/porous/schemas/provenance.json) | 记录引擎版本、参数和计算依据，便于复算。 |
| [`structure_model.json`](src/porous/schemas/structure_model.json) | 与材料关联的具体结构版本、内容哈希和处理记录。 |

## src/porous/workflows

| 文件 | 用途 |
| --- | --- |
| [`README.md`](src/porous/workflows/README.md) | 组合科研步骤，审查参数风险，汇总等温线与工作容量。 |
| [`__init__.py`](src/porous/workflows/__init__.py) | 标记流程包，使工作流和单项计算实现分开导入。 |
| [`isotherm.py`](src/porous/workflows/isotherm.py) | 从同一作业的已验证压力点生成等温线，用高压减低压计算工作容量并保留缺失值。 |
| [`recommendation.py`](src/porous/workflows/recommendation.py) | 将目标映射到计算步骤，检查已知条件、缺失项与可复用的前置结果。 |
| [`scientific_review.py`](src/porous/workflows/scientific_review.py) | 根据结构证据和实际计划核对适用范围、参数来源与风险提示。 |

## tests

| 文件 | 用途 |
| --- | --- |
| [`README.md`](tests/README.md) | 按改动类型选择单测和集成测试。 |
| [`budget.json`](tests/budget.json) | 定义工具列表大小和 ADK 声明的 token 警戒值，与 API 费用无关。 |
| [`test_adsorption.py`](tests/test_adsorption.py) | 使用受控输入检查吸附计划、提交确认、并发状态、失败处理和结果解析。 |
| [`test_analysis.py`](tests/test_analysis.py) | 验证数值工具、配对评分和真实 stdio 重放。 |
| [`test_contract.py`](tests/test_contract.py) | 核对 MCP 协商、工具契约、结构化响应、资源限制与隔离验证服务。 |
| [`test_grounding.py`](tests/test_grounding.py) | 验证题面绑定、字段提取、错误转述、交付记录及 DeepSeek 单次调用。 |
| [`test_recommendations.py`](tests/test_recommendations.py) | 验证推荐只读、材料证据和相互冲突的参数。 |
| [`test_science.py`](tests/test_science.py) | 检查结构格式、占位、客体处理、层间堆积、参考结构与科学负例。 |
| [`test_tasks.py`](tests/test_tasks.py) | 核对模型文件、混合选择性方向、热量符号、扩散拟合与不可用情形。 |

## tests/fixtures

| 文件 | 用途 |
| --- | --- |
| [`MCP-LICENSE`](tests/fixtures/MCP-LICENSE) | 随上游协议 Schema 保留的许可文本。 |
| [`README.md`](tests/fixtures/README.md) | 查找协议样例、反例和上游 Schema。 |
| [`mcp-schema.json`](tests/fixtures/mcp-schema.json) | 上游 MCP 协议结构，供契约测试核对协议消息。 |

## tests/fixtures/examples

| 文件 | 用途 |
| --- | --- |
| [`01_register_structure.json`](tests/fixtures/examples/01_register_structure.json) | 用工作区相对路径登记结构，返回材料和结构两个标识。 |
| [`02_pore_geometry.json`](tests/fixtures/examples/02_pore_geometry.json) | 展示孔径相关属性的名称、单位、计算方法和来源。 |
| [`03_identify_material.json`](tests/fixtures/examples/03_identify_material.json) | 展示材料身份识别请求与返回的标识信息。 |
| [`04_bet_surface_area.json`](tests/fixtures/examples/04_bet_surface_area.json) | BET 比表面积扩展示例。当前正式工具未开放这一接口。 |
| [`05_gcmc_prepare_submit.json`](tests/fixtures/examples/05_gcmc_prepare_submit.json) | 历史等温线示例，解释准备、确认、重复提交与过期。当前工具名和可用引擎请查 `tools/list`。 |
| [`06_guardrail_refusal.json`](tests/fixtures/examples/06_guardrail_refusal.json) | 对 COF 请求 MOFid 时应收到 `NOT_APPLICABLE` 和可选方案。 |
| [`07_health_check.json`](tests/fixtures/examples/07_health_check.json) | 展示服务能力、引擎状态及版本信息的组织形式。 |
| [`README.md`](tests/fixtures/examples/README.md) | 按场景查看请求、正常响应、保护性拒绝和预留功能示例。 |

## tests/fixtures/invalid

| 文件 | 用途 |
| --- | --- |
| [`01_register_structure.json`](tests/fixtures/invalid/01_register_structure.json) | 使用不支持的 `kind=file`。工作区相对路径应使用 `kind=path`。 |
| [`02_pore_geometry.json`](tests/fixtures/invalid/02_pore_geometry.json) | 在几何孔径查询中增加探针条件，检查接口能否拒绝不适用的参数。 |
| [`README.md`](tests/fixtures/invalid/README.md) | 查看需要被拒绝的旧格式及不支持的字段。 |

## tests/integrate_test

| 文件 | 用途 |
| --- | --- |
| [`README.md`](tests/integrate_test/README.md) | 查看外部程序、真实结构验证和显式确认模拟的运行条件。 |
