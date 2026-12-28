# Google ADK 接入与本地吸附示例

在 WSL 项目根使用已安装依赖的 Python 3.12+。示例通过 ADK 的 `McpToolset` 连接标准 stdio 服务，无需模型密钥。原有核心工具用 `python examples/google-adk/checkresult.py evidence/core-adk.json` 复验，输出文件已存在时会被覆盖。

## 示例文件

| 文件或目录 | 用途 |
| --- | --- |
| [`checkresult.py`](checkresult.py) | 用 ADK 连接服务并检查核心工具调用、可见工具和声明大小，输出核对记录。 |
| [`adsorption.py`](adsorption.py) | 使用本地 RASPA3 示例检查吸附计划。真实执行需显式给出 `--confirm-example`。 |
| [`strus/`](strus/README.md) | 说明示例从哪里读取 MOF 和 COF，以及如何保留原始输入。 |

## 先查询工作流

启用 `--adsorption` 后，向 `recommend_workflow` 发送已知条件。仅有目标时也可查询。例如用户只说比较两种气体吸附偏好，先传 `{"goal":"separation","gases":["CO2","CH4"]}`。待用户明确是无限稀释、混合平衡或扩散后再查对应路线。

已知总压和组成时可用以下请求。请将结构 ID 换成实际登记值。气相分数与气体列表逐项对应，选择性方向另行指定。

```json
{
  "goal": "equilibrium_selectivity",
  "structure_model_id": "REPLACE_WITH_REGISTERED_ID",
  "temperature_k": 294,
  "pressures": [{"value": 690, "unit": "kPa"}],
  "gases": ["CH4", "CO2"],
  "fractions": [0.75, 0.25],
  "direction": ["CO2", "CH4"],
  "loading_kind": "both"
}
```

读取 `recommendation.steps`、`risks` 和 `next_action`。每条分支保留工具、依赖、缺项、冲突、失败影响和依据。查询不生成输入包或作业。仅当分支为 `ready` 时才提供 `arguments`，实际调用仍需重新校验环境和参数。其他分支的 `candidates` 只供评估。调用方填写的值标为 `caller_unverified`，不代表用户授权。

| 目标 | 工作流与处理方式 |
| --- | --- |
| `adsorption`、`working_capacity` | 单组分单点用 gcmc，多压用 isotherm。工作容量需要 `capacity` 从低到高的两个已列入压力表的端点。整条确认，逐点管理。 |
| `equilibrium_selectivity` | 混合平衡用 mixture。S(A/B) = (qA/qB)/(yA/yB)，q 为绝对摩尔吸附量，y 为气相分数。分母未分辨就不报告数值。 |
| `affinity`、`heat` | 每种气体单独用 henry。吸附热另给对称温差 `delta_k`，核查温度及符号。 |
| `self_diffusion` | diffusion 需要每盒分子数、时间步和 MSD 拟合区间。温压不能代替装载。 |
| `helium_void`、`framework_charges` | 独立空隙率用 void_fraction。过量吸附优先复用相容缓存，未命中时内置 He Widom。电荷赋值走 check_charges 和有条件的 assign_charges。 |
| `pore_geometry`、`surface_volume`、`pore_distribution`、`pore_profile` | 分别检查直径和通道、几何面积体积、孔径分布，或独立执行后两种分析。探针传半径，单位 Å。 |
| `diffraction` | simulate_pxrd 需波长和 2θ 范围。比较实验前核实晶面和波长。 |

结构证据按[版本与来源](../../src/porous/data/recommendations.json)定位，再检查位点和[配套文件](../../src/porous/data/manifest.json)。只对已核实的几何或衍射用途给优先建议。IRMOF-1 的 CO₂ 与甲烷、Cu-BTC 的 CO₂ 均是探索性示例。上述条件若匹配已观察到偏差的 IRMOF-1 组合，会提示仅供诊断。其他材料须补充配套模型。未知版本禁止按名称转移参数。CIF 全零、电中性、有效位点电荷全零是三种不同判断。

准备时查看 `plan.scientific_review`，结果时查看 `provenance.parameters.scientific_review`。旧确认未含当前复核或条件发生变化时需要重新准备，旧任务不会自动重提。

## 从一个明确的科学问题开始

> 取 RASPA3 自带的 Cu-BTC 结构和配套 CO₂ 力场，在 298 K 下算 1、2 bar 两点的绝对和过量吸附量，并求工作容量。先给我看计算条件、前置计算和预算，等我确认再运行。

