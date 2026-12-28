# Reference structures · 示例结构

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Use these files for structure checks. The [planning tasks](../benchmark/v2/data/README.md) use hypothetical materials.

The two original CIFs were retrieved on 2026-12-20. Only the material class is visible in each filename. The server receives the structure and class hint without reference labels. No solvents, occupancies or coordinates were edited. Initial checks found no isolated components or disorder, but neither file contains complete explicit charges.

| Sample | Source | Original SHA-256 |
| --- | --- | --- |
| [mof.cif](mof.cif) | MOFid v1.1.0 [P1-IRMOF-1](https://github.com/snurr-group/mofid/blob/f94d0f96a1a3ff2e7b278b58c76d5a39b3e43806/Resources/TestCIFs/P1-IRMOF-1.cif), byte-identical to the local build source | `2181500ed093c4ae507b359fb464c63ac42c5c601fe62eba1201f27baa08ff00` |
| [cof.cif](cof.cif) | CURATED-COFs [05001N2](https://github.com/danieleongari/CURATED-COFs/blob/fddfde12e43787755e99be9238058fba475ca048/cifs/05001N2.cif), [catalog](https://github.com/danieleongari/CURATED-COFs/blob/fddfde12e43787755e99be9238058fba475ca048/cof-frameworks.csv) entry for COF-5 | `09413dae70e1afbfea561cd68ca95e05bca403bd2e58affa3d2005573e2e7cce` |

### Cross-checks

- Look up `P1-IRMOF-1` in the [upstream record](https://github.com/snurr-group/mofid/blob/f94d0f96a1a3ff2e7b278b58c76d5a39b3e43806/Resources/known_mof_info.json). Compare the fragments and topology before the semicolon in MOFid. The suffix depends on the input name. The MOFkey regression value came from the first local run.
- For COF-5, see [section 9.3](https://www.pablo.araujo.ec/wp-content/uploads/2025/10/Cap-9.-Reticular-Design-of-Covalent-Organic-Frameworks.pdf#page=5) for hcb topology and eclipsed layers. Here the fractional z coordinates are 0.25 and 0.75. With c = 6.92040 Å the separation is 3.46020 Å. The AA assignment applies to this cell alone. Experimental spacing may differ.
- The [database paper](https://doi.org/10.1021/acscentsci.9b00619) describes the structural source. No experimental uptake labels were imported. Retain [GPL v2](MOFid-LICENSE.txt) and [MIT](CURATED-COFs-LICENSE.txt) notices and verify permissions before redistribution.
- Hash original bytes for source integrity. Deduplication uses the format name, a newline and trimmed text after BOM removal and CRLF normalization. The calculation CIF has its own input hash.

## 中文

本目录的 CIF 用于结构核验。[规划题](../benchmark/v2/data/README.md#中文) 使用假设材料。

2026-12-20 取得。文件名只标记材料大类。运行时传入 CIF 和类别提示，标识、拓扑、层间距及核对值均留在服务外。文件逐字节保留，未删溶剂、挑占位或做几何优化。两例核查均未报告游离组分或无序，均缺少完整显式电荷。

两份样本的原始哈希见上方来源表。MOF 来自 MOFid v1.1.0 的 P1-IRMOF-1，与本机构建源逐字节相同。COF 来自 CURATED-COFs 的 05001N2，对应 COF-5。

### 如何核对

- MOF 的 [上游记录](https://github.com/snurr-group/mofid/blob/f94d0f96a1a3ff2e7b278b58c76d5a39b3e43806/Resources/known_mof_info.json) 按 `P1-IRMOF-1` 查找。比较 MOFid 分号前的片段和拓扑，分号后随输入文件名变化。MOFkey 的固定值来自本地初跑，用作回归检查。
- COF-5 的层内 hcb 与重叠排列依据见 [Reticular Design of Covalent Organic Frameworks 第 9.3 节](https://www.pablo.araujo.ec/wp-content/uploads/2025/10/Cap-9.-Reticular-Design-of-Covalent-Organic-Frameworks.pdf#page=5)。在此模型中，层的分数坐标 z 分别为 0.25 和 0.75，c 为 6.92040 Å，独立几何核对值为 3.46020 Å。仅对这个晶胞判定 AA。文献层距、真实样品和这份建模坐标不能直接混用。
- [数据库论文](https://doi.org/10.1021/acscentsci.9b00619) 说明 CURATED-COFs 的来源。这里使用结构数据，未引入实测吸附标签。两个仓库的许可证分别随附 [GPL v2](MOFid-LICENSE.txt) 与 [MIT](CURATED-COFs-LICENSE.txt)。再分发前应核对各来源授权并保留署名及许可文本。
- 去重依据为格式名、换行符与去 UTF-8 BOM、统一 CRLF 后去首尾空白的文本。由此得到的结构哈希与原始文件哈希用途不同。规范化后的计算 CIF 另有输入哈希。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`mof.cif`](mof.cif) | Use the original P1-IRMOF-1 structure to check registration, geometry and MOF identification. |
| [`cof.cif`](cof.cif) | Use the original COF-5 structure to check layer topology, stacking and interlayer distance. |
| [`MOFid-LICENSE.txt`](MOFid-LICENSE.txt) | Retain the GPL v2 license distributed with the MOFid structure. |
| [`CURATED-COFs-LICENSE.txt`](CURATED-COFs-LICENSE.txt) | Retain the MIT license distributed with the CURATED-COFs structure. |
