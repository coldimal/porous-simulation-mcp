# 集成验证

在已安装依赖的 WSL 项目根目录运行 `bash scripts/verify.sh`。脚本创建独立输出目录，运行隔离服务、真实结构链与 ADK，最后校验本次结果。默认 pytest 跳过依赖这些结果的集成测试。

测试使用的 [MCP Schema](../fixtures/mcp-schema.json) 源于 [MCP 2026-07-28](https://github.com/modelcontextprotocol/modelcontextprotocol/tree/main/schema/2026-07-28)，附带[许可说明](../fixtures/MCP-LICENSE)。其余 JSON 是契约测试输入和反例，数值仅供测试。

[吸附测试](../test_adsorption.py) 使用隔离输入和可控执行器验证错误、确认、并发、依赖、解析与资源上限。运行 `bash scripts/verify.sh` 不会启动真实吸附作业。独立的 [ADK 示例](../../examples/google-adk/README.md) 提供真实 RASPA3 验证，需要显式指定 `--confirm-example`。默认输出目录 `evidence/` 已被 Git 忽略。

## 二期基础计算复验

只在已安装 RASPA3 3.0.28、Zeo++、Open Babel EQeq 和 Matplotlib 的本机运行。确认开关授权脚本在新建的 evidence 子目录执行固定的 CPU 软件测试，包含两条各 150000 步的 MD 轨迹。脚本会打印输出目录。不要用该开关代替 Agent 面向用户的作业确认。

```bash
python scripts/verify_simulations.py --confirm-examples
python scripts/check_simulations.py evidence/simulation-YYYYMMDD-HHMMSS
```

第一条命令从 RASPA3 安装目录取 Cu-BTC 与 IRMOF-1 示例 CIF，并使用项目中的 COF。COF 样本只按原始行号补齐独立标签，再由 EQeq 产生派生版本。测试力场使用 UFF 参数和示例 methane 位点，仅用于流程复验。默认不访问模型服务。第二条命令直接读取同一运行的原始文件，核对组分选择性、Henry 系数和热量差分、两张图的数据及两条自 MSD 的线性斜率。它不会重新提交计算。

真实结果若受采样不足影响，保留该运行记录，先查看失败步骤中的 reason 和 MSD。不得将未收敛、无法拟合或缺失的结果改成零。自然语言判断另见 [ADK 试用题](../../examples/google-adk/README.md)。
