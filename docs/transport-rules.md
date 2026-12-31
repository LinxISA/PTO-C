---
---
# 存储、复制与预取：公共规则

**算子声明：** [MCOPY_LD](isa/MCOPY_LD.md)、[MCOPY_ST](isa/MCOPY_ST.md)、[TMOV](isa/TMOV.md)、[TPREFETCH](isa/TPREFETCH.md)、[TSTORE](isa/TSTORE.md)。

头文件 `<common/pto_tileop.hpp>`，命名空间 `pto`。GM→Tile 的全部 TLOAD 声明见 [TLOAD](isa/TLOAD.md)。本章接口返回 void，除 MCOPY 按字节搬运、无 dtype 语义外，传输保留 dtype，不执行算术转换。

## TSTORE

src 为已定义 Local 输入。Normal 区 Shared 数据先经 TMOV 转到 Local。Right 区仅供矩阵右输入，需要写回 GM 时保留可写回的 Local 数据。dst 是 GM 内存写目标。写入有效矩形，GM 地址与行距来自 global_tensor，写入元素数由有效矩形确定。CUBE 形式按逻辑元素转换到 GM ND 布局；不能把 CUBE 原始 CELL 排列当作普通连续矩阵。GM dtype、可访问范围与源有效矩形必须匹配；不承诺把 padding 写入 GM。

## TMOV

dst(out)、src(in) 独立推导，计算视图匹配，复制 payload 和 definedness。location、dtype、物理形状、有效形状、布局、BankDistribution 和容量一致。支持 unboxed RowMajor、CUBE_M16/M32；本 Local→Local 重载不接受 ColumnMajor、boxed；Shared 方向另见下节。复制不把未定义 padding 变成可读数据。不要通过引用别名假设一定免分配。0B PAD 形式由 `TMOV_PAD()` 发起，无源、无参数。

## Local CUBE / Shared ND 转换

两种形式都要求 dtype 相同；Local 为 M16/M32，Shared 为 unboxed RowMajor。转换保持逻辑坐标及元素原始编码。RCPE6M2 不支持。

| 方向 | 容量/形状 | 参与规则 |
| --- | --- | --- |
| CUBE→ND | 整块输出：源容量等于 Shared parent；Writer 输出：源容量等于 Part 容量。两者的目标列距均等于源精确物理列数 | 整块形式由一次调用发布完整 parent；组装形式经 Writer 输出描述分片提交 |
| ND→CUBE | 选中连续的 M 个完整物理行，M 为 16 或 32，所选范围的容量等于目标 | 一次调用获得完整 Local 结果，不自动分片 |

ND→CUBE 的 64 位元素使用 M32 双 CELL 映射。Shared 源必须已发布。目标有效形状按源描述符及转换规则确定。输出 padding 写原始零，但仍不属于有效区域。

Shared 转换源接受合法 Reader 描述，Shared 目标接受 Writer 描述；ND→CUBE 目标必须是完整 Local Tile，完整行子视图和 Writer 阶段组装须遵守 [存储边界](storage-boundaries.md)。统一入口见 [TMOV](isa/TMOV.md)。

## MCOPY

GM 与当前 Core 的 Shared Memory 之间的按字节矩形搬运，ISA 操作名为 `MCOPY`，C++ 入口与方向由 [MCOPY_LD](isa/MCOPY_LD.md)、[MCOPY_ST](isa/MCOPY_ST.md) 定义。两个入口均按 `row_bytes, rows, gm_base, shared_base, gm_row_pitch, shared_row_pitch` 接收六个普通函数实参，两个基址均为字节地址，`row_bytes` 与两个行距均以字节为单位；方向仅由入口名及 ISA 操作的 `B.DATR.C` 选择，参数类型不区分地址空间。调用者须传入合法 GM/Shared 字节地址和行距。不绑定 Tile 操作数，不分配 Local 容量，不做类型转换；两侧行距独立，行间间隙保持原值。维度、绑定与失败合同见两操作页。

## TPREFETCH

当前 Core 请求 GM 矩形预取，没有 Tile 输出，也不更新有效区元数据。新库接受可读 RowMajor GlobalMemoryView；`src` 须为列数在类型中静态可知的 `global_tensor<..., RowMajor<Rows, Cols>>` 本体，不接受动态列数视图或子视图对象；按视图绑定基址、物理列数和元素行距。物理列数须为非零二次幂且覆盖 valid_col，行距须覆盖所访问列。valid_col、valid_row 均为元素数量，无默认值，正值且不超过源形状。调用不替代 TLOAD 或同步；不能把预取完成当作数据已装入 Tile。

## 示例

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using V = Tile<Location::Vec, float, 32, 32, BankDistribution::Contiguous, BLayout::RowMajor>;
using G = global_tensor<float, RowMajor<32, 32>>;
using GInput = global_tensor<float, RowMajor<32, 32>>;
[[gnu::always_inline]] inline void copy_to_gm(float *output, V &initialized) {
  G out(output);
  V copy;
  TMOV(copy, initialized);
  TSTORE(out, copy);
}
[[gnu::always_inline]] inline void prefetch(float *input) {
  GInput in(input);
  TPREFETCH(in, 32, 16); // 前 16 行，每行 32 个 float
}
```

GM 存储的已完成写入在后续访问错误时保留。Shared 对象应维持函数内或 inline SSA 生命周期，不作为普通整数句柄跨非内联函数传递。
