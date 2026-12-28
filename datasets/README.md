# Simulation examples · 计算算例

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Run the script in a prepared job directory, or pass its path from the repository root.

```bash
python datasets/create-data.py ./job -d "Estimate CO2 uptake in Cu-BTC at 323 K and 0.1 bar."
```

The script writes `job-data.json` without running a simulation. Omit `-d` to generate a description. Use `-o` to select a new file. Each record pairs `description` and `engine` with the native `input` and CIF lines in `stru`.

- **RASPA3** reads `simulation.json` and the named framework CIF. `model` identifies a [bundled parameter set](../src/porous/data/manifest.json) when the local force field and molecule files match. Keep custom parameter files with the job.
- **Zeo++** reads `zeopp.json` containing an argument list ending in the CIF filename, or a project `request.json` with `input.cif`.

The [RASPA3 v3.0.28 examples](../src/porous/data/manifest.json) retain their [MIT notice](../src/porous/data/LICENSE.md). The [COF-5 structure](../references/README.md) comes from CURATED-COFs. These examples contain inputs only.

## 中文

在已有作业目录中运行脚本，或在仓库根目录按上例传入作业路径。`-d` 指定科研目的，省略时自动生成说明。`-o` 可指定新文件。脚本只整理输入，不运行模拟。

- **RASPA3** 读取 `simulation.json` 和同名框架 CIF。力场与分子文件匹配时，`model` 指向[内置参数](../src/porous/data/manifest.json)。自定义参数文件需另行保留。
- **Zeo++** 读取以 CIF 文件名结尾的 `zeopp.json` 参数数组，或项目生成的 `request.json` 与 `input.cif`。

`stru` 按行保存 CIF，`input` 保留计算参数。算例不含实测值。科研规划评测见 [benchmark/v2](../benchmark/v2/README.md#中文)。

## File guide

| File | Purpose |
| --- | --- |
| [`create-data.py`](create-data.py) | Export a prepared job as one JSON example. |
| [`dataset.json`](dataset.json) | Reuse the Cu-BTC pure CO2 and IRMOF-1 binary adsorption inputs. |
| [`COF-5.json`](COF-5.json) | Estimate accessible surface area and pore volume using Zeo++. |
