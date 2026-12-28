# Scientific tools · 科学计算模块

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

With measurements, start with [numerical analysis](analysis.py). For new structures, [inspect them](structure_check.py) before requesting a [workflow](recommend_workflow.py). Review inputs and confirm before execution.

For selectivity discrepancies, check direction and absolute loadings in [mixture analysis](mixture.py), then [recompute the ratio](analysis.py). Trace questionable loadings through the [parser](import_raspa3_output.py) and [input builder](gcmc.py).

### Structure workflow

Register a relative path or upload Base64 data up to 8 MiB. Never expose your whole home directory.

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

The adsorption adapter targets RASPA3 3.0.28 with rigid frameworks, Lennard-Jones interactions and Lorentz–Berthelot mixing. Set `RASPA3_BIN` and `RASPA3_DATA` for the executable and data directory. Check site compatibility before selecting a [model](../data/README.md). Native RASPA3 charge assignment failed site verification in this version. Use explicit EQeq only on ordered neutral P1 inputs with unique labels. Report absolute and excess loadings separately. Excess loading requires a matching helium void fraction.

With `--adsorption`, `convert_structure` exports registered geometry as `cif`, `poscar`, periodic extended `xyz` or `lammps_data` (atomic style, metal units). Read `conversion.resource_uri` to obtain `content`. Each export is parsed again and checked for composition, lattice metric and periodic site displacement ≤ 10⁻⁵ Å. Inspect `losses` and recheck labels before assigning a force field. Stripping detected charges, constraints or topology requires `allow_lossy=true`. Keep the original for non-geometric metadata.

Use `get_job_result(job_id, direction)` to evaluate an existing mixture point without resubmission. For external absolute loadings, `binary_selectivity` accepts omitted `halfwidths`. A zero denominator or an interval spanning zero prevents a ratio. Marginal widths alone do not determine the ratio uncertainty.

## 中文

已有测量值时用 [analysis.py](analysis.py)。从结构出发时，先做 [结构核查](structure_check.py)，再查 [工作流建议](recommend_workflow.py)。准备模拟会生成可复核的输入，实际执行还需确认。

要检查混合气选择性，先在 [mixture.py](mixture.py) 核对分子、分母和绝对吸附量，再用 [analysis.py](analysis.py) 单独复算。若原始吸附量本身可疑，从 [文本解析](import_raspa3_output.py) 追溯到 [输入生成](gcmc.py)。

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

吸附适配器以 RASPA3 3.0.28 为目标，使用刚性框架、Lennard-Jones 相互作用及 Lorentz–Berthelot 混合规则。可通过 `RASPA3_BIN` 和 `RASPA3_DATA` 指定程序和数据目录。使用[内置模型](../data/README.md#中文)前核对位点。此版本原生赋电荷未通过位点核验，显式 EQeq 仅适用于标签唯一、有序、中性的 P1 输入。分别报告绝对和过量吸附量，后者需匹配的氦空隙率。

启用 `--adsorption` 后，`convert_structure` 可在 CIF、POSCAR、周期扩展 XYZ 及 LAMMPS data 之间转换。LAMMPS 导出使用 atomic 形式与 metal 单位。读取 `conversion.resource_uri` 的 `content` 获取文件内容。工具回读校验元素组成、晶胞度量与周期位移（≤10⁻⁵ Å）。检查 `losses`，重新核对标签。检测到要丢弃电荷、约束或拓扑时需明确设置 `allow_lossy=true`。非几何信息以原件为准。

已有混合气结果可向 `get_job_result` 传入 `job_id` 和 `direction` 直接求选择性。外部绝对吸附量用 `binary_selectivity`，允许省略 `halfwidths`。分母为零或已知区间覆盖零时不报比值。仅有各组分误差不能确定比值的误差。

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
