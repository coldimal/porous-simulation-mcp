# Distribution and third-party material

| Scope | Terms and provenance |
| --- | --- |
| Original software and software documentation | [MIT](LICENSE) |
| Original PorousBench questions, v2 planning scenarios, annotations and keys | [CC BY 4.0 and scope](benchmark/LICENSE.md) |
| H₂ model parameters and critical constants | [DOE project review, slide 9](https://www.hydrogen.energy.gov/docs/hydrogenprogramlibraries/pdfs/review16/st122_siegel_2016_o.pdf#page=9) and [CoolProp hydrogen data](https://coolprop.org/fluid_properties/fluids/Hydrogen.html) |
| RASPA3 simulation inputs, framework CIFs, force fields and molecule definitions | [RASPA3 MIT](src/porous/data/LICENSE.md) and [versioned sources](src/porous/data/manifest.json) |
| Reference structures | [Provenance](references/README.md), [MOFid GPL v2](references/MOFid-LICENSE.txt), [CURATED-COFs MIT](references/CURATED-COFs-LICENSE.txt) |
| MCP protocol schema for testing | [Upstream notice](tests/fixtures/MCP-LICENSE) and [version](tests/integrate_test/README.md) |

Original code licensing does not replace file-specific terms. The two example
CIFs are unchanged, separate input files. The wheel contains the packaged
RASPA model definitions and their license, but no CIF files or simulation
executables. Install optional third-party programs separately under their
own terms. No private API keys, vendor accounts or external executables are
required for offline scoring.
