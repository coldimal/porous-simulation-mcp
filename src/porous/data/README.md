# 模型参数与推荐依据

选择模型时先在清单中核对框架和配套分子。跨框架复用时需重新验证位点类型、电荷与相互作用参数。

| 文件或目录 | 用途 |
| --- | --- |
| [`manifest.json`](manifest.json) | 记录 RASPA3 版本、来源、单位、混合规则、相对路径和文件哈希。 |
| [`recommendations.json`](recommendations.json) | 按结构版本记录证据、建议参数及风险，供只读推荐和计划复核使用。 |
| [`forcefields/`](forcefields/README.md) | 按框架查找原子类型和力场参数。 |
| [`molecules/`](molecules/README.md) | 按框架查找配套的气体分子定义。 |
| [`LICENSE.md`](LICENSE.md) | 随包分发的 RASPA3 参数和分子文件的许可与来源。 |
