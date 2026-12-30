---
---
# 行列广播：公共规则

**算子声明：** [TCOLEXPAND](isa/TCOLEXPAND.md)、[TCOLEXPANDADD](isa/TCOLEXPANDADD.md)、[TCOLEXPANDEX2DIF](isa/TCOLEXPANDEX2DIF.md)、[TCOLEXPANDMAX](isa/TCOLEXPANDMAX.md)、[TCOLEXPANDMIN](isa/TCOLEXPANDMIN.md)、[TCOLEXPANDMUL](isa/TCOLEXPANDMUL.md)、[TCOLEXPANDSUB](isa/TCOLEXPANDSUB.md)、[TROWEXPAND](isa/TROWEXPAND.md)、[TROWEXPANDADD](isa/TROWEXPANDADD.md)、[TROWEXPANDEX2DIF](isa/TROWEXPANDEX2DIF.md)、[TROWEXPANDMAX](isa/TROWEXPANDMAX.md)、[TROWEXPANDMIN](isa/TROWEXPANDMIN.md)、[TROWEXPANDMUL](isa/TROWEXPANDMUL.md)、[TROWEXPANDSUB](isa/TROWEXPANDSUB.md)。

头文件 `<common/pto_tileop.hpp>`，命名空间 `pto`。ROW 表示“每行一个值向各列展开”，COL 表示“每列一个值向各行展开”。输出几何由 dst 的有效区域决定。

## 参数约定

