# DeepSeek Flash · Paired results · 配对复测

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

The pilot preserves failed attempts. The revised run reuses the same plain answers. Report the main split and follow-up separately.

| Split | No tools | Direct MCP field |
| --- | ---: | ---: |
| Main test | 15/32 | 32/32 |
| Development | 3/8 | 8/8 |
| Follow-up | 3/12 | 12/12 |

The initial pilot used conflicting routing and answer instructions. Only 3 of 52 assisted attempts selected an operation. The pilot records include these failures and the 52 fresh baseline answers. The revised run repeated the assisted arm on all 52 prompts, with a separate selection instruction and no model transcription. The verifier checks the reused baseline by hash. Temperature was zero, thinking disabled, 1,800 output tokens maximum. Each numerical prompt has one compatible operation plus clarification. Scores measure constrained postprocessing on known examples.

### Offline verification

Start from the repository or standalone archive root, using Python 3.12 on Linux or WSL. Scoring reads only the distributed records and uses the standard library. The stricter replay also starts the local stdio server and requires the installed project. No API calls or simulation engines are used during replay.

```bash
python -m pip install .
for suite in main followup; do
  python -m benchmark.score benchmark/grounded/deepseek-$suite.jsonl
  python -m benchmark.verify_ground benchmark/grounded/deepseek-$suite.jsonl --baseline-source benchmark/grounded/pilot-$suite.jsonl
done
```

### Interactive use

Install `python -m pip install '.[benchmark]'` and configure `DEEPSEEK_API_KEY` outside the repository. A live call sends the prompt and operation menu to the provider and may incur charges. Check the current tariff before setting an estimated cumulative cap. The example should return 729 Å³.

```bash
python -m benchmark.ground --ask 'Cubic cell edge 9 Å. Compute cell volume.' --cny 1
```

This interface accepts labelled measurements with explicit units. It does not read arbitrary CIFs or run adsorption jobs. Give one target per question. Examples of supported input shapes follow.

| Target | Required measurements |
| --- | --- |
| Volume, plane spacing, first-order Bragg position, axis repeats | Cubic edge in Å or `cell lengths (Å) [a,b,c] angles (degrees) [alpha,beta,gamma]`. Supply `hkl` and wavelength in Å for 2θ or a cutoff in Å for repeats. |
| Binary selectivity | Input species order, gas mole fractions, absolute loading and interval half widths in mmol/g, explicit numerator/denominator |
| Zero-coverage heat | Temperatures in K, pressure-based Henry coefficients and equal-unit half widths. The supplied values are reordered together by temperature. |
| Diffusion | Total MSD in Å², corresponding lags in ps and time-origin counts, already restricted to the intended fit window |
| Workflow | Ask to choose or recommend a calculation method. Inspect the suggested steps before accepting the scientific recommendation. |

The parser covers a limited set of English and Chinese labels. Unknown units, mixed targets or missing inputs can require review. The grammar cannot determine whether the data belong to the right material, whether the physics is suitable, or whether every natural-language qualifier was captured. Verify the echoed inputs. The benchmark reports numeric postprocessing and method choices only.

### Repeat live trials

The separate DeepSeek option requires `python -m pip install '.[benchmark]'`, an environment variable `DEEPSEEK_API_KEY` and a new spending allowance. It makes paid requests. Create `local-results` first. An example for a new independent run is `python -m benchmark.ground --provider deepseek --suite main --output local-results/deepseek-main.jsonl --cny 1`. The cap is per output and estimates cost at the configured uncached rates. Keep the ledger for resumption. No live model inference runs in CI.

#### Validation boundary

The input adapter in `src/porous/grounding.py` has no task IDs, lookups or reference answers. It reads the public prompt, detects explicitly labelled arrays, units and the requested quantity, and constructs read-only candidates. On **all 44 numerical prompts**, the grammar narrows selection to **one compatible operation plus clarification**. The agent therefore has a much easier routing task than in the original five-tool experiment. On the eight method prompts, it selects among ten research goals or asks for clarification. The host reads the final step of `recommend_workflow`. A wrong goal can still lead to a perfectly copied, incorrect method.

The client sends only the chosen operation's local arguments to MCP. A missing observation is never replaced by a prediction. A valid `unavailable` decision remains distinct from an invalid input or an abstention. DeepSeek's direct profile omits this transcription request entirely. The standard `answer_text` is therefore null for those assisted records. `delivered_text` contains the structured result. Draft scores are unavailable in direct mode.

The offline verifier reconstructs the offered menu and request hashes, compares each numerical argument against the structured inputs held out from the agent, replays each MCP call and checks the delivered value, unit and field. Only then are outcomes compared against independent keys. Review the raw files for abstentions, incorrect method selection and corrections. These are regression measurements after inspecting earlier failures on the same public questions. They do not estimate performance on unseen free-form scientific problems.

