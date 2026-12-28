# Integration checks · 集成验证

[English](#english) · [中文](#中文)

## English

From the project root in WSL, run `bash scripts/verify.sh` after installing dependencies. It creates a fresh output directory and checks the isolated service, real structures and ADK. Plain pytest skips tests that depend on those records.

The [schema](../fixtures/mcp-schema.json) comes from [MCP 2026-07-28](https://github.com/modelcontextprotocol/modelcontextprotocol/tree/main/schema/2026-07-28) with its [license](../fixtures/MCP-LICENSE). Values in the examples are illustrative.

[Adsorption tests](../test_adsorption.py) check errors, approvals, concurrency, prerequisites, parsing and limits with a controlled executor. Standard verification launches no adsorption jobs. The separate [ADK example](../../examples/google-adk/README.md) requires `--confirm-example` for real runs. Git ignores `evidence/`.

### Opt-in engine verification

Install RASPA3 3.0.28, Zeo++, Open Babel EQeq and Matplotlib. The first command explicitly authorizes fixed CPU checks including two MD trajectories of 150,000 steps each. Pass the printed directory to the second command. Agent jobs still require separate approval.

```bash
python tests/integrate_test/verify_simulations.py --confirm-examples
python tests/integrate_test/check_simulations.py evidence/simulation-YYYYMMDD-HHMMSS
```

The run uses Cu-BTC and IRMOF-1 from RASPA3 and the bundled COF. Unique row labels and EQeq charges are applied to a derived COF. UFF and methane sites test the workflow only. No model service is needed. The second command verifies selectivity, Henry coefficients, heat differences, two plots and MSD slopes without new jobs.

Retain failed runs, inspect the reasons and leave unresolved values missing. See [ADK questions](../../examples/google-adk/README.md) for manual review.

## 中文

在已安装依赖的 WSL 项目根目录运行 `bash scripts/verify.sh`。脚本创建独立输出目录，运行隔离服务、真实结构链与 ADK，最后校验本次结果。默认 pytest 跳过依赖这些结果的集成测试。

测试使用的 [MCP Schema](../fixtures/mcp-schema.json) 源于 [MCP 2026-07-28](https://github.com/modelcontextprotocol/modelcontextprotocol/tree/main/schema/2026-07-28)，附带[许可说明](../fixtures/MCP-LICENSE)。其余 JSON 是契约测试输入和反例，数值仅供测试。

[吸附测试](../test_adsorption.py) 使用隔离输入和可控执行器验证错误、确认、并发、依赖、解析与资源上限。运行 `bash scripts/verify.sh` 不会启动真实吸附作业。独立的 [ADK 示例](../../examples/google-adk/README.md) 提供真实 RASPA3 验证，需要显式指定 `--confirm-example`。默认输出目录 `evidence/` 已被 Git 忽略。

### 按需运行模拟

只在已安装 RASPA3 3.0.28、Zeo++、Open Babel EQeq 和 Matplotlib 的本机运行。确认开关授权脚本在新建的 evidence 子目录执行固定的 CPU 软件测试，包含两条各 150000 步的 MD 轨迹。脚本会打印输出目录。不要用该开关代替 Agent 面向用户的作业确认。

```bash
python tests/integrate_test/verify_simulations.py --confirm-examples
python tests/integrate_test/check_simulations.py evidence/simulation-YYYYMMDD-HHMMSS
```

第一条命令从 RASPA3 安装目录取 Cu-BTC 与 IRMOF-1 示例 CIF，并使用项目中的 COF。COF 样本只按原始行号补齐独立标签，再由 EQeq 产生派生版本。测试力场使用 UFF 参数和示例 methane 位点，仅用于流程复验。默认不访问模型服务。第二条命令直接读取同一运行的原始文件，核对组分选择性、Henry 系数和热量差分、两张图的数据及两条自 MSD 的线性斜率。它不会重新提交计算。

真实结果若受采样不足影响，保留该运行记录，先查看失败步骤中的 reason 和 MSD。不得将未收敛、无法拟合或缺失的结果改成零。自然语言判断另见 [ADK 试用题](../../examples/google-adk/README.md)。

## File guide

| File | Purpose |
| --- | --- |
| [`guards.py`](guards.py) | Exercise confirmation, duplicate submission, expiration and reconnection on the isolated service. |
| [`reference_run.py`](reference_run.py) | Copy reference CIFs to a test workspace and record real stdio responses and timings. |
| [`index_run.py`](index_run.py) | Index an existing run, including its environment, results, inputs and hashes. |
| [`verify_simulations.py`](verify_simulations.py) | Run real CPU simulations, including adsorption and MD, after explicit confirmation. |
| [`check_simulations.py`](check_simulations.py) | Check raw engine output and MSD tables without launching the engine again. |
