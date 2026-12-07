# PTO-C TileOP 接口规范

本规范定义待实现的 `TileReader` / `TileWriter` 接口及 `Readable` / `Writable` 操作数协议。面向现有 0.59 SDK 编写内核时，请查阅 [0.59 实现手册](0.59/)。

## 文档目录

| 入口 | 内容 |
| --- | --- |
| [操作索引](#操作索引) | 按功能查询 131 个操作页和 271 条重载。 |
| [变体索引](variants.md) | Writer 输出及需要显式选择的操作变体。 |
| [辅助接口](helpers.md) | 分片读取、分阶段写入、公共类型与选项。 |
| [Reader](Reader.md) · [Writer](Writer.md) | 公开声明、动态形状、迭代器和完整示例。 |
| [编程模型](ProgrammingModel.md) | 单 PE 算子、四 PE 协作、CUBE 矩阵乘和 FP4 Attention 分片。 |
| [公共类型与单位](CommonTypes.md) · [片段位置与范围](FragmentGeometry.md) | Tile 形状、存储容量、CELL 偏移和 Reader/Writer 范围。 |
| [操作数协议](OperandRoles.md) · [存储边界](StorageBoundaries.md) | 参数角色、生命周期和 Shared 发布合同。 |

## 版本与阅读约定

公开头文件为 `<common/pto_tileop.hpp>`，命名空间为 `pto`。Reader 从已定义的 Parent 借用片段，Writer 在计算操作消费输出描述时执行组装阶段。完成后通过 `finish()` 取得 Parent。GM 内存视图的 `subview` 仍见 [公共类型](CommonTypes.md)。

接口按 [#362 固定修改稿](https://github.com/mouliangyu/Linx-TileOP-API/tree/91e1be62bf6f909e20cae4b2c98dddd5823e9a64/docs/reader-writer-design)更新；Reader/Writer 设计讨论见 [#335](https://github.com/LinxISA/Linx-TileOP-API/issues/335)。语义基线为 [LinxISA 0.59.1](https://github.com/LinxISA/linx-isa/tree/7c658a8ce0ff89c1a7e0dd6ca47c9858aa062b27) 锁定的 [PTO ISA](https://github.com/PTO-ISA/pto-spec/tree/a89a53d48f5708328be609fe2e6296ac8bdb4bc2)，数值依据 [pto-hardware-numeric-0.59.1-ieee-v1](https://github.com/PTO-ISA/pto-spec/blob/a89a53d48f5708328be609fe2e6296ac8bdb4bc2/spec/hardware-conformance-profile.json)。

形状、容量、片段范围和编程模型按 [#347](https://github.com/LinxISA/Linx-TileOP-API/issues/347) 的文档修订更新。

## 核对与反馈

逐重载的语义核对记录见 [合同台账](https://github.com/mouliangyu/Linx-TileOP-API/blob/91e1be62bf6f909e20cae4b2c98dddd5823e9a64/docs/reader-writer-design/LinxISA/TileOpContractLedger.md)。本次发布核对了 271 条声明与台账指纹：269 条闭合，2 条 Shared 提交身份记录待核实。结构检查覆盖 131 个操作页和 21 个公共参考页，另保留编程模型页。示例未经过真实库编译、ASL 执行或硬件验证。

[TLOAD](TLOAD.md)和 [TMOV](TMOV.md) 的普通 Shared TLSU 跨调用点提交映射仍待核实。覆盖范围和限制见各操作页的 Bundle 对照。

本次传输入口与结构整理见 [整理与复核记录](https://github.com/mouliangyu/Linx-TileOP-API/blob/91e1be62bf6f909e20cae4b2c98dddd5823e9a64/docs/reader-writer-design/LinxISA/TileOpInterfaceConsolidation.md)，完整范围见 [覆盖及验证记录](https://github.com/mouliangyu/Linx-TileOP-API/blob/91e1be62bf6f909e20cae4b2c98dddd5823e9a64/docs/reader-writer-design/LinxISA/TileOpManualCoverage.md)。
