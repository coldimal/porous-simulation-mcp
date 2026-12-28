# Scientific tools · 科学计算模块

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

With measurements, start with [numerical analysis](analysis.py). For new structures, [inspect them](structure_check.py) before requesting a [workflow](recommend_workflow.py). Review inputs and confirm before execution.

For selectivity discrepancies, check direction and absolute loadings in [mixture analysis](mixture.py), then [recompute the ratio](analysis.py). Trace questionable loadings through the [parser](import_raspa3_output.py) and [input builder](gcmc.py).

## 中文

已有测量值时用 [analysis.py](analysis.py)。从结构出发时，先做 [结构核查](structure_check.py)，再查 [工作流建议](recommend_workflow.py)。准备模拟会生成可复核的输入，实际执行还需确认。

要检查混合气选择性，先在 [mixture.py](mixture.py) 核对分子、分母和绝对吸附量，再用 [analysis.py](analysis.py) 单独复算。若原始吸附量本身可疑，从 [文本解析](import_raspa3_output.py) 追溯到 [输入生成](gcmc.py)。

## File guide

### Structure and pores

| File or directory | Purpose |
| --- | --- |
| [`structure_check.py`](structure_check.py) | Register and curate structures, coordinate checks, identify MOFs and assess COF stacking. |
| [`structure_worker.py`](structure_worker.py) | Use ASE and pymatgen in a separate process to handle cells, atomic sites and connectivity. |
| [`pore_geometry.py`](pore_geometry.py) | Store pore dimensions, surface area, volume and size distributions with probe settings. |
| [`pxrd.py`](pxrd.py) | Simulate powder diffraction over a specified 2θ range and retain peak positions and intensities. |
| [`charges.py`](charges.py) | Map CIF sites to the expanded cell, check charges and repeats, and support optional EQeq assignment. |
| [`forcefield.py`](forcefield.py) | Validate force field sites and rigid molecules and add the helium probe when required. |

### Simulation and analysis

| File or directory | Purpose |
| --- | --- |
| [`gcmc.py`](gcmc.py) | Expand templates, convert pressures and build reviewable RASPA3 input bundles. |
| [`void_fraction.py`](void_fraction.py) | Prepare helium Widom calculations and check cached void fractions for compatibility. |
| [`mixture.py`](mixture.py) | Set up one mixture state and calculate directional selectivity from absolute molar loadings. |
| [`henry.py`](henry.py) | Sample the dilute limit at specified temperatures and estimate Henry coefficients and zero-coverage heat. |
| [`diffusion.py`](diffusion.py) | Prepare NVT trajectories, check the diffusive regime and fit three-dimensional self MSD. |
| [`import_raspa3_output.py`](import_raspa3_output.py) | Parse RASPA3 text and verify conditions, cutoffs, loading conventions and statistics. |
| [`analysis.py`](analysis.py) | Calculate cell metrics, selectivity, heat and MSD fits from measurements without a simulation job. |
| [`visualize.py`](visualize.py) | Plot stored results while preserving point order and gaps. |

### Discovery and execution

| File or directory | Purpose |
| --- | --- |
| [`recommend_workflow.py`](recommend_workflow.py) | Accept research goals and return a read-only plan for review. |
| [`registry.py`](registry.py) | Define adsorption tool contracts and dispatch preparation, submission and result requests. |
| [`catalog.py`](catalog.py) | Locate RASPA3 and its examples and validate bundled model checksums. |
| [`engines.py`](engines.py) | Detect dependencies, run local programs and handle versions, timeouts and geometric results. |
| [`health.py`](health.py) | Report enabled profiles, engine availability and setup diagnostics. |
| [`util/`](util/README.md) | Trace job confirmation, storage, execution, summaries and isolated checks. |
| [`__init__.py`](__init__.py) | Declare the scientific adapter package. Register new tools in the relevant tool table. |
