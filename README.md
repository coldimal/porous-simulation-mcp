# Porous Simulation MCP

A local stdio MCP server for MOF and COF structures, pore geometry, adsorption, diffusion and numerical analysis. Includes [PorousBench 1.0](benchmark/README.md), an open paired evaluation with [model predictions, costs and failure analysis](benchmark/RESULTS.md).

## 项目导航

**[按文件名查用途](FILES.md)** · [快速安装](#快速安装) · [DeepSeek 单题调用](#deepseek-flash-快速体验) · [科学计算模块](src/porous/modules/README.md) · [运行测试](tests/README.md)

| 你要做什么 | 从哪里开始 | 接着看什么 |
| --- | --- | --- |
| 第一次接入 Agent | [启动示例](quick_start/README.md) | [Google ADK 接入](examples/google-adk/README.md) |
| 计算混合气选择性 | [给定吸附量直接算](src/porous/modules/analysis.py) | [从结构准备混合气模拟](src/porous/modules/mixture.py) |
| 理解推荐依据 | [目标如何匹配工作流](src/porous/workflows/recommendation.py) | [材料适用性与风险](src/porous/data/recommendations.json) |
| 核查模型有没有说错 | [DeepSeek 逐题记录](benchmark/grounded/README.md) | [离线重放](benchmark/verify_ground.py) |
| 添加新计算工具 | [计算实现](src/porous/modules/README.md) | [工具注册](src/porous/modules/registry.py) 与 [测试选取](tests/README.md) |

<details>
<summary><strong>展开根目录说明</strong> · 源码、示例、评测与配置</summary>

| 文件或目录 | 用途 |
| --- | --- |
| [`src/`](src/README.md) | Python 源码入口。按协议、科学计算、任务执行和推荐流程查找实现。 |
| [`quick_start/`](quick_start/README.md) | 用临时工作区验证 ADK 能否连接 MCP，无需模型密钥。 |
| [`examples/`](examples/README.md) | 查看从登记结构到准备吸附计算的示例。 |
| [`datasets/`](datasets/README.md) | 查找样本文件路径和 SHA-256。 |
| [`references/`](references/README.md) | 获取两份原始 CIF、材料身份依据和上游许可。 |
| [`benchmark/`](benchmark/README.md) | 复算 DeepSeek 成绩，按题查看工具请求、结果与失败。 |
| [`scripts/`](scripts/README.md) | 启动服务、构建依赖、执行验证或导出发布包。 |
| [`tests/`](tests/README.md) | 按改动类型选择单测和集成测试。 |
| [`server.py`](server.py) | 从源码启动 stdio 服务，转交给 [Python 主入口](src/porous/main.py)。 |
| [`start.ps1`](start.ps1) | 在 Windows 通过 Ubuntu WSL 启动服务，转发标准输入和可选开关。 |
| [`pyproject.toml`](pyproject.toml) | 声明 Python 版本、可选依赖、包数据和 `porous-mcp` 命令。 |
| [`requirements.lock`](requirements.lock) | 记录验证环境的 Python 依赖版本，外部模拟程序需单独安装。 |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | 推送和提交 PR 后构建安装包、重放离线成绩、运行测试并检查导出。 |
| [`.gitattributes`](.gitattributes) | 固定文本换行，保留 CIF、JSON、JSONL 和 CSV 数据的原始字节。 |
| [`.gitignore`](.gitignore) | 排除密钥、计算工作区、账本、测试记录和本地构建产物。 |
| [`README.md`](README.md) | 服务安装、客户端配置、DeepSeek 示例、评测范围与项目授权。 |
| [`FILES.md`](FILES.md) | 全仓文件索引，可在 GitHub 页内搜索文件名和科学术语。 |
| [`CITATION.cff`](CITATION.cff) | 为 GitHub 的引用功能提供软件名称、版本和署名。 |
| [`LICENSE`](LICENSE) | 原创软件的 MIT 许可。 |
| [`THIRD_PARTY.md`](THIRD_PARTY.md) | 区分原创代码、基准数据、结构、力场与协议样本的授权。 |

</details>

本地服务可接入 Google ADK 及其他支持 stdio 的 MCP 客户端。协议版本 v0.3。默认启用 10 个结构工具，按需开启吸附和数值分析。

## 快速安装

Linux / Ubuntu WSL，Python 3.12+。从项目根目录运行下列命令。离线复算评测分数只需最后一行。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
mkdir -p workspace
porous-mcp --help
python -m benchmark.score
```

To connect an MCP host, set the command to the installed `porous-mcp` executable and use an existing, dedicated workspace. The server reads newline-delimited JSON-RPC on stdin. Keep the workspace private. The four analysis tools run without simulation executables. Engine-specific tools require the corresponding local software.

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

| CLI profile | Tools | 用途 |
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

## DeepSeek Flash 快速体验

MCP 服务本身不依赖模型密钥。需要让 DeepSeek 选择计算操作时，在仓库根目录安装可选客户端，通过环境变量 `DEEPSEEK_API_KEY` 提供密钥。只发送可向服务商披露的题面。以下命令会发起付费请求，`--cny` 是同一个本地账本的累计费用估算上限，实际价格以服务商为准。

```bash
python -m pip install '.[benchmark]'
python -m benchmark.ground --ask '组分顺序 [N2,Ar]，气相摩尔分数 [0.4,0.6]，绝对吸附量 [0.32,0.96] mmol/g，区间半宽 [0.02,0.04]，计算选择性 Ar/N2' --cny 1
```

预期 Ar/N₂ 选择性为 2。客户端按显式标签绑定输入，直接展示本地 MCP 返回字段。遇到歧义可能返回 `needs_review`。只支持[列出的输入形式](benchmark/grounded/README.md)，不读取结构文件或提交模拟。交互账本在 `local-results/interactive.ledger`，请保留以便累计计费。

## DeepSeek 评测结果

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

## 早期 DeepSeek 对照 · Paired evaluation

| 同一 DeepSeek Flash 模型 | 无工具 | 开放五个只读工具 |
| --- | ---: | ---: |
| 主测试，原接口 | 15/32 | 28/32 |
| 开发题，原接口 | 4/8 | 8/8 |
| 方向和正负号专项新题，修订接口 | 4/12 | 12/12 |

主测试提升 40.625 个百分点，选择性退步和吸附热符号错误保留在原始记录中。专项题用于诊断。题目给出输入数据，考查数值后处理和方法选择。真实引擎复算另见 [L3 记录](benchmark/engineering/README.md)。上述得分不能用来表示实验预测准确率。

[英文基准说明及投稿格式](benchmark/README.md) · [完整成绩](benchmark/RESULTS.md) · [模型逐题输出](benchmark/results/predictions.jsonl) · [离线评分器](benchmark/score.py)

## 发布和授权

原创代码采用 [MIT](LICENSE)，原创基准题目及标注采用 [CC BY 4.0](benchmark/LICENSE.md)。[第三方材料](THIRD_PARTY.md) 保留原许可。引用时注明[软件版本](CITATION.cff)、[基准版本](benchmark/CITATION.cff)、题目划分和工具接口。

```bash
python -m pip install '.[verify,charges,plot,benchmark]'
python -m pytest -q tests --ignore=tests/test_science.py
python scripts/export_release.py --output dist/release
```

发布脚本生成独立项目和基准包，各有 SHA-256 清单。它只收集列出的源文件、参考数据和公开结果。请勿提交个人工作区、API 配置或运行日志。

## 启用吸附计算

在项目根目录，Windows 推荐 `wsl.exe -d Ubuntu -- bash scripts/serve.sh --adsorption`，允许执行 PowerShell 脚本时也可用 `.\start.ps1 -Adsorption`。WSL 用 `bash scripts/serve.sh --adsorption`。客户端也可在下方配置的参数末尾增加 `"--adsorption"`。与隔离测试开关互斥。设置 `POROUS_WORKSPACE` 指向允许读取的工作目录，项目默认使用 `workspace/`。

- 当前执行与解析适配 [RASPA3 3.0.28](https://github.com/iRASPA/RASPA3/tree/v3.0.28)。限刚性框架与刚性分子、LJ 和 Lorentz–Berthelot 混合规则。设置 `RASPA3_BIN` 指定引擎。自带[精简参数表](src/porous/data/manifest.json)，与示例同名的位点不保证适用于其他结构。ADK 实算示例还需要安装目录中的示例 CIF，可通过 `RASPA3_DATA` 指定。
- 用 `health_check`、`catalog` 查看能力，`forcefield` 检查位点和模型。安装 `pip install -e '.[charges,plot,verify]'` 可启用 Open Babel EQeq、绘图及 ADK 示例。RASPA3 原生赋电荷在该版本未通过位点核验，需显式选择 `method="eqeq"`。仅支持有序、标签唯一的中性 P1 体系，结果需要人工判断适用性。gRASPA 未启用。
- 等温线整条确认，逐点记录。模拟只经 `submit_job` 执行。结果区分绝对与过量吸附量、统计误差与依据。过量吸附量需要匹配的氦空隙率。支持已有 RASPA3 文本输出的只读导入。

## 在本机接入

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

### Agent 调用顺序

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

## 本机复验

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

## 依赖与重建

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
