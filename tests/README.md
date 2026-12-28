# 如何选择测试

在仓库根目录运行 `python -m pytest -q tests/test_analysis.py` 即可单独验证数值工具。要检查全部本地用例，运行 `python -m pytest -q`。部分集成用例需要先生成本机记录。

| 文件或目录 | 用途 |
| --- | --- |
| [`test_contract.py`](test_contract.py) | 核对 MCP 协商、工具契约、结构化响应、资源限制与隔离验证服务。 |
| [`test_science.py`](test_science.py) | 检查结构格式、占位、客体处理、层间堆积、参考结构与科学负例。 |
| [`test_adsorption.py`](test_adsorption.py) | 使用受控输入检查吸附计划、提交确认、并发状态、失败处理和结果解析。 |
| [`test_tasks.py`](test_tasks.py) | 核对模型文件、混合选择性方向、热量符号、扩散拟合与不可用情形。 |
| [`test_recommendations.py`](test_recommendations.py) | 验证推荐只读、材料证据和相互冲突的参数。 |
| [`test_analysis.py`](test_analysis.py) | 验证数值工具、配对评分和真实 stdio 重放。 |
| [`test_grounding.py`](test_grounding.py) | 验证题面绑定、字段提取、错误转述、交付记录及 DeepSeek 单次调用。 |
| [`budget.json`](budget.json) | 定义工具列表大小和 ADK 声明的 token 警戒值，与 API 费用无关。 |
| [`fixtures/`](fixtures/README.md) | 查找协议样例、反例和上游 Schema。 |
| [`integrate_test/`](integrate_test/README.md) | 查看外部程序、真实结构验证和显式确认模拟的运行条件。 |
