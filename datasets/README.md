# Dataset preparation · 数据集构建

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Follow the [ABACUS prepared-job pattern](https://github.com/deepmodeling/ABACUS-agent-tools/blob/main/datasets/create_data.py) to capture a structure and calculation input. Use Python 3.12 with the project dependencies installed. Run these commands from the repository root. No command launches an engine or model.

### Rebuild the planning snapshot

```bash
python datasets/validate_data.py
python datasets/create_data.py build --output dist/rebuilt
python datasets/validate_data.py dist/rebuilt
```

The four [v2 authoring tables](v2/README.md) and their schemas are the source of truth. The builder regenerates the CIF inventory, prompt-only cases, scoring references, first-route hints and development split. It preserves the reviewed annotations, licenses and schema versions. The two CIFs are separate from the hypothetical scenarios.

To extend a snapshot, use `build --base dist/rebuilt --add reviewed.json --output dist/next`. Each addition contains three objects named `tasks`, `parameters` and `provenance`, one row from each table. Assign a new task ID, use an existing workflow and keep its group. Repeat `--add` for more rows. Identical additions are idempotent. Conflicts or invalid references stop the build.

### Collect a candidate

```bash
python datasets/create_data.py collect references --cif mof.cif --material mof --source MOFid --license GPL-2.0 --output workspace/jobs.json
python datasets/create_data.py collect references --cif cof.cif --material cof --source CURATED-COFs --license MIT --base workspace/jobs.json --output workspace/jobs-v2.json
python datasets/validate_data.py workspace/jobs-v2.json
```

Replace `references` with a prepared job directory. If omitted, the current directory is used. Choose the material class explicitly. One UTF-8 CIF is selected automatically, otherwise use `--cif`. Optional `--description` and `--reference-id` link the research request and external evidence. The reference ID is an opaque pointer and provides no accuracy guarantee.

| Job | Inputs and scope |
| --- | --- |
| Structure | A single periodic CIF block. The parser checks finite coordinates and cell volume. |
| RASPA3 | `simulation.json` with one named framework and a component list. Preserve input fields, temperature in K, pressure in Pa when present, and hashes of available local force field and component JSON files. |
| Zeo++ | Project `input.cif` plus `request.json`, or `zeopp.json` with an argument array such as `["-ha","-res","out.res","input.cif"]`. Supported flags include `-res`, `-sa`, `-vol` and `-psd` with explicit output names. |

Input conventions follow the [RASPA3 commands](https://github.com/iRASPA/RASPA3/blob/main/docs/manual/commands.md) snapshot alongside v3.1.0 and [Zeo++ 0.4.7](https://github.com/lsmo-epfl/zeopp-lsmo/blob/master/documentation/README). The project adapter supplies the Zeo++ request defaults. This importer does not validate all engine options or reproduce the engine environment.

The `jobs-v1` collection stores original CIF text, input, conditions, provenance and hashes. Identity combines exact CIF bytes, engine, parsed input and available model file hashes. Matching inputs retain additional sources in `also_from`. Conflicting licenses or descriptions stop the import. Equivalent CIFs with different formatting can remain distinct. Each output must be new. Keep raw candidates in the ignored `workspace/` directory. Review rights and scientific evidence separately before using any label.

Resolve paths here and hash the original bytes. See [provenance and licenses](../references/README.md). These samples have no experimental adsorption labels or training splits. Protocol examples stay outside the dataset.

## 中文

在仓库根目录使用装有项目依赖的 Python 3.12 环境运行上面的命令。两条流程都只读已有输入，不会启动引擎或模型。

### 重建规划数据

`build` 从 [v2 人工标注表](v2/README.md#中文)和两个参考 CIF 重建独立快照，包括结构清单、题面、评分关联、第一条合法路线的方法提示和开发集划分。`validate_data.py` 不带参数时检查当前仓库，传入目录时检查快照。

增量添加已审核题目时，使用 `build --base dist/rebuilt --add reviewed.json --output dist/next`。增量文件包含 `tasks`、`parameters` 和 `provenance` 三个对象，各对应一条记录。使用新题号并沿用已有方法族和分组。可重复指定 `--add`，相同记录去重，冲突则停止。

### 采集待审核算例

`collect` 默认读取当前目录，也可指定作业目录。用 `--material`、`--source` 和 `--license` 标明材料类别、来源与许可。目录中有多个 CIF 时用 `--cif` 选择。可用 `--description` 保存科研需求，用 `--reference-id` 关联外部证据。该编号仅作引用，不自动核实参考值。

- 纯结构模式检查单个周期性 CIF 数据块。RASPA3 模式读取单框架 `simulation.json`，保留原始输入及可用的力场和分子文件哈希。
- Zeo++ 支持本项目作业目录的 `input.cif` 与 `request.json`，也可提供 `zeopp.json` 参数数组。参数只解析，不执行命令。
- `--base` 指定旧集合，`--output` 必须是新路径。按结构原始字节、引擎、输入参数和已找到的模型文件哈希去重，额外来源保存在 `also_from` 中。许可或描述冲突会停止导入。不判断不同写法的晶体是否等价。
- 采集记录含原始 CIF 和输入，默认标记为待审核。应保存在 Git 忽略的 `workspace/`，不得直接作为科学准确性标签。校验通过仅代表已检查的数据契约和完整性符合要求。

路径相对本目录，SHA-256 按原始字节计算。样本说明和许可见[来源说明](../references/README.md)。尚无模型训练集、划分脚本或独立吸附标签，不将协议示例补入数据集。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`create_data.py`](create_data.py) | Build planning snapshots and append prepared jobs to new collections. |
| [`validate_data.py`](validate_data.py) | Validate a repository, planning snapshot or candidate collection offline. |
| [`jobs.py`](jobs.py) | Parse CIF, RASPA3 and Zeo++ inputs and verify record identity. |
| [`__init__.py`](__init__.py) | Expose dataset preparation as a local Python package. |
| [`dataset.json`](dataset.json) | Map each reference sample to its material class, relative path and SHA-256 checksum. |
| [`v2/`](v2/README.md) | Define planning tasks, workflow dependencies and parameter constraints. |
