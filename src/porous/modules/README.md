# 科学计算模块

已有测量值时用 [analysis.py](analysis.py)。从结构出发时，先做 [结构核查](structure_check.py)，再查 [工作流建议](recommend_workflow.py)。准备模拟会生成可复核的输入，实际执行还需确认。

## 结构和孔性质

| 文件或目录 | 用途 |
| --- | --- |
| [`structure_check.py`](structure_check.py) | 注册及整理结构，组织核查、MOF 身份识别和 COF 堆积判断。 |
| [`structure_worker.py`](structure_worker.py) | 在独立进程解析结构，利用 ASE 与 pymatgen 处理晶胞、位点和连通性。 |
| [`pore_geometry.py`](pore_geometry.py) | 把孔径、表面积、孔体积和孔径分布整理为属性与可读取的分布数据。 |
| [`pxrd.py`](pxrd.py) | 按波长和 2θ 范围模拟粉末衍射，返回峰位、相对强度及计算条件。 |
| [`charges.py`](charges.py) | 将原始 CIF 位点映射到对称展开后的结构，核对电荷、扩胞并支持可选 EQeq 赋值。 |
| [`forcefield.py`](forcefield.py) | 读取力场与刚性分子定义，检查位点和相互作用参数，按需加入氦探针。 |


## 吸附、扩散和后处理

| 文件或目录 | 用途 |
| --- | --- |
| [`gcmc.py`](gcmc.py) | 展开模板与压力单位，生成单点或多阶段 RASPA3 输入及可审查快照。 |
| [`void_fraction.py`](void_fraction.py) | 准备氦 Widom 空隙率计算，检查已有估计是否与当前条件匹配。 |
| [`mixture.py`](mixture.py) | 组织混合气单点采样，按用户要求的组分方向计算绝对摩尔吸附选择性。 |
| [`henry.py`](henry.py) | 组织不同温度下的稀释极限采样，计算 Henry 系数与零覆盖吸附热。 |
| [`diffusion.py`](diffusion.py) | 准备单组分 NVT 轨迹，检查三维自 MSD 的扩散区间并拟合自扩散系数。 |
| [`import_raspa3_output.py`](import_raspa3_output.py) | 解析 RASPA3 文本输出，核对模拟条件、截断半径、吸附口径和统计量。 |
| [`analysis.py`](analysis.py) | 从给定数值计算晶胞指标、二元选择性、吸附热和 MSD 拟合，无需提交模拟。 |
| [`visualize.py`](visualize.py) | 从已有结果生成图表，保留数据顺序与缺失点信息。 |


## 工具发现和运行环境

| 文件或目录 | 用途 |
| --- | --- |
| [`recommend_workflow.py`](recommend_workflow.py) | 接收研究目标与已知条件，调用只读推荐逻辑，返回建议步骤。 |
| [`registry.py`](registry.py) | 定义吸附工具参数与返回契约，分派准备、提交、查询和结果操作。 |
| [`catalog.py`](catalog.py) | 定位 RASPA3 程序、示例和包内模型，核对模型文件摘要。 |
| [`engines.py`](engines.py) | 探测外部依赖，运行本地程序，处理版本、超时、错误和几何结果。 |
| [`health.py`](health.py) | 汇总当前启用的工具和引擎可用性，为缺失能力给出诊断。 |
| [`util/`](util/README.md) | 查看确认、持久化、执行、结果摘要和隔离测试的分工。 |
| [`__init__.py`](__init__.py) | 声明科学模块包。新增工具还需在对应工具表中注册。 |


## 一个例子

要检查混合气选择性，先在 [mixture.py](mixture.py) 核对分子、分母和绝对吸附量，再用 [analysis.py](analysis.py) 单独复算。若原始吸附量本身可疑，从 [文本解析](import_raspa3_output.py) 追溯到 [输入生成](gcmc.py)。
