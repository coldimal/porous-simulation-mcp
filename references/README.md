# MOF and COF reference structures

Use [IRMOF-1](mof.cif) and [COF-5](cof.cif) to check structure registration and analysis. The [planning tasks](../benchmark/v2/data/README.md) use hypothetical materials.

The two original CIFs were retrieved on 2026-12-20. Only the material class is visible in each filename. The server receives the structure and class hint without reference labels. No solvents, occupancies or coordinates were edited. Initial checks found no isolated components or disorder, but neither file contains complete explicit charges.

| Sample | Source | Original SHA-256 |
| --- | --- | --- |
| [mof.cif](mof.cif) | MOFid v1.1.0 [P1-IRMOF-1](https://github.com/snurr-group/mofid/blob/f94d0f96a1a3ff2e7b278b58c76d5a39b3e43806/Resources/TestCIFs/P1-IRMOF-1.cif), byte-identical to the local build source | `2181500ed093c4ae507b359fb464c63ac42c5c601fe62eba1201f27baa08ff00` |
| [cof.cif](cof.cif) | CURATED-COFs [05001N2](https://github.com/danieleongari/CURATED-COFs/blob/fddfde12e43787755e99be9238058fba475ca048/cifs/05001N2.cif), [catalog](https://github.com/danieleongari/CURATED-COFs/blob/fddfde12e43787755e99be9238058fba475ca048/cof-frameworks.csv) entry for COF-5 | `09413dae70e1afbfea561cd68ca95e05bca403bd2e58affa3d2005573e2e7cce` |

## Cross-checks

- Look up `P1-IRMOF-1` in the [upstream record](https://github.com/snurr-group/mofid/blob/f94d0f96a1a3ff2e7b278b58c76d5a39b3e43806/Resources/known_mof_info.json). Compare the fragments and topology before the semicolon in MOFid. The suffix depends on the input name. The MOFkey regression value came from the first local run.
- For COF-5, see [section 9.3](https://www.pablo.araujo.ec/wp-content/uploads/2025/10/Cap-9.-Reticular-Design-of-Covalent-Organic-Frameworks.pdf#page=5) for hcb topology and eclipsed layers. Here the fractional z coordinates are 0.25 and 0.75. With c = 6.92040 Å the separation is 3.46020 Å. The AA assignment applies to this cell alone. Experimental spacing may differ.
- The [database paper](https://doi.org/10.1021/acscentsci.9b00619) describes the structural source. No experimental uptake labels were imported. Retain [GPL v2](MOFid-LICENSE.txt) and [MIT](CURATED-COFs-LICENSE.txt) notices and verify permissions before redistribution.
- Hash original bytes for source integrity. Deduplication uses the format name, a newline and trimmed text after BOM removal and CRLF normalization. The calculation CIF has its own input hash.

## File guide

| File or directory | Purpose |
| --- | --- |
| [`mof.cif`](mof.cif) | Use the original P1-IRMOF-1 structure to check registration, geometry and MOF identification. |
| [`cof.cif`](cof.cif) | Use the original COF-5 structure to check layer topology, stacking and interlayer distance. |
| [`MOFid-LICENSE.txt`](MOFid-LICENSE.txt) | Retain the GPL v2 license distributed with the MOFid structure. |
| [`CURATED-COFs-LICENSE.txt`](CURATED-COFs-LICENSE.txt) | Retain the MIT license distributed with the CURATED-COFs structure. |
