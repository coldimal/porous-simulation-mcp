# Negative cases · 应被拒绝的请求

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Compare each case with the [valid example](../examples/README.md) carrying the same numeric prefix.

## 中文

对照 [有效格式](../examples/README.md) 阅读。文件名的编号与对应样例一致。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`01_register_structure.json`](01_register_structure.json) | Reject `kind=file` in place of `kind=path` for a relative workspace path. |
| [`02_pore_geometry.json`](02_pore_geometry.json) | Detect mismatched probe radii in the reported conditions and provenance. |