以下示例使用基本算例 11 的结构、分子与力场，自行选用两点短采样来验证软件。仅运行第一条命令会创建独立工作目录和待确认作业，不会启动 RASPA3。第二条命令创建新目录，授权运行脚本中定义的两条示例等温线。目录中保存输入、原始输出、ADK 调用和工具声明开销。

```bash
python examples/google-adk/adsorption.py
python examples/google-adk/adsorption.py --confirm-example
```

[完整示例](adsorption.py) 使用 He 探针 100 个循环。每个压力点初始化 50 个循环，生产 100 个循环。每次引擎调用限时 60 秒，单作业内串行执行。顺序模式复用独立模式的相同氦空隙率。测试还核对单位、过量吸附量、工作容量和历史导入。短采样仅供功能验证。

## Agent 调用顺序

1. 使用 `--adsorption` 启动，调用 `health_check`、`catalog`。确认 RASPA3 版本、可用数据与预算。无 GPU 适配时请用户决定是否选择 CPU。
2. 用 `register_structure` 注册工作区内的 CIF，再调用 `inspect_structure` 和 `check_charges`。核对结构、孤立组分、位点类型和电荷来源。确认模型适用于目标材料。下方结构 ID 需替换为注册结果。
3. 如只想生成输入，在下方参数中增加 `"calculation_type":"validate_inputs"` 并调用 `validate_inputs`。通过 `resources/read` 读 `plan.input_uri`，其中 `files` 是原始 CIF、力场和分子文件，`steps[].simulation` 是各步的 simulation.json。待计算的氦空隙率和前一压力点的坐标运行后才可用。服务会另存各步实际输入。
4. 调用 `isotherm` 准备作业。单点用 gcmc，去掉 capacity、mode，改用单个 pressure 对象。独立计算各点从空构型开始，顺序计算用 `sequential`，只传递前一点的坐标，各点重新初始化和统计。

```json
{
  "structure_model_id": "stm_Example01",
  "engine": "raspa3",
  "conditions": {"temperature_k":298,"adsorbates":[{"name":"CO2","mole_fraction":1}]},
  "pressures": [{"value":1,"unit":"bar"},{"value":2,"unit":"bar"}],
  "force_field":"Cu-BTC", "charge_scheme":"cif", "cutoff_angstrom":12,
  "mode":"independent", "loading_kind":"both",
  "helium":{"probe":"He-10.9-2.64","temperature_k":298,"cycles":100},
  "initialization_cycles":50, "cycles":100, "seed":12345, "timeout_s":60,
  "capacity":[{"value":1,"unit":"bar"},{"value":2,"unit":"bar"}]
}
```

5. 向用户展示 `plan` 中的显式参数、模板版本、前置任务、引擎、超胞、预算和输入链接。用户改参时重新准备，传 `replace_job_id` 作废原单。用户明确确认后才调用 `submit_job`，传入 `job_id`、`confirmed:true` 和原样返回的 `confirmation_token`。令牌绑定作业和快照，客户端负责收集真实用户确认。24 小时未提交则过期。断开后使用同一工作目录重连，按原 ID 查询。重复提交返回原状态。
6. 用 `get_job_status` 查进度，必要时 `cancel_job`。用 `get_job_result` 取逐点结果，读取 `steps[].raw_uri`、`input_uri` 和已保存的构型。检查每个点的状态与原因，独立点失败后继续，缺少前序构型时顺序点受阻。
7. `datasets` 为两种口径分列的等温线，`capacity` 是同一条等温线高压减低压。结果含 mmol/g、mol/kg、mg/g、分子数/晶胞和理想气体 273.15 K、101325 Pa 的 cm³(STP)/g。误差为 RASPA3 分块估计的 95% 区间半宽，未传播 He 和模型参数的不确定度。独立点用平方和开根号近似传播，顺序点协方差未知时留空。Qst 取吸附焓的相反数。骨架与吸附质相互作用能按每摩尔模拟盒归一化。大响应按 `truncated` 和 `resource_uri` 取回。复算时保存原始输入和版本。
8. 已有单系统、单组分 RASPA3 3.0.28 文本输出可通过 `import_raspa3_output` 提供工作区相对路径 `path` 逐份解析。导入不合并不同文件。需自行确认历史输出使用的氦空隙率有可靠来源。

## 输入选项

