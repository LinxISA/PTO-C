# PTO-C TileOP 接口规范 · GitHub Pages

- [Reader / Writer 接口规范](https://linxisa.github.io/PTO-C/)：依据 [#335](https://github.com/LinxISA/Linx-TileOP-API/issues/335)，定义后续库与编译器实现的目标接口。
- [0.59 (old) 实现手册](https://linxisa.github.io/PTO-C/0.59/)：归档原主站页面，保留操作正文和章节锚点。

“反馈本页”打开 `LinxISA/Linx-TileOP-API` 的 Issue 表单，按当前版本预填接口名和章节链接。

## 更新手册

1. `reference/TileOpReference/` 保存 [#362 固定快照](https://github.com/mouliangyu/Linx-TileOP-API/tree/91e1be62bf6f909e20cae4b2c98dddd5823e9a64/docs/reader-writer-design) 的操作及公共参考 Markdown；各操作的声明只在各自文件维护。改动声明或参数时同时检查 `reference/TileOpContractLedger.json` 的逐重载记录。
2. `reference/encoding.tsv` 来自锁定的 [PTO ISA 0.59.1 catalog](https://github.com/PTO-ISA/pto-spec/blob/a89a53d48f5708328be609fe2e6296ac8bdb4bc2/spec/catalog/tile-operations.json)，列为操作名、命令、引擎、Mode、Function 和 selector。
3. 安装 Pandoc 后运行 `python3 -B build_pages.py` 生成 `docs/index.html`。GitHub Pages 从 `main:/docs` 发布；新版生成过程不改写 `docs/0.59/index.html`。

[#347](https://github.com/LinxISA/Linx-TileOP-API/issues/347) 的文档修订来自[公共类型和片段范围稿](https://github.com/mouliangyu/Linx-TileOP-API/commit/9f4cecc41ad452a0bcde8047fb36134b225ef670)和[编程模型稿](https://github.com/mouliangyu/Linx-TileOP-API/commit/59769049a54c15e3a3c7f36f4a8a146307bf2013)。

[#362](https://github.com/LinxISA/Linx-TileOP-API/issues/362) 将 CUBE 加载、Shared 搬运和部分写回并入 TLOAD/TMOV/TSTORE：131 个操作页、21 个公共参考页、编程模型和 271 条声明。旧四个入口的 hash 链接跳转到对应操作及重载；`docs/0.59/` 保留原实现手册。源快照的 `docs/reader-writer-design/LinxISA/audit/` 提供 `check_contracts.py`、`check_examples.py` 和 `check_mx_overloads.py`，分别核对声明指纹、示例及 MX 重载；示例未进行真实库编译、ASL 执行或硬件验证。
