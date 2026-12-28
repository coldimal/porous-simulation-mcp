# Porous Simulation MCP

[English](#english) · [中文](#中文) · [File guide](#file-guide) · **[All files](FILES.md)**

## English

Porous Simulation MCP connects Google ADK and other stdio clients to local MOF and COF analysis. Inspect structures, calculate pore properties and diffraction, prepare adsorption or diffusion jobs, and verify numerical results. The project protocol is v0.3. The local server needs no model key.

[Install](#installation) · [Connect](#connecting-a-client) · [DeepSeek Flash](#try-deepseek-flash) · [Results](#evaluation) · [File index](FILES.md)

| Goal | Start here | Next step |
| --- | --- | --- |
| Connect an agent | [Quick start](quick_start/README.md) | [Google ADK](examples/google-adk/README.md) |
| Check selectivity | [Use measured loadings](src/porous/modules/analysis.py) | [Prepare a mixture simulation](src/porous/modules/mixture.py) |
| Assess a recommendation | [Workflow selection](src/porous/workflows/recommendation.py) | [Evidence and risk](src/porous/data/recommendations.json) |
| Verify an answer | [Paired results](benchmark/grounded/README.md) | [Replay](benchmark/verify_ground.py) |
| Evaluate a research plan | [24 development tasks](benchmark/v2/data/README.md) | [Offline checks](benchmark/v2/README.md) · [Report](benchmark/v2/REPORT.md) |
| Prepare data | [Simulation examples](datasets/README.md) | [Create an example](datasets/create-data.py) |
| Add a calculation | [Scientific modules](src/porous/modules/README.md) | [Registration](src/porous/modules/registry.py) and [tests](tests/README.md) |

### Installation

Use Python 3.12+ on Linux or Ubuntu WSL. Run from the repository root. For offline scoring alone, run just the final command.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
mkdir -p workspace
porous-mcp --help
python -m benchmark.score
```

### Connecting a client

Use the installed executable and an existing, dedicated workspace. Replace both absolute paths. The server reads one JSON-RPC message per line on stdin. Keep private files outside the workspace.

```json
{
  "mcpServers": {
    "porous": {
      "command": "/absolute/path/to/.venv/bin/porous-mcp",
      "args": ["--workspace", "/absolute/path/to/workspace", "--adsorption", "--analysis"]
    }
  }
}
```

| Profile | Tools | Capability |
| --- | ---: | --- |
| Default | 10 | Registration, inspection, curation, identity, pores and diffraction |
| `--analysis` | 14 | Adds numerical analysis without external simulation executables |
| `--adsorption` | 28 | Adds recommendations, preparation, approval, execution and results |
| `--adsorption --analysis` | 32 | All production tools. Check `health_check` first. |

The analysis tools are `cell_metrics`, `binary_selectivity`, `heat_from_henry` and `msd_fit`. Try this `binary_selectivity` request. The inputs list CO₂ first, but the requested ratio is CH₄ over CO₂.

```json
{"species":["CO2","CH4"],"direction":["CH4","CO2"],"fractions":[0.25,0.75],"loadings":[1.2,0.6],"halfwidths":[0.03,0.01]}
```

Expect about 0.16667 with absolute loadings in mmol/g. The tool withholds the ratio if the denominator interval includes zero. See [analysis contracts](src/porous/modules/analysis.py).

### Try DeepSeek Flash

Install the optional client and supply `DEEPSEEK_API_KEY` through your environment. The next example sends a **paid request** to DeepSeek. Use only shareable prompts. The `--cny` option estimates a cumulative cap for the same ledger. Verify current pricing with the provider.

```bash
python -m pip install '.[benchmark]'
python -m benchmark.ground --ask 'Binary N2, Ar (in that order). Gas mole fractions [0.4,0.6], absolute loadings [0.32,0.96] mmol/g with interval half widths [0.02,0.04]. Compute equilibrium selectivity Ar/N2 normalized by the gas ratio.' --cny 1
```

The expected selectivity is 2. The client binds labelled inputs and returns the selected MCP field directly. Ambiguous requests may yield `needs_review`. See [supported inputs](benchmark/grounded/README.md). This client does not read CIFs or submit simulations. Keep `local-results/interactive.ledger` to preserve the running spending estimate.

### Evaluation

| DeepSeek Flash task | No tools | With MCP |
| --- | ---: | ---: |
| Main test with labelled inputs and direct field delivery | 15/32 | 32/32 |
| Open questions with sufficient information in the prompt | 10/14 | 10/14 |
| Open questions requiring local structures | 0/2 | 1/2 |

Each of the 16 open questions had one attempt per arm. The model could choose from eight read-only operations or answer directly. It used tools on four questions. Preliminary grading required the core result, scientific judgment and a consistent explanation. Only aggregate open-task scores are shared. For the labelled numerical tasks the client offers one compatible operation and clarification. These tests do not establish predictive accuracy against experiments.

Replay the main test without a model key.

```bash
python -m benchmark.score benchmark/grounded/deepseek-main.jsonl
python -m benchmark.verify_ground benchmark/grounded/deepseek-main.jsonl --baseline-source benchmark/grounded/pilot-main.jsonl
```

#### Original five-tool comparison

| Split | No tools | Tools available |
| --- | ---: | ---: |
| Main test, original interface | 15/32 | 28/32 |
| Development, original interface | 4/8 | 8/8 |
| Direction and sign checks, revised interface | 4/12 | 12/12 |

The original main test gained 40.625 percentage points. Records retain selectivity regressions and heat-sign errors. The diagnostic set is reported separately. Supplied measurements test postprocessing and method choice. See [engine comparisons](benchmark/engineering/README.md) for the separate L3 study.

[Dataset and submissions](benchmark/README.md) · [Results](benchmark/RESULTS.md) · [Predictions](benchmark/results/predictions.jsonl) · [Scoring](benchmark/score.py)

### Distribution and licensing

Original software uses the [MIT license](LICENSE). Original questions and annotations use [CC BY 4.0](benchmark/LICENSE.md). [Third-party materials](THIRD_PARTY.md) retain their own terms. Cite the [software](CITATION.cff), [benchmark](benchmark/CITATION.cff), split and interface.

```bash
python -m pip install '.[verify,charges,plot,benchmark]'
python -m pytest -q tests --ignore=tests/test_science.py
python scripts/export_release.py --output dist/release
```

The exporter creates separate project and benchmark archives with SHA-256 manifests. Keep workspaces, API configuration and logs outside Git.

### Adsorption

Start with `bash scripts/serve.sh --adsorption` in WSL or `wsl.exe -d Ubuntu -- bash scripts/serve.sh --adsorption` in Windows. PowerShell users can also run `.\start.ps1 -Adsorption` if enabled. The flag is incompatible with `--validation-only`. Set `POROUS_WORKSPACE` to override `workspace/`.

- The adapter targets [RASPA3 3.0.28](https://github.com/iRASPA/RASPA3/tree/v3.0.28), rigid frameworks and molecules, Lennard-Jones interactions and Lorentz–Berthelot mixing. Set `RASPA3_BIN` for the executable and `RASPA3_DATA` for examples. Check [bundled models](src/porous/data/manifest.json) before reuse. Matching site names alone do not establish applicability.
- Check `health_check`, `catalog` and `forcefield`. Install `python -m pip install -e '.[charges,plot,verify]'` for Open Babel EQeq, plotting and ADK. Native RASPA3 assignment failed site verification in this version. Explicit `method="eqeq"` is available for ordered, neutral P1 structures with unique labels. Review derived charges. gRASPA is disabled.
- Approve an entire isotherm and track individual pressures. Only `submit_job` launches a simulation. Report absolute and excess loadings separately with uncertainty and provenance. Excess loading requires a matching helium void fraction. Existing RASPA3 text outputs can be imported read-only.

### Windows and structure workflow

On Ubuntu WSL2, `.\start.ps1` waits for stdio requests until the client closes stdin. Replace the sample path in this Windows configuration.

```json
{
  "mcpServers": {
    "porous": {
      "command": "wsl.exe",
      "args": ["-d", "Ubuntu", "--cd", "C:\\path\\to\\porous-simulation-mcp", "--", "bash", "scripts/serve.sh"]
    }
  }
}
```

Put CIFs in the dedicated workspace. Register a relative path or upload Base64 data up to 8 MiB. Never expose your whole home directory.

1. Call `health_check`, then `list_objects`. The default page has 50 entries and the maximum is 200. Keep filters unchanged when passing `next_cursor`.
2. Call `register_structure` with one of these examples.

```json
{"source":{"kind":"path","path":"mof.cif"},"material_class_hint":"mof"}
```

```json
{"source":{"kind":"path","path":"cof.cif"},"material_class_hint":"cof"}
```

3. Pass `structure_model.structure_model_id` to `inspect_structure`. If needed, register the same content again with its verified material class. Overlaps, disorder or missing periodic frameworks block downstream analysis.
4. For `curate_structure`, specify complete guest indices, retained elements for disordered sites or fractional hydrogen coordinates. Steps use zero-based indices on the current structure. Retain the original and recheck the new ID. Geometry is strict by default. Explicit `structure_policy="as_is"` retains isolated components with a warning.
5. `pore_geometry` returns global diameters and, with a probe, channel information. `pore_surface_volume` and `pore_size_distribution` require a probe. The native histogram bin width is 0.1 Å. Replace the ID below. This geometric sphere represents no specific gas.

```json
{"structure_model_id":"stm_Example01","engine":"zeopp","probe":{"name":"geometric-sphere","radius_angstrom":1.2}}
```

6. Use `identify_material` in `auto` mode and review `complete` and `warnings`. For `simulate_pxrd` provide `wavelength_angstrom` and an increasing `two_theta_range`, such as 1.5406 and [2,40]. With a successful inspection, independent geometry and diffraction can proceed even if identity is unresolved.
7. Inspect `isError` and `structuredContent`. For truncated output, paginate or read `resource_uri` with `resources/read`. Resources include `pore://structures/{structure_model_id}/file`, `pore://properties/{property_id}`, `pore://calculations/{calculation_id}` and `pore://manuals/{tool}`.

The [ADK check](examples/google-adk/checkresult.py) discovers tools, passes IDs between calls, verifies responses and closes its temporary workspace without a model key. Adjust client timeouts for longer calculations.

### Local verification

The [integration guide](tests/integrate_test/README.md) covers optional single-gas, COF, mixture, Widom, plotting and diffusion runs. Ordinary unit tests do not launch these runs. Use separate stdio connections for production and validation.

```bash
# From the repository root
source .venv/bin/activate
bash scripts/verify.sh
```

This creates a fresh directory and runs isolated counters, real structures, ADK and tests. Plain pytest skips five checks requiring fresh evidence.

| Check | Command |
| --- | --- |
| Production | `bash scripts/serve.sh` |
| Lazy discovery | `bash scripts/serve.sh --lazy` then read `pore://tools/{name}` |
| Isolated preparation, approval and idempotency | `bash scripts/serve.sh --validation-only` |
| ADK checks | `python examples/google-adk/checkresult.py /tmp/porous-adk.json` |
| Controlled clock and reconnect | `python scripts/guards.py /tmp/porous-guards.json` |

The service stores SQLite data, inputs and calculations in `.porous/` under the workspace. Isolated tests use `.porous-test/`. Stop processes and back up important data before cleaning individual disposable runs. Preserve reference evidence and originals.

### Environment rebuild

Tested on Ubuntu WSL using Python 3.12.15 and the [Python dependency snapshot](requirements.lock). Prepare Git, a C++ toolchain, Zeo++ and an isolated MOFChecker environment first. Installation on a clean machine has not been independently verified.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
bash scripts/build_mofid.sh
bash scripts/verify.sh
```

- Zeo++ discovery uses PATH or installed package metadata, tested with zeopp-lsmo 0.4.7. Set `ZEO_NETWORK` for an alternate binary and `ZEO_VERSION` when conda metadata is missing.
- Set `MOFCHECKER_PYTHON` to the isolated interpreter or use package discovery. MOFChecker 0.9.6 was tested. Keep its pymatgen and ASE dependencies separate. The lock excludes the two micromamba environments.
- `POROUS_DEPS` defaults to `~/.local/share/porous-mcp` for MOFid, Open Babel and build tools. jdk4py provides Java. The build script patches fresh sources only. Downloads and initial tokenizer setup require network access. Local calculations require no remote compute.

## 中文

本地服务可接入 Google ADK 和其他 stdio 客户端，支持 MOF、COF 结构检查、孔性质与衍射、吸附与扩散模拟及数值复核。项目协议 v0.3。启动本地服务无需模型密钥。

[快速安装](#快速安装) · [体验 DeepSeek](#deepseek-flash-快速体验) · [评测结果](#deepseek-评测结果) · [全部文件](FILES.md)

| 你要做什么 | 从哪里开始 | 接着看什么 |
| --- | --- | --- |
| 第一次接入 Agent | [启动示例](quick_start/README.md) | [Google ADK 接入](examples/google-adk/README.md) |
| 计算混合气选择性 | [给定吸附量直接算](src/porous/modules/analysis.py) | [从结构准备混合气模拟](src/porous/modules/mixture.py) |
| 理解推荐依据 | [目标如何匹配工作流](src/porous/workflows/recommendation.py) | [材料适用性与风险](src/porous/data/recommendations.json) |
| 核查模型有没有说错 | [DeepSeek 逐题记录](benchmark/grounded/README.md) | [离线重放](benchmark/verify_ground.py) |
| 检查科研方案 | [24 道开发题](benchmark/v2/data/README.md#中文) | [离线评分](benchmark/v2/README.md#中文) · [验收报告](benchmark/v2/REPORT.md) |
| 构建数据集 | [计算算例](datasets/README.md#中文) | [生成算例](datasets/create-data.py) |
| 添加新计算工具 | [计算实现](src/porous/modules/README.md) | [工具注册](src/porous/modules/registry.py) 与 [测试选取](tests/README.md) |

### 快速安装

Linux / Ubuntu WSL，Python 3.12+。从项目根目录运行下列命令。离线复算评测分数只需最后一行。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
mkdir -p workspace
porous-mcp --help
python -m benchmark.score
```

### 连接客户端

将以下两个绝对路径替换为已安装的 `porous-mcp` 和已创建的专用工作目录。服务通过标准输入逐行接收 JSON-RPC。四项数值分析可独立使用，调用外部引擎前须先安装相应软件。

```json
{
  "mcpServers": {
    "porous": {
      "command": "/absolute/path/to/.venv/bin/porous-mcp",
      "args": ["--workspace", "/absolute/path/to/workspace", "--adsorption", "--analysis"]
    }
  }
}
```

| 启动配置 | 工具数 | 用途 |
| --- | ---: | --- |
| 默认 | 10 | 注册、核查、结构整理、身份识别、孔性质和衍射 |
| `--analysis` | 14 | 增加无需外部模拟引擎的数值后处理 |
| `--adsorption` | 28 | 增加只读推荐、计算准备、确认、执行和分析 |
| `--adsorption --analysis` | 32 | 开启全部正式工具，建议先调用 `health_check` |

`--analysis` 提供 `cell_metrics`、`binary_selectivity`、`heat_from_henry` 和 `msd_fit`。例如，按 CO₂、CH₄ 顺序给出数据，求 CH₄ 相对于 CO₂ 的平衡选择性。

```json
{"species":["CO2","CH4"],"direction":["CH4","CO2"],"fractions":[0.25,0.75],"loadings":[1.2,0.6],"halfwidths":[0.03,0.01]}
```

`binary_selectivity` 将返回约 0.16667。输入为绝对吸附量，单位 mmol/g。分母区间包含零时不报告数值。接口与输入范围见[分析模块](src/porous/modules/analysis.py)。

### DeepSeek Flash 快速体验

MCP 服务本身不依赖模型密钥。需要让 DeepSeek 选择计算操作时，在仓库根目录安装可选客户端，通过环境变量 `DEEPSEEK_API_KEY` 提供密钥。只发送可向服务商披露的题面。以下命令会发起付费请求，`--cny` 是同一个本地账本的累计费用估算上限，实际价格以服务商为准。

```bash
python -m pip install '.[benchmark]'
python -m benchmark.ground --ask '组分顺序 [N2,Ar]，气相摩尔分数 [0.4,0.6]，绝对吸附量 [0.32,0.96] mmol/g，区间半宽 [0.02,0.04]，计算选择性 Ar/N2' --cny 1
```

预期 Ar/N₂ 选择性为 2。客户端按显式标签绑定输入，直接展示本地 MCP 返回字段。遇到歧义可能返回 `needs_review`。只支持[列出的输入形式](benchmark/grounded/README.md)，不读取结构文件或提交模拟。交互账本在 `local-results/interactive.ledger`，请保留以便累计计费。

### DeepSeek 评测结果

| 任务 | 无工具 | 使用 MCP |
| --- | ---: | ---: |
| 32 道主测试题，带标签参数和直接结果交付 | 15/32 | 32/32 |
| 14 道开放科研题，题面信息充分 | 10/14 | 10/14 |
| 2 道开放科研题，需要本地结构文件 | 0/2 | 1/2 |

开放题共 16 道，每组每题一次。模型可自行选择 8 个只读操作或直接回答。按核心结果、科学判断和解释一致性初评，只有 4 题主动调用工具。开放题仅提供汇总，原始复核材料保留在本地。数值主测试中每题只提供一个兼容操作及澄清选项，结果不代表开放科研或实验预测精度。

以下命令离线复核主测试，无需模型密钥。

```bash
python -m benchmark.score benchmark/grounded/deepseek-main.jsonl
python -m benchmark.verify_ground benchmark/grounded/deepseek-main.jsonl --baseline-source benchmark/grounded/pilot-main.jsonl
```

### 早期 DeepSeek 对照

| 同一 DeepSeek Flash 模型 | 无工具 | 开放五个只读工具 |
| --- | ---: | ---: |
| 主测试，原接口 | 15/32 | 28/32 |
| 开发题，原接口 | 4/8 | 8/8 |
| 方向和正负号专项新题，修订接口 | 4/12 | 12/12 |

主测试提升 40.625 个百分点，选择性退步和吸附热符号错误保留在原始记录中。专项题用于诊断。题目给出输入数据，考查数值后处理和方法选择。真实引擎复算另见 [L3 记录](benchmark/engineering/README.md)。上述得分不能用来表示实验预测准确率。

[英文基准说明及投稿格式](benchmark/README.md) · [完整成绩](benchmark/RESULTS.md) · [模型逐题输出](benchmark/results/predictions.jsonl) · [离线评分器](benchmark/score.py)

### 发布和授权

原创代码采用 [MIT](LICENSE)，原创基准题目及标注采用 [CC BY 4.0](benchmark/LICENSE.md)。[第三方材料](THIRD_PARTY.md) 保留原许可。引用时注明[软件版本](CITATION.cff)、[基准版本](benchmark/CITATION.cff)、题目划分和工具接口。

```bash
python -m pip install '.[verify,charges,plot,benchmark]'
python -m pytest -q tests --ignore=tests/test_science.py
python scripts/export_release.py --output dist/release
```

发布脚本生成独立项目和基准包，各有 SHA-256 清单。它只收集列出的源文件、参考数据和公开结果。请勿提交个人工作区、API 配置或运行日志。

### 启用吸附计算

在项目根目录，Windows 推荐 `wsl.exe -d Ubuntu -- bash scripts/serve.sh --adsorption`，允许执行 PowerShell 脚本时也可用 `.\start.ps1 -Adsorption`。WSL 用 `bash scripts/serve.sh --adsorption`。客户端也可在下方配置的参数末尾增加 `"--adsorption"`。与隔离测试开关互斥。设置 `POROUS_WORKSPACE` 指向允许读取的工作目录，项目默认使用 `workspace/`。

- 当前执行与解析适配 [RASPA3 3.0.28](https://github.com/iRASPA/RASPA3/tree/v3.0.28)。限刚性框架与刚性分子、LJ 和 Lorentz–Berthelot 混合规则。设置 `RASPA3_BIN` 指定引擎。自带[精简参数表](src/porous/data/manifest.json)，与示例同名的位点不保证适用于其他结构。ADK 实算示例还需要安装目录中的示例 CIF，可通过 `RASPA3_DATA` 指定。
- 用 `health_check`、`catalog` 查看能力，`forcefield` 检查位点和模型。安装 `pip install -e '.[charges,plot,verify]'` 可启用 Open Babel EQeq、绘图及 ADK 示例。RASPA3 原生赋电荷在该版本未通过位点核验，需显式选择 `method="eqeq"`。仅支持有序、标签唯一的中性 P1 体系，结果需要人工判断适用性。gRASPA 未启用。
- 等温线整条确认，逐点记录。模拟只经 `submit_job` 执行。结果区分绝对与过量吸附量、统计误差与依据。过量吸附量需要匹配的氦空隙率。支持已有 RASPA3 文本输出的只读导入。

### 在本机接入

Windows 已验证使用 Ubuntu WSL2。在本目录运行 `.\start.ps1` 会启动 stdio 服务，等待客户端发来逐行 JSON-RPC。它不打开网页。退出由客户端关闭 stdin。也可直接给 MCP 客户端配置以下命令，请将示例路径替换为实际仓库目录。

```json
{
  "mcpServers": {
    "porous": {
      "command": "wsl.exe",
      "args": ["-d", "Ubuntu", "--cd", "C:\\path\\to\\porous-simulation-mcp", "--", "bash", "scripts/serve.sh"]
    }
  }
}
```

默认数据根为项目中的 `workspace/`。先把 CIF 放入该目录，路径注册时只传相对路径，例如 `mof.cif`。也可通过客户端上传 Base64 数据。请用专门的数据目录，避免将整个主目录交给服务。普通数据上限 8 MiB。WSL 下可设置 `POROUS_WORKSPACE` 指向其他本地目录。

#### Agent 调用顺序

1. 用 `health_check` 确认能力，再通过 `list_objects` 查询是否已经登记。默认 50 条，最多 200 条，后续页沿用筛选条件与 `next_cursor`。
2. 用 `register_structure` 登记结构。下例各行分别是两个可用的请求参数。

```json
{"source":{"kind":"path","path":"mof.cif"},"material_class_hint":"mof"}
```
```json
{"source":{"kind":"path","path":"cof.cif"},"material_class_hint":"cof"}
```

3. 把返回的 `structure_model.structure_model_id` 传给 `inspect_structure`。确认材料类别后再分析。若首次未指定类型，可用相同内容和已核实的类别再次登记。重叠、无序和无周期骨架会阻断后续分析。
4. 需要修复时调用 `curate_structure`，显式指定完整游离组分的原子索引、要保留的占位元素或补氢分数坐标。操作按顺序应用在当前结构上，索引从 0 开始。保留原件，对新 ID 复检。几何工具默认严格模式，只有明确传入 `structure_policy="as_is"` 才保留未处理的孤立组分继续计算，并附警告。
5. `pore_geometry` 给出全局孔径。传探针时另给通道。`pore_surface_volume` 和 `pore_size_distribution` 需要探针，后者固定原生箱宽 0.1 Å。下例为几何球，未指定任何真实气体。请替换示范 ID。

```json
{"structure_model_id":"stm_Example01","engine":"zeopp","probe":{"name":"geometric-sphere","radius_angstrom":1.2}}
```

6. `identify_material` 以 `auto` 区分 MOF 与 COF。检查 `complete` 和 `warnings`。`simulate_pxrd` 需要 `wavelength_angstrom` 和递增的 `two_theta_range`，例如 1.5406 和 [2,40]。身份未判定时，已通过结构核查的独立几何和衍射分析仍可进行。
7. 先看 `isError` 与 `structuredContent`，按错误提示决定后续操作。遇到 `truncated` 按游标翻页或用 `resources/read` 读取 `resource_uri`。原文件用 `pore://structures/{structure_model_id}/file`，性质、计算与手册分别用 `pore://properties/{property_id}`、`pore://calculations/{calculation_id}`、`pore://manuals/{tool}`。

实际 ADK 代码见 [examples/google-adk/checkresult.py](examples/google-adk/checkresult.py)，从 `McpToolset` 发现工具、传递上一调用的 ID、核对返回值，再关闭连接。它只在临时目录内测试，可用下方命令独立复查，无需模型密钥。长计算应按需设置客户端超时。

### 本机复验

单组分、COF、混合气、Widom、绘图和扩散的可选实算及独立复算命令见[集成验证](tests/integrate_test/README.md)。这些计算不会由普通单测自动启动。

在 WSL 的项目根执行。正式服务和独立测试服务各自占用一个 stdio 连接，测试工具不会出现在正式服务。

```bash
# 在项目根目录执行
source .venv/bin/activate
bash scripts/verify.sh
```

完整验证会在本地生成独立运行目录，执行隔离计数器、真实结构链、ADK 和测试。直接运行 `python -m pytest` 会跳过需要新生成记录的 5 个集成用例。

| 单独运行 | 命令 |
| --- | --- |
| 正式服务 | `bash scripts/serve.sh` |
| 精简目录 | `bash scripts/serve.sh --lazy`，完整定义用 `resources/read` 读取 `pore://tools/{name}` |
| 隔离测试服务 | `bash scripts/serve.sh --validation-only`，额外两个工具只验证准备、确认及幂等计数 |
| ADK 全工具调用 | `python examples/google-adk/checkresult.py /tmp/porous-adk.json` |
| 受控时钟和重连 | `python scripts/guards.py /tmp/porous-guards.json` |

服务在数据根的 `.porous/` 持久化 SQLite、输入数据和计算记录，测试实例使用 `.porous-test/`。清理前先停止相应进程并备份需要保留的记录。只删除确定可丢弃的测试目录或单个复验目录。不要清空参考证据或原始结构。

### 依赖与重建

已验证环境为 Ubuntu WSL Python 3.12.15，依赖见 [requirements.lock](requirements.lock)。移机时先准备 Ubuntu、Python 3.12、Git、C++ 编译工具、Zeo++ 和隔离的 MOFChecker 环境，再在新的 WSL 用户环境执行以下命令。全新机器的依赖安装未独立验收。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
bash scripts/build_mofid.sh
bash scripts/verify.sh
```

- 几何程序通过 PATH 或已安装的包元数据定位，对应 zeopp-lsmo 0.4.7。改用其他位置时设置 `ZEO_NETWORK`。没有 conda 元数据时通过 `ZEO_VERSION` 注明版本。
- `MOFCHECKER_PYTHON` 可指定装有 MOFChecker 的 Python，未设置时按包元数据查找，实测 MOFChecker 0.9.6。与主环境分离，避免混用 pymatgen 和 ASE。两个现成的 micromamba 环境不在 Python 锁文件里。
- `POROUS_DEPS` 默认为 `~/.local/share/porous-mcp`，放置 MOFid、配套 OpenBabel、Python 路径和构建工具。Java 由 jdk4py 提供。脚本只在新源码目录应用兼容性修改，不会覆盖已完成的构建。依赖下载及首次获取分词表需要网络。运行时无需远程计算。

## File guide

### Directories

| File or directory | Purpose |
| --- | --- |
| [`src/`](src/README.md) | Start here for the Python package, request routing and scientific modules. |
| [`quick_start/`](quick_start/README.md) | Check that Google ADK can connect to MCP without a model key. |
| [`examples/`](examples/README.md) | Walk through structure registration and adsorption planning with Google ADK. |
| [`datasets/`](datasets/README.md) | Reuse RASPA3 and Zeo++ inputs or export a prepared job. |
| [`references/`](references/README.md) | Inspect the two original CIFs, their provenance and upstream licenses. |
| [`benchmark/`](benchmark/README.md) | Replay DeepSeek results and inspect tool failures. |
| [`benchmark/v2/`](benchmark/v2/README.md) | Grade task understanding, workflow order and parameter choices offline. |
| [`scripts/`](scripts/README.md) | Start the service, build dependencies, run checks and export releases. |
| [`tests/`](tests/README.md) | Choose unit and integration checks for the component you changed. |

### Entry points and project metadata

| File or directory | Purpose |
| --- | --- |
| [`server.py`](server.py) | Launch the stdio server from a source checkout through `porous.main`. |
| [`start.ps1`](start.ps1) | Start the server from Windows through Ubuntu WSL and forward profile flags. |
| [`pyproject.toml`](pyproject.toml) | Define Python requirements, optional dependencies, package data and the `porous-mcp` command. |
| [`requirements.lock`](requirements.lock) | Pin Python packages for the verification environment. Install external engines separately. |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Build the wheel, check documentation, replay offline results, run tests and verify exports on pushes and pull requests. |
| [`.gitattributes`](.gitattributes) | Normalize source line endings while preserving the exact bytes of CIF, JSON, JSONL and CSV files. |
| [`.gitignore`](.gitignore) | Exclude credentials, workspaces, ledgers, test evidence and local builds from Git. |
| [`README.md`](README.md) | Install the server, connect a client, try DeepSeek and interpret benchmark results. |
| [`FILES.md`](FILES.md) | Search all tracked files by name, scientific quantity or purpose. |
| [`CITATION.cff`](CITATION.cff) | Provide GitHub with the software title, version and citation credits. |
| [`LICENSE`](LICENSE) | Set the MIT license terms for the original software. |
| [`THIRD_PARTY.md`](THIRD_PARTY.md) | Identify the licenses for benchmark data, structures, force fields and protocol fixtures. |
