# PTO-C TileOP 接口规范 · GitHub Pages

- [Reader / Writer 接口规范](https://linxisa.github.io/PTO-C/)：依据 [#335](https://github.com/LinxISA/Linx-TileOP-API/issues/335)，定义后续库与编译器实现的目标接口。
- [0.59 实现手册](https://linxisa.github.io/PTO-C/0.59/)：归档原主站页面，保留操作正文和章节锚点。

“反馈本页”打开 `LinxISA/Linx-TileOP-API` 的 Issue 表单，按当前版本预填接口名和章节链接。

## 更新手册

1. `reference/TileOpReference/` 保存 [#335 固定快照](https://github.com/mouliangyu/Linx-TileOP-API/tree/9301e7bb40bfd1de497b33917674c9a381903dcf/docs/reader-writer-design) 的操作及公共参考 Markdown；各操作的声明只在各自文件维护。改动声明或参数时同时检查 `reference/TileOpContractLedger.json` 的逐重载记录。
2. `reference/encoding.tsv` 来自锁定的 [PTO ISA 0.59.1 catalog](https://github.com/PTO-ISA/pto-spec/blob/a89a53d48f5708328be609fe2e6296ac8bdb4bc2/spec/catalog/tile-operations.json)，列为操作名、命令、引擎、Mode、Function 和 selector。
3. 安装 Pandoc 后运行 `python3 -B build_pages.py` 生成 `docs/index.html`。GitHub Pages 从 `main:/docs` 发布；新版生成过程不改写 `docs/0.59/index.html`。

[#347](https://github.com/LinxISA/Linx-TileOP-API/issues/347) 的文档修订来自[公共类型和片段范围稿](https://github.com/mouliangyu/Linx-TileOP-API/commit/9f4cecc41ad452a0bcde8047fb36134b225ef670)和[编程模型稿](https://github.com/mouliangyu/Linx-TileOP-API/commit/59769049a54c15e3a3c7f36f4a8a146307bf2013)。
