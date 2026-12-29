# PorousBench 1.0

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Run `python -m benchmark.multiengine` for 12 independent prompts or append a predictions JSONL path to score them. Use one flat row per ID with the six fields shown in `expected`. Supply the software step sequence without shared tools. Scores count exact structured matches by dimension with unit conversion for supported conditions. Missing rows score zero. Keep these controls separate from v2 and live model scores.

A compact, open benchmark for numerical postprocessing and method selection in metal–organic framework (MOF) and covalent organic framework (COF) research. An item provides the numbers needed to solve it. The same system instruction and problem are used with and without MCP access. The [results report](RESULTS.md) includes regressions and an independent set of diagnostic prompts.

### Direct scientific results

See [labelled input binding and result verification](grounded/README.md) for new paired DeepSeek Flash runs. This is a separate, more constrained workflow. Its end-to-end scores include deterministic extraction of measurements and the selected output field.

### Reproduce without an account

Run from the distribution root with Python 3.12+. The scorer requires only the standard library. No package installation, model API, simulation engine or network is needed.

```bash
sha256sum -c benchmark/results/frozen.sha256
sha256sum -c benchmark/followup/frozen.sha256
python -m benchmark.reference
python -m benchmark.score
python -m benchmark.score benchmark/followup/predictions.jsonl
```

The primary metric is `groups.test`, the number correct on 32 fixed problems. The eight development items are reported separately. The 12 follow-up items are diagnostics. Do not pool them. The [historical L3 archive](engineering/README.md) measures engine repeatability in a different experiment.

### Evaluate another model

```bash
mkdir -p local-results
python -m benchmark.submission --split dev --export > local-results/dev.jsonl
python -m benchmark.submission --split test --export > local-results/test.jsonl
# After inference, using a file with exactly one prediction per test ID
python -m benchmark.submission --split test --grade local-results/answers.jsonl
```

Feed only `prompt` to the candidate with the exact `SYSTEM` instruction in [run.py](run.py). Store the returned answer with the matching ID. File format is UTF-8 JSON Lines with keys `id` and `answer`. A format example with a dummy prediction is `{"id":"P02","answer":0.0}`. Arrays of integers and string labels are also accepted where requested. Record invalid answers as null. Missing, duplicate or additional IDs invalidate the submission. Report the model, date, system prompt, tools and schema hashes, trial count, token limits, inference cost and any interventions. Do not tune on the reported test items.

### Optional live paired run

The live client uses Linux or WSL, a separate stdio server, a temporary workspace and the DeepSeek API. Install the repository, set `DEEPSEEK_API_KEY` in your shell or secret manager and review [provider.py](provider.py). These commands incur charges. Never put keys in a submission.

```bash
python -m pip install '.[benchmark]'
mkdir -p local-results
python -m benchmark.run --suite main --output local-results/main.jsonl --cny 2
python -m benchmark.score local-results/main.jsonl
python -m benchmark.run --suite followup --output local-results/followup.jsonl --cny 2
python -m benchmark.score local-results/followup.jsonl
```

`main` reproduces the original five tool definitions via [tools.json](data/tools.json). Its compatibility adapter maps the original implicit first/second ratio to explicit A/B and removes the later sign reminder. `current` uses the same main questions with the installed tool schemas. Identify any such rerun as post-development. `followup` uses new questions with the revised schemas. The adapter has no answer lookup. Only the recommendation goal is exposed to the model, and returned recommendations are projected to step names. No jobs can be submitted through this client.

Each output has a separate locked `.ledger` file. The example limit is per output, based on 2 CNY per million input tokens and 8 per million output tokens, treating cache hits as misses. Check provider rates before rerunning. The script reserves a conservative amount before each request and stops on a pending charge. Retain both files to resume completed pairs. A provider-side model alias can change and live reruns can differ.

### Dataset card

