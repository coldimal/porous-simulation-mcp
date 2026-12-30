# Porous Simulation MCP

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

**MOF design** · Install `pip install '.[design]'` for optional editing and assembly. Select `--mofun --autografs --pormake` individually or together. See [building blocks, native edits and local inference](src/porous/modules/README.md#designing-a-mof).

A local MCP server for metal–organic frameworks (MOFs) and covalent organic frameworks (COFs). Connect Google ADK or another stdio client to inspect CIFs, analyze pores, simulate powder diffraction and plan adsorption or diffusion calculations. The server works without a model key.

### Quick start

Use Python 3.12+ on Linux or Ubuntu WSL. Run from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
mkdir -p workspace
porous-mcp --help
```

Configure your client with absolute paths. Keep private files outside the dedicated workspace.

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

| Profile | Tools | Use |
| --- | ---: | --- |
| Default | 10 | Structure checks, identification, pores and diffraction |
| `--analysis` | 14 | Adds cell metrics, selectivity, adsorption heat and MSD fitting |
| `--adsorption` | 30 | Adds conversion, workflow planning, jobs and working capacity |
| Both flags | 34 | Structure, adsorption and analysis |
| Add `--lammps --vasp --bader` to both | 53 | All profiles, including experimental local software adapters |

### Choose software

```bash
porous-mcp --workspace workspace --raspa3 --analysis --lammps --vasp --bader
```

Enable only the software you need. The CLI uses software-qualified names by default. For example, use `raspa3_diffusion` for the original MD calculation and `lammps_diffusion` for trajectory analysis. For older clients add `--compat legacy` with the original flags. Embedded Python callers can select `App(..., compat="modern")`. See the [software guide](src/porous/modules/README.md) for migration and supported models.

Set `LAMMPS_BIN` or `BADER_BIN` to a trusted executable if it is outside PATH. Inspect `health_check` and `catalog` first. Local jobs require a confirmed plan. VASP support covers local files only. Supply licensed potentials independently. No server submission is provided.

### First calculation

1. Call `health_check` to discover local engines. Copy a [reference CIF](references/README.md) into the workspace.
2. Call `register_structure` with `{"source":{"kind":"path","path":"mof.cif"},"material_class_hint":"mof"}`. Pass the returned `structure_model_id` to `inspect_structure`.
3. Use [pore analysis](src/porous/modules/README.md) or [plan an adsorption job](examples/google-adk/README.md). Check the force field, charges and conditions before approval. Only `submit_job` launches a prepared simulation.

Zeo++ and RASPA3 are separate installations. See [environment setup](scripts/README.md), [ADK quick start](quick_start/README.md) and [prepared cases](datasets/README.md).

### Evaluation

Run `python -m benchmark.score` for offline replay or `python -m benchmark.v2 --check` for [planning checks](benchmark/v2/README.md). See [DeepSeek results](benchmark/RESULTS.md), [direct field delivery](benchmark/grounded/README.md) and [engine comparisons](benchmark/engineering/README.md) for separate evaluation conditions. Live model requests may incur charges.

See the [tested examples](quick_start/README.md) for all 53 tools, [workflow inputs](src/porous/workflows/README.md) for temperature swings and [model limits](src/porous/data/README.md) for H₂ and N₂.

## 中文

**MOF 设计**　使用 `pip install '.[design]'` 安装可选编辑与组装依赖。按需启用 `--mofun --autografs --pormake`。参见[构件、结构编辑与本地推理](src/porous/modules/README.md#MOF-设计)。

这是面向 MOF 和 COF 研究的本地 MCP 服务。可从 Google ADK 或其他 stdio 客户端检查 CIF、分析孔结构、模拟粉末衍射，并准备吸附与扩散计算。服务本身无需模型密钥。

### 快速使用

在 Linux 或 Ubuntu WSL 下使用 Python 3.12 及以上版本，按上方命令安装，并将客户端配置中的路径替换为本地绝对路径。请单独建立工作区，避免放入无关的私有文件。

默认提供 10 个结构工具。启用 `--analysis` 后可计算晶胞参数、选择性、吸附热和自扩散系数。`--adsorption` 提供工作流推荐、计算准备和作业管理。同时启用两个选项可使用34 个工具，含结构转换和跨温压工作容量。

1. 调用 `health_check` 核对引擎，将[示例 CIF](references/README.md#中文) 复制到工作区。
2. 按上方示例调用 `register_structure`，将返回的 `structure_model_id` 传给 `inspect_structure`。
3. 选择[孔结构分析](src/porous/modules/README.md#中文)或[吸附计算](examples/google-adk/README.md#中文)。提交前核对力场、电荷和工况，确认后再调用 `submit_job`。

Zeo++ 和 RASPA3 需独立安装。参见[环境配置](scripts/README.md#中文)、[ADK 快速接入](quick_start/README.md#中文)和[算例](datasets/README.md#中文)。

### 软件包选择

```bash
porous-mcp --workspace workspace --raspa3 --analysis --lammps --vasp --bader
```

可单独启用需要的软件。所有选项开启后共 53 个工具。命令行默认使用软件前缀。原 `diffusion` 改为 `raspa3_diffusion`，`lammps_diffusion` 用于轨迹分析。旧客户端沿用原选项并加 `--compat legacy`。Python 嵌入调用可显式指定 `App(..., compat="modern")`。参见[分包说明](src/porous/modules/README.md#中文)。

先用 `health_check` 和 `catalog` 检查环境。可用 `LAMMPS_BIN` 和 `BADER_BIN` 指定可信程序。两者需确认后才能执行。VASP 仅准备输入和读取结果，用户自行提供授权势文件。新增软件适配器处于试验阶段，短作业和合成样例无法验证材料物性。

### 评测与复现

`python -m benchmark.score` 离线复算原有成绩。`python -m benchmark.v2 --check` 检查[科研规划评分器](benchmark/v2/README.md#中文)。[DeepSeek 对照](benchmark/RESULTS.md)、[字段读取](benchmark/grounded/README.md#中文)和[引擎复算](benchmark/engineering/README.md#中文)的条件不同，请分别解读。在线调用模型可能产生费用。

**Licensing · 授权** &nbsp; [Software MIT](LICENSE) · [Benchmark CC BY 4.0](benchmark/LICENSE.md) · [Third-party notices](THIRD_PARTY.md) · [Cite the software](CITATION.cff) · [Cite PorousBench](benchmark/CITATION.cff)

[教学样例](quick_start/README.md#中文)覆盖 53 个工具。跨温压任务见[工作流输入](src/porous/workflows/README.md#中文)，H₂ 和 N₂ 的适用范围见[模型说明](src/porous/data/README.md#中文)。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`src/porous/`](src/porous/README.md) | Start here for the Python package, request routing and scientific modules. |
| [`quick_start/`](quick_start/README.md) | Check that Google ADK can connect to MCP without a model key. |
| [`examples/google-adk/`](examples/google-adk/README.md) | Walk through structure registration and adsorption planning with Google ADK. |
| [`datasets/`](datasets/README.md) | Reuse RASPA3 and Zeo++ inputs or export a prepared job. |
| [`references/`](references/README.md) | Inspect the two original CIFs, their provenance and upstream licenses. |
| [`benchmark/`](benchmark/README.md) | Replay DeepSeek results and inspect tool failures. |
| [`benchmark/v2/`](benchmark/v2/README.md) | Grade task understanding, workflow order and parameter choices offline. |
| [`scripts/`](scripts/README.md) | Start the service, build dependencies, run checks and export releases. |
| [`tests/`](tests/README.md) | Choose unit and integration checks for the component you changed. |
| [`server.py`](server.py) | Launch the stdio server from a source checkout through `porous.main`. |
| [`start.ps1`](start.ps1) | Start the server from Windows through Ubuntu WSL and forward profile flags. |
| [`pyproject.toml`](pyproject.toml) | Define Python requirements, optional dependencies, package data and the `porous-mcp` command. |
| [`requirements.lock`](requirements.lock) | Pin Python packages for the verification environment. Install external engines separately. |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Build the wheel, check documentation, replay offline results, run tests and verify exports on pushes and pull requests. |
| [`.gitattributes`](.gitattributes) | Normalize source line endings while preserving the exact bytes of CIF, JSON, JSONL and CSV files. |
| [`.gitignore`](.gitignore) | Exclude credentials, workspaces, ledgers, test evidence and local builds from Git. |
| [`README.md`](README.md) | Install the server, connect a client and find examples. |
| [`CITATION.cff`](CITATION.cff) | Provide GitHub with the software title, version and citation credits. |
| [`LICENSE`](LICENSE) | Set the MIT license terms for the original software. |
| [`THIRD_PARTY.md`](THIRD_PARTY.md) | Identify the licenses for benchmark data, structures, force fields and protocol fixtures. |
