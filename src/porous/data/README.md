# Models and evidence · 模型参数与推荐依据

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Match the framework and molecule definitions in the manifest. Verify site types, charges and interactions again before transferring parameters between frameworks.

## 中文

选择模型时先在清单中核对框架和配套分子。跨框架复用时需重新验证位点类型、电荷与相互作用参数。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`manifest.json`](manifest.json) | Map each RASPA3 example to its sources, units, mixing rule, file paths and checksums. |
| [`recommendations.json`](recommendations.json) | Link structure versions to scientific evidence, parameter choices and applicability warnings. |
| [`forcefields/`](forcefields/README.md) | Locate framework atom types and force field parameters. |
| [`molecules/`](molecules/README.md) | Locate gas models by framework and species. |
| [`LICENSE.md`](LICENSE.md) | Preserve attribution and licensing for bundled RASPA3 data. |