| Task | Dev | Test | Reference and output |
| --- | ---: | ---: | --- |
| Unit-cell volume | 2 | 2 | Triclinic volume in Å³ |
| Geometric Bragg angle | 1 | 5 | First-order 2θ in degrees, no intensity or extinction filtering |
| Supercell repeats | 0 | 4 | Minimum axis repeats from perpendicular heights |
| Equilibrium selectivity | 1 | 5 | Absolute molar uptake ratio divided by gas mole-fraction ratio |
| Zero-coverage heat | 1 | 5 | Two-point pressure-based Henry estimate, kJ/mol |
| Self-diffusion | 1 | 5 | Three-dimensional Einstein slope, m²/s, or an unresolved estimate |
| Method selection | 2 | 6 | Exact primary calculation label |
| **Total** | **8** | **32** | **18 MOF and 22 COF items overall** |

[Questions](data/questions.jsonl) include ID, split, family, task, source, inputs, prompt and output unit. [Keys](data/answers.jsonl) are separate. [Independent reference code](reference.py) uses analytical geometry and standard-library regression, without importing the server. Method labels were assigned by task definition. Each correct answer earns one point. Finite numbers use `math.isclose` with relative tolerance 0.001 and zero absolute tolerance. Exact arrays and labels include `unavailable` where specified. Extra fields, booleans and strings representing numbers receive no credit in model responses.

For heat, evaluate R times the log ratio of cold to hot Henry coefficients divided by the difference of inverse temperatures. Preserve the sign. Reject unresolved intervals. For diffusion retain at least eight lags with at least 30 time origins each. Fit total MSD with a free intercept, divide the slope by six and convert Å²/ps to m²/s. The log-slope, fit and endpoint checks in each prompt are operational screening criteria. They do not establish convergence or agreement with experiment.

### Origins, limitations and reuse

