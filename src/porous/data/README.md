# Models and evidence

Match the framework and molecule definitions in the manifest. Verify site types, charges and interactions again before transferring parameters between frameworks.

The base fields stay unchanged. For IRMOF-1 and Cu-BTC, `catalog` lists compatible definitions and SHA-256 checksums. Only requested guest sites are added. The [RASPA3 N₂ model](https://github.com/iRASPA/RASPA3/tree/v3.0.28/examples/basic/12_mc_henry_coefficient_of_co2_n2_methane_in_mfi) includes a massless positive center. H₂ uses the classical single-site [MGS parameters](https://www.hydrogen.energy.gov/docs/hydrogenprogramlibraries/pdfs/review16/st122_siegel_2016_o.pdf#page=9) and [CoolProp critical constants](https://coolprop.org/fluid_properties/fluids/Hydrogen.html). It omits quadrupolar and quantum effects. Treat transfer to new hosts, strong binding sites, cryogenic conditions and high pressures as exploratory.

The 12 Å cutoff and sampling templates are starting points. Check convergence against larger cutoffs, longer runs and independent seeds. Each perpendicular cell width must span at least twice the cutoff. Geometric radii and the He Widom Lennard-Jones diameter serve different purposes.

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