ROW 族提供编译期 BroadcastByteOffset，单位为字节；COL 族不提供该参数。TROWEXPAND 与 TROWEXPANDADD/SUB/MUL/MAX/MIN 的普通 Tile 重载使用 `int BroadcastByteOffset = 0`（位于模板参数末尾），`dst` 与源必填；其中 TROWEXPANDADD/SUB/MUL/MAX/MIN 另接受可选的 `unsigned UserValidCol = 0, UserValidRow = 0, UserPhysicalCol = 0`。这些入口的 Reader/Writer 重载使用无默认值的 `unsigned BroadcastByteOffset`，所有函数实参必填，并另有省略偏移的零偏移重载（仅在目标为 Writer Part 或源含 Reader Part 时参与匹配）。TROWEXPANDEX2DIF 使用 SFU 入口 `int BroadcastByteOffset = 0`，函数实参均必填。偏移选择及布局约束见 [广播偏移](#广播偏移)。

## 参数、形状和运算

D 为输出类型，A 为完整矩形源类型，B/S 为广播源类型。模板独立是为了容纳不同形状，dtype 配对遵守本页规则。

| 参数 | 方向 | ROW 族有效形状 | COL 族有效形状 |
| --- | --- | --- | --- |
| dst | out | R×C | R×C |
| src0 | in | R×C | R×C |
| src1 | in | R×Cb，Cb≥1 | Rb×C，Rb≥1 |
| src（无后缀 EXPAND） | in | R×Cb，Cb≥1 | Rb×C，Rb≥1 |

令 x=src0[r,c]，ROW 族的 v=src1[r,slot]（slot 由 BroadcastByteOffset 决定），COL 族的 v=src1[0,c]。

| 操作 | 每元素结果 | x=6，v=2 |
| --- | --- | --- |
| TROWEXPAND / TCOLEXPAND | v（取 src，无 src0） | 2 |
| TROWEXPANDADD / TCOLEXPANDADD | x+v | 8 |
| TROWEXPANDSUB / TCOLEXPANDSUB | x−v | 4 |
| TROWEXPANDMUL / TCOLEXPANDMUL | x×v | 12 |
| TROWEXPANDMAX / TCOLEXPANDMAX | max(x,v) | 6 |
| TROWEXPANDMIN / TCOLEXPANDMIN | min(x,v) | 2 |
| TROWEXPANDEX2DIF / TCOLEXPANDEX2DIF | 2^(x−v) | 16 |

ROW 广播源可含多列；仅选择 slot 列作为每行广播值，其余列不提供广播值。源仍须满足本次布局合同；无执行掩码时整个有效区域须已定义。COL 源有效形状为 Rb×C（Rb≥1），只从第0行广播；额外有效行须已定义。

## 合法组合与数值

算术加/减/min/max 广播：同 dtype，支持 S/U 8、16、32、64、FP16、BF16、FP32；乘法广播：同 dtype，支持 S/U 16、32、64、FP16、BF16、FP32。EX2DIF 广播的（源操作类型，目标类型）配对为 FP16→FP16、BF16→BF16、FP32→FP32、FP16→FP32、BF16→FP32。混合精度先精确扩展到 FP32，再做 FP32 减法和指数。各 Local 操作数独立推导 M4/M8/M16/M32 布局、物理列和容量，广播关系按有效形状确定；不接受 Shared handle 代替 Local 数学输入。

结果为新目标；src/src0/src1 均须已经定义。普通同名源/目标按操作前快照计算。EXPAND复制所选源位模式，保持NaN位且不产生数值状态；其他后缀使用 [逐元素执行合同](numerics.md#逐元素执行合同)。默认Null padding未定义，其他padding按所选dtype填充。合法性、容量、分配和全部源快照先于结果发布；完整结果与状态一起发布，Writer遵守对应阶段。

## 示例：按行缩放，按列加偏置

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using Matrix = Tile<Location::Vec, float, 32, 32, BankDistribution::Contiguous>;
using Rows = Tile<Location::Vec, float, 32, 1, BankDistribution::Contiguous>;
using Cols = Tile<Location::Vec, float, 1, 32, BankDistribution::Contiguous>;
void broadcast(Matrix &scaled, Matrix &biased, Matrix &x,
                Rows &scale, Cols &bias) {
  TROWEXPANDMUL(scaled, x, scale);
  TCOLEXPANDADD(biased, scaled, bias);
}
```

若 x 全为 1，scale[r,0]=r，bias[0,c]=c，则 biased[r,c]=r+c。输入由调用者提供有效 Tile。

## Reader/Writer

dst 为 Writable，所有源为 Readable，但广播源必须保留其行/列语义。沿行切分 ROW 操作时必须选取对应行的广播值；沿列切分时仍需要相同的每行值。COL 操作相反。不能给所有参数同一个 CELL offset 就假定选中了对应逻辑区域。分片各轴及坐标合同见 [Reader/Writer 的片段位置与范围](fragment-geometry.md)。

## 广播偏移

ROW 族的偏移参数在各公开路径中形式不同：TROWEXPAND 与 TROWEXPANDADD/SUB/MUL/MAX/MIN 的普通 Tile 重载为模板参数末位的 `int BroadcastByteOffset = 0`，Reader/Writer 重载为首位且无默认值的 `unsigned BroadcastByteOffset`，另有省略偏移的 Reader/Writer 零偏移重载；TROWEXPANDEX2DIF 为 SFU 入口的 `int BroadcastByteOffset = 0`（后接 `PadValue Pad = PadValue::Null`）。例如 `TROWEXPANDADD<2>(dst, matrix, row_values)` 经 Reader/Writer 的 `unsigned BroadcastByteOffset` 重载，在 FP16 CUBE 布局中选取 row_values 每行的第 1 列。COL 族没有这一参数。

RowMajor 视图取偏移 0。Local M 布局用 B.DATR.RMode 的三位编码字节偏移，范围为 0..7。偏移须小于 128/M 字节，并按元素宽度 E 对齐。所选列 slot = offset/E 须小于广播源有效列数和 CELL 列数。M4、M8、M16 的编码上限均为 7，M32 为 3。64 位元素在 M32 中按双 CELL 存储，只能取偏移 0。普通 Tile 与 Reader/Writer ROW 展开路径的偏移上界、对齐与广播源形状检查由库侧 `PTO_ROW_EXPAND_OFFSET_CHECK` 实施。[行广播合同](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/reduce-and-expand/row-expansion/TROWEXPANDADD.asl#L5-L12)

该偏移只选择已绑定广播源的首个逻辑 CELL 组内的位置；读取更后面的组时先使用 Reader 的 CELL 偏移。两个偏移单位不同：Reader 偏移为 128 B，BroadcastByteOffset 为 CELL 组内每行的字节偏移。输入可用 Reader，输出可用 Writer，偏移规则作用于各自 Part。偏移非法的静态调用应诊断。

依据：[TileOperandsLegal_ExecuteTileExpandAs 与 TileExpansionBroadcastSelectorLegal](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/legality/reduction-and-expansion.asl)；[广播执行](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/execution/expansion.asl)。