- Ten problems use [six public unit cells with versioned links and checksums](data/cells.json) from [CURATED-COFs](https://doi.org/10.1021/acscentsci.9b00619) and [MOFid](https://github.com/snurr-group/mofid). Only scalar lattice parameters enter the questions.
- Eight use IRMOF-1 RASPA3 3.0.28 simulation outputs. P15–P17 use L322–L324 at seed 12346. P21–P22 use the cold/hot points of the first L327–L328 seed group. P27–P29 use L329 replicas 12345–12347, with MSD rounded to six decimal places. See [numerical extract](engineering/values.csv). These values describe simulations, not experimental measurements.
- Fourteen are constructed numerical cases and eight are method scenarios. The twelve additional diagnostic cases are synthetic. A family tag on a constructed case supplies context only. Real COF data in this suite cover cell geometry. No claim about COF adsorption prediction follows.
- Development and test splits are by question, with shared structures and templates. Public sources may occur in model pretraining. Test labels are open for audit. This suite cannot establish blind generalization, autonomous simulation ability, or scientific validity of a force field. No private transfer-learning data were used.

See [license and attribution](LICENSE.md) and [citation metadata](CITATION.cff).

### Open questions

In a separate exploratory run, DeepSeek Flash passed 10/14 self-contained questions both without tools and with access to eight read-only operations. On two questions requiring local files the scores were 0/2 and 1/2. There was one attempt per condition. Preliminary grading checked the result, judgment and consistency. Only aggregate scores are available.

## 中文

运行 `python -m benchmark.multiengine` 导出 12 道独立题目，追加预测 JSONL 文件路径即可评分。每行包含 id 和 expected 中的六项同名字段。工作流只列软件专用步骤。分维度统计结构化字段匹配，支持部分单位换算，缺题计零。该组测试与 v2 及真实模型成绩分开。

PorousBench 1.0 用于评估 MOF 和 COF 研究中的数值后处理与方法选择。每道题都提供作答所需的数据。原始配对实验的两组使用同一系统指令和题面。[结果报告](RESULTS.md) 保留退步题和独立诊断题。

### 直接读取科学结果

[参数绑定复测](grounded/README.md) 另行评估受约束的流程。端到端分数包含程序提取测量值和读取指定字段的贡献，不能与自由选工具的成绩混用。

### 无账号复现

在仓库或独立包根目录使用 Python 3.12+。离线评分只需标准库，无需安装服务、连接网络或调用模型和模拟引擎。

```bash
sha256sum -c benchmark/results/frozen.sha256
sha256sum -c benchmark/followup/frozen.sha256
python -m benchmark.reference
python -m benchmark.score
python -m benchmark.score benchmark/followup/predictions.jsonl
```

主指标 `groups.test` 统计 32 道固定测试题。8 道开发题与 12 道诊断题分别报告。[L3 引擎复算](engineering/README.md) 另行检查计算的可重复性。

### 评测其他模型

```bash
mkdir -p local-results
python -m benchmark.submission --split dev --export > local-results/dev.jsonl
python -m benchmark.submission --split test --export > local-results/test.jsonl
# 完成推理后，每个测试题号只提交一个答案
python -m benchmark.submission --split test --grade local-results/answers.jsonl
```

只把 `prompt` 和 [固定的系统指令](run.py) 交给模型。按题号保存 UTF-8 JSON Lines，每行含 `id` 和 `answer`，格式示意为 `{"id":"P02","answer":0.0}`。按要求可交整数数组或字符串标签。无效回答写为 `null`，题号缺失、重复或多余会导致提交无效。报告模型、日期、系统指令、工具与接口哈希、次数、token 上限、费用和干预。请勿在计分题上调参。

### 可选在线配对

在 Linux 或 WSL 中安装项目，通过环境变量或密钥管理器配置 `DEEPSEEK_API_KEY`，运行前检查[请求策略](provider.py)。客户端创建临时工作区和独立 stdio 服务。以下命令会产生 API 费用。不要把密钥放进提交文件。

```bash
python -m pip install '.[benchmark]'
mkdir -p local-results
python -m benchmark.run --suite main --output local-results/main.jsonl --cny 2
python -m benchmark.score local-results/main.jsonl
python -m benchmark.run --suite followup --output local-results/followup.jsonl --cny 2
python -m benchmark.score local-results/followup.jsonl
```

`main` 使用[原版五项工具](data/tools.json)，将隐含的前后组分比映射成明确的 A/B，去掉后加的符号提示。`current` 用当前接口重跑主集，应标为开发后复测。`followup` 用修订接口评测新题。适配器不查答案，推荐工具仅接收目标，结果只保留步骤名，不能提交作业。

每份输出有独立的加锁 `.ledger` 账本。脚本按每百万输入和输出 token 分别 2 和 8 元估算，缓存命中也按未命中计。运行前核实实际费率。每次请求先预留预算，遇到待核账记录即停止。保留输出和账本以便续跑。供应商可能更新模型别名指向的版本。

### 数据与评分

| 任务 | 开发 | 测试 | 参考值 |
| --- | ---: | ---: | --- |
| 晶胞体积 | 2 | 2 | 三斜晶胞体积，Å³ |
| Bragg 角 | 1 | 5 | 一级 2θ，单位度，不判断强度或消光 |
| 超胞倍数 | 0 | 4 | 按垂直高度求各轴最小整数倍数 |
| 平衡选择性 | 1 | 5 | 绝对摩尔吸附量比除以气相分数比 |
| 零覆盖吸附热 | 1 | 5 | 两点压力型 Henry 系数估计，kJ/mol |
| 自扩散 | 1 | 5 | 三维 Einstein 关系，m²/s，或明确无法估计 |
| 方法选择 | 2 | 6 | 精确匹配主计算标签 |
| 合计 | 8 | 32 | 共 18 道 MOF 和 22 道 COF 题 |

[题面](data/questions.jsonl) 包含编号、划分、材料类别、任务、来源、输入、问题和输出单位，与[答案](data/answers.jsonl)分开。[独立参考计算](reference.py) 用解析几何和标准库回归，不导入服务。方法题按任务定义赋标签。每题一分，有限数值按 `math.isclose` 比较，相对容差 0.001，绝对容差 0。数组与标签必须精确匹配，包括指定的 `unavailable`。额外字段、布尔值和以字符串表示的数字均不得分。

吸附热取 R 乘冷热 Henry 系数比的自然对数，除以冷热逆温差，保留正负号。区间无法分辨时拒绝估计。自扩散至少保留 8 个延迟时间，每个至少 30 个时间原点。对总 MSD 作带截距拟合，斜率除以 6 后从 Å²/ps 换至 m²/s。对数斜率、拟合和端点检查仅用于筛查，不能证明收敛或与实验一致。

### 来源与限制

- 10 道题使用来自 [CURATED-COFs](https://doi.org/10.1021/acscentsci.9b00619) 和 [MOFid](https://github.com/snurr-group/mofid) 的[六个公开晶胞](data/cells.json)，只取晶格参数。
- 8 道题源于 IRMOF-1 的 RASPA3 3.0.28 模拟。P15–P17 对应 L322–L324 的种子 12346，P21–P22 对应 L327–L328 第一组的冷热两点，P27–P29 对应 L329 的 12345–12347，MSD 保留六位小数。[抽取结果](engineering/values.csv) 属于模拟值。
- 另有 14 道构造数值题、8 道方法题和 12 道合成诊断题。构造题的材料类别仅用于提供背景。真实 COF 数据只覆盖晶胞几何。
- 按问题划分开发与测试集，两者共享结构和模板。公开来源可能进入预训练，测试标签公开可查。不能据此推断盲测泛化、自主模拟能力或力场准确性。未使用私人迁移学习数据。

[授权](LICENSE.md) · [引用](CITATION.cff)

### 开放题

单独的探索性测试中，DeepSeek Flash 在 14 道题面充分的题上，无工具组与开放 8 个只读工具组均通过 10 题。需要本地文件的两题分别通过 0 题和 1 题。每种条件各尝试一次，按结果、判断和表述一致性初评，仅提供汇总成绩。

## File guide

### Datasets and results

| File or directory | Purpose |
| --- | --- |
| [`data/`](data/README.md) | Find the main prompts, answer keys, source cells and original tool definitions. |
| [`results/`](results/README.md) | Inspect the original paired predictions, aggregate scores and checksums. |
| [`followup/`](followup/README.md) | Diagnose selectivity direction and heat signs on 12 separate questions. |
| [`grounded/`](grounded/README.md) | Compare the routing pilot with direct delivery of verified MCP fields. |
| [`engineering/`](engineering/README.md) | Inspect the separate comparison of engine runs and direct recalculations. |
| [`RESULTS.md`](RESULTS.md) | Review the original paired results, regressions, statistical conditions and costs. |

### Evaluation and replay

| File or directory | Purpose |
| --- | --- |
| [`run.py`](run.py) | Run the baseline and tool-assisted arms in a fixed order over local stdio. |
| [`ground.py`](ground.py) | Bind labelled inputs, ask DeepSeek to choose an operation and return its MCP field for one question or a full suite. |
| [`provider.py`](provider.py) | Filter outgoing requests, reserve the estimated API cost and record token usage. |
| [`reference.py`](reference.py) | Calculate independent reference values and assign method labels using the standard library. |
| [`score.py`](score.py) | Validate answer types and IDs, then compute paired scores by split and task. |
| [`compare.py`](compare.py) | Compare accuracy and cost across two complete paired runs of the same model. |
| [`audit.py`](audit.py) | Replay tool calls offline and check arguments, responses and final answers. |
| [`verify_ground.py`](verify_ground.py) | Reconstruct routing choices and check input bindings, baseline hashes and delivered fields. |
| [`submission.py`](submission.py) | Export prompts for a split or score a set of predictions from another model. |
| [`__init__.py`](__init__.py) | Expose the benchmark commands through `python -m benchmark.<module>`. |
| [`CITATION.cff`](CITATION.cff) | Provide the benchmark version and authorship for citation. |
| [`LICENSE.md`](LICENSE.md) | Define the attribution and reuse terms for original tasks, labels and records. |

### Multi-engine extension

| File | Purpose |
| --- | --- |
| [`multiengine.jsonl`](multiengine.jsonl) | Define twelve independent MOF and COF tasks with structured six-axis targets. |
| [`multiengine.py`](multiengine.py) | Export prompts or score structured predictions without a provider. |
