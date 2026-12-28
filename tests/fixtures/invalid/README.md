# 应被拒绝的请求

对照 [有效格式](../examples/README.md) 阅读。文件名的编号与对应样例一致。

| 文件或目录 | 用途 |
| --- | --- |
| [`01_register_structure.json`](01_register_structure.json) | 使用不支持的 `kind=file`。工作区相对路径应使用 `kind=path`。 |
| [`02_pore_geometry.json`](02_pore_geometry.json) | 在几何孔径查询中增加探针条件，检查接口能否拒绝不适用的参数。 |