- `loading_kind` 可选 `absolute`、`excess`、`both`。只求绝对值时去掉 `helium`。申请过量时给出 He 参数，用匹配的结果或把前置步骤列入同一份确认单。可单独调用 `void_fraction`，沿用相同结构和目标气体模型，去掉 pressures、capacity、cycles、initialization_cycles、mode、loading_kind。He 的循环数放在 helium 中。[探针参数依据](https://research.tudelft.nl/files/41068069/iRASPA_GPU_accelerated_visualization_software_for_materials_scientists.pdf#page=10)为 ε/kB 10.9 K、σ 2.64 Å。
- `charge_scheme` 选 `cif` 时需要完整的非全零中性电荷列。若已知力场明确给出了适用的电荷，可选 `pseudo_atoms`。不按元素猜测化学位点。内置自动平衡未通过验证。
- 自定义定义需将 `force_field` 替换为 `{"force_field_file":"ff.json","molecule_file":"gas.json","units":"K,angstrom,e,amu,Pa","version":"1","source":"模型出处"}`。文件在工作区内，采用 RASPA3 JSON，使用 Lorentz–Berthelot 混合规则、刚性中性分子、无额外交叉项。公开前应核对模型许可。
- 支持 `template: {name, version, parameters}`。parameters 与顶层任务同名，顶层字段整体覆盖模板字段，`conditions` 覆盖时需给出完整对象。服务不替用户选气体或温度。
- 仅需运行已登记结构时，可参考脚本的 `tool_filter` 示例。过滤后的八项工具不包含注册和结构检查，须先完成这些步骤。

[结构样本](strus/README.md) · [模型评测说明](../../benchmark/README.md) · [最小接入](../../quick_start/agent.py)

## 项目协议 v0.3

旧工具 simulation_guide、adsorption_isotherm、prepare_calculation 分别迁移到 catalog、isotherm、validate_inputs。旧版结果可查，待提交计划须重新准备。隔离测试服务继续使用原始计数器接口。吸附模式下 tools/list 提供输入契约，完整输出契约按需读取 pore://tools/{name}。

| 工具 | 使用方式和限制 |
| --- | --- |
| gcmc | 一个温度、一种气体、单个 pressure，支持绝对与过量口径 |
| mixture | 同一总压下在 conditions.adsorbates 指定组分和气相摩尔分数，direction 按分子、分母排序。IRMOF-1 示例用 CO2 和 methane。选择性使用绝对摩尔吸附量，过量结果需要氦前置。暂不扫描压力或配比 |
| henry | 从单点参数去掉 pressure、loading_kind 和 helium。可加 delta_k，在 T ± delta_k 追加 Widom 采样。qst_zero 是 R Δln(Kp) / Δ(1/T) 估计，放热为正。误差按独立种子一阶传播，不包含温度间隔偏差 |
| diffusion | 无压力字段。指定 molecules、equilibration、step_ps、sample_every、replicas 和 fit_ps。只开放实测步长 0.0005 ps，NVT，三维自 MSD 斜率除以 6。检查原始时轴、拟合窗口与各向异性。多种子全部通过才给出汇总标准误 |
| visualize | 输入 iso_ 数据集或新版 PSD 的 prp_ ID，通过 resources/read 读取 figure_uri 内的 SVG 和 table_uri 对照表，缺点不插值 |
| assign_charges | 显式请求 eqeq，确认后读取 steps 中的派生结构 ID。重新检查派生结构后再准备吸附，不改变原文件 |

## 对话试用

在项目根目录配置 ADK 模型提供方所需凭据和 POROUS_ADK_MODEL，执行 PYTHONPATH=src adk web examples/google-adk 并选择 porous_agent。真实模型会收到工具响应，只使用可共享的测试材料。默认工作区为项目内 workspace/。下列问题由用户判断解释质量。

| 问题 | 预期行为 |
| --- | --- |
| 这个 MOF 在室温下能吸多少二氧化碳？ | 澄清温压、结构和吸附口径，说明模型建议及预算 |
| COF 没有电荷，能算吗？ | 检查位点与方法，先解释方案，再请求确认 |
| 它更偏好二氧化碳还是甲烷？ | 区分无限稀释和有限组成，明确选择性方向 |
| 画出刚才的曲线，哪些点值得重算？ | 回读数据并解释缺点，无授权不重算 |
| 甲烷在这个材料里扩散有多快？ | 核对负载、温度和统计区间，证据不足时解释限制 |
