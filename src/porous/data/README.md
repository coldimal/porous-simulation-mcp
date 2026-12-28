# Models and evidence · 模型参数与推荐依据

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Match the framework and molecule definitions in the manifest. Verify site types, charges and interactions again before transferring parameters between frameworks.

The base fields stay unchanged. For IRMOF-1 and Cu-BTC, `catalog` lists compatible definitions and SHA-256 checksums. Only requested guest sites are added. The [RASPA3 N₂ model](https://github.com/iRASPA/RASPA3/tree/v3.0.28/examples/basic/12_mc_henry_coefficient_of_co2_n2_methane_in_mfi) includes a massless positive center. H₂ uses the classical single-site [MGS parameters](https://www.hydrogen.energy.gov/docs/hydrogenprogramlibraries/pdfs/review16/st122_siegel_2016_o.pdf#page=9) and [CoolProp critical constants](https://coolprop.org/fluid_properties/fluids/Hydrogen.html). It omits quadrupolar and quantum effects. Treat transfer to new hosts, strong binding sites, cryogenic conditions and high pressures as exploratory.

The 12 Å cutoff and sampling templates are starting points. Check convergence against larger cutoffs, longer runs and independent seeds. Each perpendicular cell width must span at least twice the cutoff. Geometric radii and the He Widom Lennard-Jones diameter serve different purposes.

## 中文

选择模型时先在清单中核对框架和配套分子。跨框架复用时需重新验证位点类型、电荷与相互作用参数。

IRMOF-1 与 Cu-BTC 仅在请求相应气体时加载新位点。N₂ 来自 RASPA3 的 MFI 算例，含无质量带正电中心。H₂ 用经典单中心 MGS 参数和 CoolProp 临界常数，未包含四极矩及量子修正。文献来源见上方链接。低温、高压、强吸附位点或更换框架时需独立验证。

`catalog` 公布模型校验值、探针和起始模板。默认 12 Å 截断需做敏感性检查，各垂直盒宽至少为截断半径的两倍。用更长采样和独立种子判断收敛。几何探针半径与 He 的 Lennard-Jones 直径用途不同。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`guest_sites.json`](guest_sites.json) | Provide guest atom types, self interactions, references and transfer limits. |
| [`molecules/H2.json`](molecules/H2.json) | Define the rigid single-site hydrogen molecule and its EOS inputs. |
| [`molecules/N2.json`](molecules/N2.json) | Define the neutral three-site nitrogen molecule and its EOS inputs. |
| [`manifest.json`](manifest.json) | Map each RASPA3 example to its sources, units, mixing rule, file paths and checksums. |
| [`recommendations.json`](recommendations.json) | Link structure versions to scientific evidence, parameter choices and applicability warnings. |
| [`LICENSE.md`](LICENSE.md) | Preserve attribution and licensing for bundled RASPA3 data. |
| [`forcefields/Cu-BTC/force_field.json`](forcefields/Cu-BTC/force_field.json) | Define interactions for the Cu-BTC CO₂ example. |
| [`forcefields/IRMOF-1/force_field.json`](forcefields/IRMOF-1/force_field.json) | Define interactions for the IRMOF-1 mixture. |
| [`molecules/CO2.json`](molecules/CO2.json) | Share the identical CO₂ site model across Cu-BTC and IRMOF-1. |
| [`molecules/methane.json`](molecules/methane.json) | Supply methane sites for the IRMOF-1 mixture. |
