# PTO-C TileOP 接口规范

本规范定义待实现的 `TileReader` / `TileWriter` 接口及 `Readable` / `Writable` 操作数协议。面向现有 0.59 SDK 编写内核时，请查阅 [0.59 实现手册](0.59/)。

## 文档目录

| 入口 | 内容 |
| --- | --- |
| [操作索引](#操作索引) | 按功能查询 135 个操作页和 274 条重载。 |
| [变体索引](variants.md) | Writer 输出及需要显式选择的操作变体。 |
| [辅助接口](helpers.md) | 分片读取、分阶段写入、公共类型与选项。 |
| [Reader](Reader.md) · [Writer](Writer.md) | 公开声明、动态形状、迭代器和完整示例。 |
| [编程模型](ProgrammingModel.md) | 单 PE 算子、四 PE 协作、CUBE 矩阵乘和 FP4 Attention 分片。 |
| [公共类型与单位](CommonTypes.md) · [片段位置与范围](FragmentGeometry.md) | Tile 形状、存储容量、CELL 偏移和 Reader/Writer 范围。 |
| [操作数协议](OperandRoles.md) · [存储边界](StorageBoundaries.md) | 参数角色、生命周期和 Shared 发布合同。 |

## 版本与阅读约定

公开头文件为 `<common/pto_tileop.hpp>`，命名空间为 `pto`。Reader 从已定义的 Parent 借用片段，Writer 在计算操作消费输出描述时执行组装阶段。完成后通过 `finish()` 取得 Parent。GM 内存视图的 `subview` 仍见 [公共类型](CommonTypes.md)。

接口依据 [#335 固定设计快照](https://github.com/mouliangyu/Linx-TileOP-API/tree/9301e7bb40bfd1de497b33917674c9a381903dcf/docs/reader-writer-design)。语义基线为 [LinxISA 0.59.1](https://github.com/LinxISA/linx-isa/tree/7c658a8ce0ff89c1a7e0dd6ca47c9858aa062b27) 锁定的 [PTO ISA](https://github.com/PTO-ISA/pto-spec/tree/a89a53d48f5708328be609fe2e6296ac8bdb4bc2)，数值依据 [pto-hardware-numeric-0.59.1-ieee-v1](https://github.com/PTO-ISA/pto-spec/blob/a89a53d48f5708328be609fe2e6296ac8bdb4bc2/spec/hardware-conformance-profile.json)。

形状、容量、片段范围和编程模型按 [#347](https://github.com/LinxISA/Linx-TileOP-API/issues/347) 的文档修订更新。

## 核对与反馈

逐重载的语义核对记录见 [合同台账](https://github.com/mouliangyu/Linx-TileOP-API/blob/9301e7bb40bfd1de497b33917674c9a381903dcf/docs/reader-writer-design/LinxISA/TileOpContractLedger.md)。声明和示例通过文档或 mock 检查。SDK 编译、模型执行和硬件验证随实现推进。

[TLOAD](TLOAD.md)、[TMOV](TMOV.md) 和 [TMOV_CUBE_TO_SHARED_ND](TMOV_CUBE_TO_SHARED_ND.md) 的普通 Shared TLSU 跨调用点提交映射仍待核实。覆盖范围和限制见各操作页的 Bundle 对照。
