# 启动、验证与发布脚本

在仓库根目录运行。接入客户端时选 `serve.sh`。只想核对模型成绩时，参见 [PorousBench 离线评分](../benchmark/README.md)，无需启动模拟。

## 启动与环境

| 文件或目录 | 用途 |
| --- | --- |
| [`serve.sh`](serve.sh) | 选择 Python 解释器与数据目录，转发功能开关并启动 stdio 服务。 |
| [`build_mofid.sh`](build_mofid.sh) | 下载和构建 MOFid 及所需依赖。需要网络与本地编译环境。 |


## 服务与结构验证

| 文件或目录 | 用途 |
| --- | --- |
| [`verify.sh`](verify.sh) | 串联隔离测试、参考结构、ADK 调用和 pytest，把本次运行记录放入独立目录。 |
| [`guards.py`](guards.py) | 在隔离服务验证重复提交、确认、过期和重新连接行为。 |
| [`reference_run.py`](reference_run.py) | 将参考 CIF 复制到临时工作区，通过真实 stdio 子进程执行结构链并记录耗时。 |
| [`adk_check.py`](adk_check.py) | 兼容入口，转交给 [ADK 核对程序](../examples/google-adk/checkresult.py)。 |
| [`index_run.py`](index_run.py) | 索引已有验证记录，汇总环境、结果、输入文件与哈希。 |


## 实算与发布

| 文件或目录 | 用途 |
| --- | --- |
| [`verify_simulations.py`](verify_simulations.py) | 显式确认后启动真实 CPU 模拟，包括吸附和分子动力学。先阅读 [资源和前提](../tests/integrate_test/README.md)。 |
| [`check_simulations.py`](check_simulations.py) | 读取已有模拟的原始输出与 MSD 表，独立复核数值，不会重跑引擎。 |
| [`export_release.py`](export_release.py) | 按允许的文件清单生成项目和独立基准压缩包，检查敏感内容并写入 SHA-256。 |
| [`file_guide.py`](file_guide.py) | 根据各目录的说明生成 [文件索引](../FILES.md)，检查缺项、重复项或失效路径。 |
