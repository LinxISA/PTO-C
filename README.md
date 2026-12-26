# PTO-C TileOP 接口规范 · GitHub Pages

- [Reader / Writer 接口规范](https://linxisa.github.io/PTO-C/)：131 个操作页、公共参考与编程模型；逐操作给出数学语义、C++ 接口、类型与约束，含全站搜索。旧版单页的页内锚点（如 `#TADD`）自动跳转到对应页面。
- [旧版归档](https://linxisa.github.io/PTO-C/legacy/)：替换前的单页规范（0.59.1 基线）原样归档。
- [0.59 (old) 实现手册](https://linxisa.github.io/PTO-C/0.59/)：归档原主站页面，保留操作正文和章节锚点。

“反馈本页”打开 `LinxISA/Linx-TileOP-API` 的 Issue 表单，按当前版本预填接口名和章节链接。

## 站点结构

`main` 分支 `docs/` 即 GitHub Pages 站点源（Jekyll），推送后自动发布，无需本地构建：

- 操作页位于 `docs/isa/`（每操作一页）；公共参考与编程模型位于 `docs/` 根；左侧目录树在 `docs/_includes/sidebar.html` 维护，新增页面时把链接加入对应分组即可。
- 全站搜索索引由 `docs/search-index.json` 在构建期自动生成，覆盖全部 Markdown 页面。
- `docs/legacy/` 与 `docs/0.59/` 为历史归档，不再更新。
- 旧版单页规范的页内锚点兼容由 `docs/README.md` 末尾的重定向脚本实现。

## 规范源与核对

1. `reference/TileOpReference/` 保存 [#362 固定快照](https://github.com/mouliangyu/Linx-TileOP-API/tree/91e1be62bf6f909e20cae4b2c98dddd5823e9a64/docs/reader-writer-design) 的操作及公共参考 Markdown；各操作的声明只在各自文件维护。改动声明或参数时同时检查 `reference/TileOpContractLedger.json` 的逐重载记录。

2. `reference/encoding.tsv` 来自锁定的 [PTO ISA 0.59.1 catalog](https://github.com/PTO-ISA/pto-spec/blob/a89a53d48f5708328be609fe2e6296ac8bdb4bc2/spec/catalog/tile-operations.json)，列为操作名、命令、引擎、Mode、Function 和 selector。

3. `build_pages.py` 为旧版单页生成器（Pandoc），已被 Jekyll 站点取代，仅作历史保留；`docs/index.html` 不再由其生成。

[#347](https://github.com/LinxISA/Linx-TileOP-API/issues/347) 的文档修订来自[公共类型和片段范围稿](https://github.com/mouliangyu/Linx-TileOP-API/commit/9f4cecc41ad452a0bcde8047fb36134b225ef670)和[编程模型稿](https://github.com/mouliangyu/Linx-TileOP-API/commit/59769049a54c15e3a3c7f36f4a8a146307bf2013)。

[#362](https://github.com/LinxISA/Linx-TileOP-API/issues/362) 将 CUBE 加载、Shared 搬运和部分写回并入 TLOAD/TMOV/TSTORE：131 个操作页、21 个公共参考页、编程模型和 271 条声明。旧四个入口的 hash 链接跳转到对应操作及重载；`docs/0.59/` 保留原实现手册。源快照的 `docs/reader-writer-design/LinxISA/audit/` 提供 `check_contracts.py`、`check_examples.py` 和 `check_mx_overloads.py`，分别核对声明指纹、示例及 MX 重载；示例未进行真实库编译、ASL 执行或硬件验证。
