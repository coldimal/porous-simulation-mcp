# 示例结构

2026-12-20 取得。文件名只标记材料大类。运行时传入 CIF 和类别提示，标识、拓扑、层间距及核对值均留在服务外。文件逐字节保留，未删溶剂、挑占位或做几何优化。两例核查均未报告游离组分或无序，均缺少完整显式电荷。

| 本地文件 | 原始记录与依据 | 原文件 SHA-256 |
| --- | --- | --- |
| [mof.cif](mof.cif) | MOFid v1.1.0 的 [P1-IRMOF-1](https://github.com/snurr-group/mofid/blob/f94d0f96a1a3ff2e7b278b58c76d5a39b3e43806/Resources/TestCIFs/P1-IRMOF-1.cif)，与本机构建源逐字节相同 | `2181500ed093c4ae507b359fb464c63ac42c5c601fe62eba1201f27baa08ff00` |
| [cof.cif](cof.cif) | CURATED-COFs 的 [05001N2](https://github.com/danieleongari/CURATED-COFs/blob/fddfde12e43787755e99be9238058fba475ca048/cifs/05001N2.cif)，[条目表](https://github.com/danieleongari/CURATED-COFs/blob/fddfde12e43787755e99be9238058fba475ca048/cof-frameworks.csv) 对应 COF-5 | `09413dae70e1afbfea561cd68ca95e05bca403bd2e58affa3d2005573e2e7cce` |

## 文件用途

| 文件 | 用途 |
| --- | --- |
| [`mof.cif`](mof.cif) | P1-IRMOF-1 的原始结构，用于 MOF 注册、几何和身份回归检查。 |
| [`cof.cif`](cof.cif) | COF-5 的原始结构，用于层内拓扑、堆积与层距检查。 |
| [`MOFid-LICENSE.txt`](MOFid-LICENSE.txt) | 随 MOFid 参考结构保留的 GPL v2 许可。 |
| [`CURATED-COFs-LICENSE.txt`](CURATED-COFs-LICENSE.txt) | 随 COF-5 结构保留的 CURATED-COFs MIT 许可。 |

## 如何核对

- MOF 的 [上游记录](https://github.com/snurr-group/mofid/blob/f94d0f96a1a3ff2e7b278b58c76d5a39b3e43806/Resources/known_mof_info.json) 按 `P1-IRMOF-1` 查找。比较 MOFid 分号前的片段和拓扑，分号后随输入文件名变化。MOFkey 的固定值来自本地初跑，用作回归检查。
- COF-5 的层内 hcb 与重叠排列依据见 [Reticular Design of Covalent Organic Frameworks 第 9.3 节](https://www.pablo.araujo.ec/wp-content/uploads/2025/10/Cap-9.-Reticular-Design-of-Covalent-Organic-Frameworks.pdf#page=5)。在此模型中，层的分数坐标 z 分别为 0.25 和 0.75，c 为 6.92040 Å，独立几何核对值为 3.46020 Å。仅对这个晶胞判定 AA。文献层距、真实样品和这份建模坐标不能直接混用。
- [数据库论文](https://doi.org/10.1021/acscentsci.9b00619) 说明 CURATED-COFs 的来源。这里使用结构数据，未引入实测吸附标签。两个仓库的许可证分别随附 [GPL v2](MOFid-LICENSE.txt) 与 [MIT](CURATED-COFs-LICENSE.txt)。再分发前应核对各来源授权并保留署名及许可文本。
- 去重依据为格式名、换行符与去 UTF-8 BOM、统一 CRLF 后去首尾空白的文本。由此得到的结构哈希与原始文件哈希用途不同。规范化后的计算 CIF 另有输入哈希。