## 中文

| 划分 | 无工具 | 直接读取 MCP 字段 |
| --- | ---: | ---: |
| 主测试 | 15/32 | 32/32 |
| 开发 | 3/8 | 8/8 |
| 专项诊断 | 3/12 | 12/12 |

初试中路由与回答指令冲突，工具组只有 3/52 次选中了操作。保留全部失败及新测的 52 份无工具回答。修订版重跑全部 52 道工具组问题，单独请求选择操作，随后直接读取本地结果。复用的基线用哈希核对。温度 0，关闭思考，最多生成 1,800 tokens。成绩仅代表已知题目上的受约束后处理。

### 离线核验

从仓库或独立包根目录运行，使用 Linux 或 WSL 和 Python 3.12。评分只需标准库。严格核验需要安装项目并启动本地 stdio 服务。重放无需 API 或外部模拟引擎。

```bash
python -m pip install .
for suite in main followup; do
  python -m benchmark.score benchmark/grounded/deepseek-$suite.jsonl
  python -m benchmark.verify_ground benchmark/grounded/deepseek-$suite.jsonl --baseline-source benchmark/grounded/pilot-$suite.jsonl
done
```

### 单题使用

安装 `python -m pip install '.[benchmark]'`，在仓库外配置 `DEEPSEEK_API_KEY`。在线请求会把题面和操作菜单发送给供应商，可能产生费用。请先核对费率和累计估算上限。下例预期返回 729 Å³。

```bash
python -m benchmark.ground --ask 'Cubic cell edge 9 Å. Compute cell volume.' --cny 1
```

每次只问一个目标，明确标签和单位。此接口不读取任意 CIF，也不提交吸附作业。

| 目标 | 输入要求 |
| --- | --- |
| 体积、晶面间距、一级 Bragg 角、扩胞 | 立方晶胞边长 Å 或三边与三角。求 2θ 需晶面指数和波长 Å，扩胞需截断半径 Å |
| 二元选择性 | 组分顺序、气相摩尔分数、绝对吸附量及区间半宽 mmol/g、分子和分母 |
| 零覆盖吸附热 | 温度 K、压力型 Henry 系数和同单位半宽，按温度整体排序 |
| 自扩散 | 拟合区间内的总 MSD Å²、延迟时间 ps 和各点的时间原点数 |
| 工作流 | 提出方法选择问题，使用前核实建议步骤 |

解析器只支持部分中英文标签。单位不明、多目标或输入缺失时可能要求人工复核。请核对回显的参数、材料归属、物理适用性和限定条件。

### 在线复测

安装上述依赖并设置密钥，先创建 `local-results`。独立付费复测可用 `python -m benchmark.ground --provider deepseek --suite main --output local-results/deepseek-main.jsonl --cny 1`。每份输出按未命中缓存的配置费率单独估算上限。续跑请保留账本。CI 不调用在线模型。

### 验证范围

输入适配器不读题号、答案或查找表。44 道数值题都有一个兼容操作和澄清选项，比原来的五工具选择容易。8 道方法题从十种科研目标中选择或要求澄清，客户端读取 `recommend_workflow` 的最后一步。目标选错时，即便字段转述准确也会给出错误方法。

只向 MCP 传入所选操作的参数。缺失结果不会用预测值补齐。科学上无法给值的 `unavailable` 与无效输入、放弃作答分开记录。直接模式不要求模型二次转述，`answer_text` 为空，`delivered_text` 保存结构化结果，没有草稿成绩。

离线核验重建选项和请求哈希，将各参数与模型未见的结构化输入核对，重放调用并检查数值、单位与字段，最后才与独立答案比较。这是看过同一批公开问题的早期错误之后做的回归检查，不能代表新开放任务的表现。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`deepseek-main.jsonl`](deepseek-main.jsonl) | Record the revised main-suite choices, delivered fields and baseline provenance. |
| [`deepseek-main.json`](deepseek-main.json) | Summarize main-suite scores, argument checks and replays. |
| [`deepseek-followup.jsonl`](deepseek-followup.jsonl) | Record revised diagnostic calls and delivered fields. |
| [`deepseek-followup.json`](deepseek-followup.json) | Summarize diagnostic argument checks and scores. |
| [`pilot-main.jsonl`](pilot-main.jsonl) | Keep the pilot attempts and original plain answers for main-suite baseline verification. |
| [`pilot-main.json`](pilot-main.json) | Count main pilot abstentions, transcription mismatches and scores. |
| [`pilot-followup.jsonl`](pilot-followup.jsonl) | Supply diagnostic pilot attempts and baseline answers for hash verification. |
| [`pilot-followup.json`](pilot-followup.json) | Summarize diagnostic pilot abstentions and scores by group. |
