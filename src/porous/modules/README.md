# Scientific tools · 科学计算模块

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

### Designing a MOF

Run the following from the repository root on Linux or WSL. Choose only the profiles you need. Keep the server in modern mode.

```bash
python -m pip install '.[design]'
mkdir -p workspace
porous-mcp --workspace workspace --mofun --autografs --pormake
```

1. Call `autografs_slots` with `{"topology":"pcu"}`. Inspect the returned slot order. For the bundled six- and two-connected slots, try `autografs_build` with the input below. An invalid combination returns its own failure alongside successful items.

```json
{"combinations":[{"topology":"pcu","blocks":["Zn_mof5_octahedral","Benzene_linear"]}]}
```

2. Expect a registered candidate with composition Zn4 C24 H12 O13, a CIF resource and a native framework URI. Keep the native URI for slot edits. Use `autografs_edit` with `operation="defect"`, `indices=[1]`, a chemical rationale in `basis` and explicit `confirmed=true` for a single uncapped vacancy. Inspect coordination before choosing compensation.
3. Pass the original structure ID to `autografs_deconstruct`. Review the inferred bonds, guests and periodic mapping. Use `pormake_build` with the following input after replacing the two placeholders. Without confirmation, inferred blocks are rejected.

```json
{"combinations":[{"topology":"pcu","nodes":["NODE_URI"],"linker":"LINKER_URI","confirmed":true}]}
```

**Building blocks.** Import installed names via `autografs_import` or `pormake_import`. For `mof_import_block`, supply name, role, source, license, version and sites such as `[{"element":"X","xyz":[0,0,0]},{"element":"C","xyz":[1,0,0]},{"element":"X","xyz":[2,0,0]}]`. This example tests geometry only. X marks an attachment point. Unknown charge stays unknown. `mof_find_blocks` groups matching ordered geometry, charge, role and bond indices. Rotations and atom permutations may remain separate. `mof_convert_block` exports geometry to XYZ. It cannot certify compatibility with a trained model.

**Local edits.** Use `mofun_match` to locate a periodic pattern. For `mofun_edit`, supply zero-based parent model indices to remove and absolute Cartesian insert sites in angstroms. Preview first and repeat with a reviewed basis and confirmation. Metal substitution takes a metal symbol. Mixing takes complete eligible groups and an exactly attainable fraction. Coordinated guest removal, detached replacements and overlapping sites are rejected. The site editor uses ASE geometry checks and MOFUN supplies pattern matching. Recheck charges and force fields after every edit.

