# Structure inventory · 结构样本清单

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

For planning, use the [v2 task dataset](v2/README.md). Its hypothetical cases are independent of these two CIFs.

Resolve paths here and hash the original bytes. See [provenance and licenses](../references/README.md). These samples have no experimental adsorption labels or training splits. Protocol examples stay outside the dataset.

## 中文

评估科研规划请使用 [v2 任务集](v2/README.md#中文)。其中的假设场景与下列两份 CIF 分开管理。

路径相对本目录，SHA-256 按原始字节计算。样本说明和许可见[来源说明](../references/README.md)。尚无模型训练集、划分脚本或独立吸附标签，不将协议示例补入数据集。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`dataset.json`](dataset.json) | Map each reference sample to its material class, relative path and SHA-256 checksum. |
| [`v2/`](v2/README.md) | Define planning tasks, workflow dependencies and parameter constraints. |