**Optional GPU profiles.** Install [MOFFlow-2](https://github.com/nayoung10/MOFFlow-2/tree/385a5a7) and [MOFDiff](https://github.com/microsoft/MOFDiff/tree/e0b207e) in separate, trusted upstream environments. Set absolute `MOFFLOW2_ROOT`, `MOFFLOW2_PYTHON`, `MOFDIFF_ROOT` and `MOFDIFF_PYTHON` for the selected profiles. Keep each upstream .env consistent with its own root. Never use an untrusted model or checkpoint. The server does not download weights.

- `--mofflow2` expects upstream `logs/{csp,gen}/sp_module`, `logs/gen/seq_module_{cond,uncond}` with config.yaml and ckpt.pt, data/metals/gen/metal_lib_train.pkl and data/seqs/vocab.json. Use `mofflow2_generate` with `mode` set to `known_blocks` (native metal tokens and linker SMILES separated by <SEP>), `unconditional` or `conditional`. Known blocks use the native sequence loader. The default predictor requires dedicated CSP weights. Only explicit `predictor="gen"` selects the generation checkpoint for the same input. Inspect the returned atom counts and sequence, then independently verify final chemistry.
- `--mofdiff` expects pretrained/mofdiff_ckpt, the corresponding encoder and pretrained/bb_emb_space.pt. For unconditional sampling only, a matched pretrained/bb_compact.npz cache can substitute for that file when the original is absent. Use `mofdiff_generate` for `unconditional` sampling or `optimize` with data/MetalOxo.lmdb. Optimization starts from dataset samples.
- Check `catalog` first. Example planning input is `{"mode":"conditional","target_mmol_g":2,"count":1,"seed":42,"timeout_s":300}`. Only conditional generation and optimization accept the CO₂ vacuum-swing target. Review the plan and budget before `submit_job`. Use `get_job_status`, `cancel_job` or `get_job_result` and read samples_uri for individual outcomes. A target is never an adsorption measurement. Check candidates, rejected and review separately. A successful GPU job may produce zero usable candidates. On timeout or engine failure, check the failed step for complete samples. Partial files are ignored. The geometric screen uses the same short-contact and periodicity rules as inspect_structure. File discovery alone cannot verify inference or GPU compatibility.


### Software profiles

Run `porous-mcp --workspace workspace --raspa3 --analysis --lammps --vasp --bader` or select a subset. The older examples below use `--compat legacy`. The default CLI translates these names. Shared tools keep their names. Never mix the two modes in one session.

| Legacy | Default |
| --- | --- |
| `diffusion` | `raspa3_diffusion` |
| `forcefield` | `raspa3_forcefield` |
| `gcmc` | `raspa3_gcmc` |
| `henry` | `raspa3_henry` |
| `import_raspa3_output` | `raspa3_import_output` |
| `isotherm` | `raspa3_isotherm` |
| `mixture` | `raspa3_mixture` |
| `pore_geometry` | `zeopp_pore_geometry` |
| `pore_size_distribution` | `zeopp_pore_size_distribution` |
| `pore_surface_volume` | `zeopp_pore_surface_volume` |
| `simulate_pxrd` | `pymatgen_simulate_pxrd` |
| `validate_inputs` | `raspa3_validate_inputs` |
| `void_fraction` | `raspa3_void_fraction` |

Start with `recommend_workflow` and `{"engine":"lammps","goal":"self_diffusion","gases":["CH4"],"temperature_k":298}`. Review each dependency. The following operations are experimental.

| Profile | Supported path | Limits |
| --- | --- | --- |
| LAMMPS | Build a rigid host or import reviewed bonded data. Pass `model_uri` to minimization, relaxation or dynamics. Inspect the plan and explicitly confirm before `submit_job`. Read `steps[0].result` via `get_job_result`. Use `relaxed_model_uri` when available after checking residuals. | [Real units](https://docs.lammps.org/units.html), full atom style, periodic 3D LJ, arithmetic sigma, geometric epsilon, no tail correction, optional PPPM. Host ID 0 first, single-site guest IDs positive and unique. Imported data require embedded coefficients, no image flags, harmonic bonds, angles and impropers, OPLS torsions, special scaling 0/0/0.5. No input scripts. |
| Trajectories | Pass `trajectory_uri` to diffusion or RDF. Pass multiple NPT `thermo_uri` values to thermal analysis. Use [paired strains](https://docs.lammps.org/Howto_elastic.html) and externally supplied stresses for elasticity. | Diffusion requires fixed host, fixed cell and unwrapped single-site trajectories. Thermal estimates use restricted box lengths. Check equilibrium and block independence. NPT temperature deviations above 5% are screened out. Fixed bonds cannot predict decomposition. |
| VASP | Choose `action=prepare` or `read`. Read `input_uri` for the files and potential order. Read static XML with a role and explicit neutrality confirmation to obtain `energy_uri`. For C, H, G, H_star and G_star use complex, relaxed host and gas, then frozen host and gas. | Only neutral collinear PBE inputs. No POTCAR redistribution or VASP execution. Supply uncompressed files. Match settings for all energy references, include all guests, and use zero-based host indices for frozen references. [CHGCAR](https://vasp.at/wiki/CHGCAR) grids must match. |
| Bader | Import ACF.dat or prepare local partition using CHGCAR plus a reference or [AECCAR0 and AECCAR2](https://vasp.at/wiki/LAECHG). Review and confirm. Forward `acf_uri` to `bader_analysis`. | Verify atom order and missing vacuum charge. Net charge requires mapped ZVAL values. Install [Bader](https://henkelmanlab.org/code/bader/) separately. |

[Schema examples](../../../quick_start/cases.jsonl) use placeholders. Numerical tests with synthetic forces and densities check interfaces only. Do not treat their outputs as converged MOF or COF properties.

With measurements, start with [numerical analysis](analysis/__init__.py). For new structures, [inspect them](structure_check.py) before requesting a [workflow](recommend_workflow.py). Review inputs and confirm before execution.

For selectivity discrepancies, check direction and absolute loadings in [mixture analysis](raspa3/mixture.py), then [recompute the ratio](analysis/__init__.py). Trace questionable loadings through the [parser](raspa3/import_raspa3_output.py) and [input builder](raspa3/gcmc.py).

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

### MOF 设计

在 Linux 或 WSL 中安装 `.[design]`，按需启用 `--mofun`、`--autografs`、`--pormake`。先查询 `autografs_slots`，再使用英文示例按槽位顺序组装。示例应得到含 53 个原子的候选结构。保留原生框架引用，以便按槽位编辑。拆解得到的构件需核对连接关系，再交给 PORMAKE 或 AuToGraFS 重建。构件库按来源保留版本，X 表示连接点，未知电荷留空。

对已有晶体，先运行 `mofun_match`，再用 `mofun_edit` 预览官能化、配体或金属替换、混合配体、缺陷、补偿和客体操作。位点从 0 起算，插入坐标为母体晶胞内的笛卡尔坐标，单位 Å。确认化学依据后生成新结构。混合比例必须能由所选位点实现。补偿方案、配位、电荷与力场均需独立核查。

AI 工具通过 `--mofflow2` 和 `--mofdiff` 单独启用。按英文段落配置独立环境、权重和数据，使用 `catalog` 检查。给定构件需要模型原生序列，默认使用专用 CSP 权重。只有显式指定 `predictor="gen"` 时才使用生成阶段的结构预测器。请核对几何拒绝数、待复核数和候选数，作业执行成功时可用候选仍可能为零。性质条件生成和性质优化均需指定 CO₂ 真空变压工作容量目标，单位 mmol/g。确认作业后才能启动推理，结果按样本编号返回。超时或引擎报错时，失败步骤仍会保留已完整写出的样本。模型条件不能作为吸附计算结果。

### 多软件使用

旧例子使用 `--compat legacy`。默认工具名见上方对照表。使用 `--lammps`、`--vasp`、`--bader` 按需启用。可先向 `recommend_workflow` 传入 `{"engine":"vasp","goal":"adsorption_mechanism","gases":["CO2"]}`。推荐只返回计划。下列功能仍需按材料独立验证。

- LAMMPS 自动建模需提供审核过的刚性框架 LJ 类型。柔性框架导入需提供带系数的 full 格式 data 文件，采用 real 单位。框架分子 ID 为 0，客体使用独立正整数 ID。暂仅支持单中心客体。模型确认后准备任务，按摘要授权，使用 `get_job_result` 查看收敛条件。只在核对残余力和应力后使用 `relaxed_model_uri`。
- 扩散使用固定盒、固定框架和展开坐标。热膨胀按盒长和体积估算，至少需要三个有效温度，平均温度偏离目标超过 5% 的点不参与拟合。固定键模型无法确定分解温度。弹性工具生成成对应变，需另行提供各工况的应力。
- VASP 支持中性共线 PBE 输入，仅读写文件。使用 `action=prepare` 获取输入资源，`action=read` 导入结果。静态 XML 需注明角色和电中性，返回能量引用。按复合物、弛豫框架和气体、冻结框架和气体区分五种角色。差分密度要求晶胞、坐标及网格一致。
- Bader 可直接读取 ACF.dat，也能确认后在本机分区。积分使用 CHGCAR，参考使用 AECCAR0 与 AECCAR2 之和。核对原子顺序与真空电荷后，用 ZVAL 减分区电子数得到净电荷。

已有测量值时用 [analysis.py](analysis/__init__.py)。从结构出发时，先做 [结构核查](structure_check.py)，再查 [工作流建议](recommend_workflow.py)。准备模拟会生成可复核的输入，实际执行还需确认。

要检查混合气选择性，先在 [mixture.py](raspa3/mixture.py) 核对分子、分母和绝对吸附量，再用 [analysis.py](analysis/__init__.py) 单独复算。若原始吸附量本身可疑，从 [文本解析](raspa3/import_raspa3_output.py) 追溯到 [输入生成](raspa3/gcmc.py)。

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
| [`zeopp/pore_geometry.py`](zeopp/pore_geometry.py) | Store pore dimensions, surface area, volume and size distributions with probe settings. |
| [`pymatgen/pxrd.py`](pymatgen/pxrd.py) | Simulate powder diffraction over a specified 2θ range and retain peak positions and intensities. |
| [`charges.py`](charges.py) | Map CIF sites to the expanded cell, check charges and repeats, and support optional EQeq assignment. |
| [`raspa3/forcefield.py`](raspa3/forcefield.py) | Validate force field sites and rigid molecules and add the helium probe when required. |

### Simulation and analysis

| File or directory | Purpose |
| --- | --- |
| [`raspa3/gcmc.py`](raspa3/gcmc.py) | Expand templates, convert pressures and build reviewable RASPA3 input bundles. |
| [`raspa3/void_fraction.py`](raspa3/void_fraction.py) | Prepare helium Widom calculations and check cached void fractions for compatibility. |
| [`raspa3/mixture.py`](raspa3/mixture.py) | Set up one mixture state and calculate directional selectivity from absolute molar loadings. |
| [`raspa3/henry.py`](raspa3/henry.py) | Sample the dilute limit at specified temperatures and estimate Henry coefficients and zero-coverage heat. |
| [`raspa3/diffusion.py`](raspa3/diffusion.py) | Prepare NVT trajectories, check the diffusive regime and fit three-dimensional self MSD. |
| [`raspa3/import_raspa3_output.py`](raspa3/import_raspa3_output.py) | Parse RASPA3 text and verify conditions, cutoffs, loading conventions and statistics. |
| [`analysis/__init__.py`](analysis/__init__.py) | Calculate cell metrics, selectivity, heat and MSD fits from measurements without a simulation job. |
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

### Structure and analysis packages

| File | Purpose |
| --- | --- |
| [`raspa3/__init__.py`](raspa3/__init__.py) | Group the RASPA3 calculation adapters. |
| [`zeopp/__init__.py`](zeopp/__init__.py) | Group Zeo++ pore analysis. |
| [`ase/__init__.py`](ase/__init__.py) | Validate periodic extended XYZ and geometry-only LAMMPS conversions. |
| [`pymatgen/__init__.py`](pymatgen/__init__.py) | Group pymatgen structure tools. |
| [`mofid/__init__.py`](mofid/__init__.py) | Run the isolated MOF topology adapter. |
| [`mofchecker/__init__.py`](mofchecker/__init__.py) | Run overlap and component checks in the configured interpreter. |
| [`analysis/charge_difference.py`](analysis/charge_difference.py) | Verify frozen fragment mapping and integrate signed density differences. |

### LAMMPS

| File | Purpose |
| --- | --- |
| [`lammps/__init__.py`](lammps/__init__.py) | Define the opt-in LAMMPS contracts and allowed model settings. |
| [`lammps/prepare.py`](lammps/prepare.py) | Expand registered sites and construct a restricted triclinic data file. |
| [`lammps/forcefield.py`](lammps/forcefield.py) | Match reviewed Lennard-Jones types to framework sites and masses. |
| [`lammps/topology.py`](lammps/topology.py) | Check periodic widths, charge, bonds and atom identities. |
| [`lammps/packing.py`](lammps/packing.py) | Place single-site guests at an approved absolute loading. |
| [`lammps/import_model.py`](lammps/import_model.py) | Rebuild full-style data from numeric tables without executing imported commands. |
| [`lammps/dynamics.py`](lammps/dynamics.py) | Prepare minimization, cell relaxation and MD jobs and collect trajectories. |
| [`lammps/diffusion.py`](lammps/diffusion.py) | Project unwrapped displacements and calculate guest pair distributions. |
| [`lammps/thermal.py`](lammps/thermal.py) | Screen NPT blocks and estimate thermal response with fit errors. |
| [`lammps/mechanical.py`](lammps/mechanical.py) | Generate signed strains and estimate stiffness from supplied stresses. |

### VASP and Bader

| File | Purpose |
| --- | --- |
| [`vasp/__init__.py`](vasp/__init__.py) | Define separate file preparation and read modes. |
| [`vasp/inputs.py`](vasp/inputs.py) | Produce PBE input files and an ordered list of required potentials. |
| [`vasp/outputs.py`](vasp/outputs.py) | Check OUTCAR and XML convergence and import comparable static energies. |
| [`vasp/adsorption_energy.py`](vasp/adsorption_energy.py) | Separate relaxed, interaction and deformation energies. |
| [`vasp/electronic.py`](vasp/electronic.py) | Parse DOS and estimate sampled band edges with occupation checks. |
| [`bader/__init__.py`](bader/__init__.py) | Define the independent partition and import operations. |
| [`bader/partition.py`](bader/partition.py) | Verify a reference grid, run a confirmed partition and store ACF output. |
| [`bader/analysis.py`](bader/analysis.py) | Map electron counts to atoms and check charge conservation. |
| [`design/__init__.py`](design/__init__.py) | Discover optional software profiles and install shared block tools. |
| [`design/library.py`](design/library.py) | Store Cartesian fragments, anchor sites, source versions and geometry exports. |
| [`design/candidates.py`](design/candidates.py) | Screen periodic contacts and register candidate CIFs with provenance. |
| [`design/inference.py`](design/inference.py) | Bind model inputs to confirmation and recover individual sample outcomes. |
| [`design/runner.py`](design/runner.py) | Run upstream model scripts in their dedicated interpreters. |
| [`mofun/__init__.py`](mofun/__init__.py) | Find periodic patterns and preview or apply explicit site edits. |
| [`autografs/__init__.py`](autografs/__init__.py) | Build frameworks, edit native slots and extract provisional fragments. |
| [`pormake/__init__.py`](pormake/__init__.py) | Assemble node and edge combinations on installed nets. |
| [`mofflow2/__init__.py`](mofflow2/__init__.py) | Register known-block prediction and unconditional or conditional generation. |
| [`mofdiff/__init__.py`](mofdiff/__init__.py) | Register sampling and latent property optimization. |
