---
---
# 序列生成：公共规则

**算子声明：** [TCI](isa/TCI.md)、[TCI_2D](isa/TCI_2D.md)、[TCI_COL](isa/TCI_COL.md)、[TCI_ROW](isa/TCI_ROW.md)。

头文件 `<common/pto_tileop.hpp>`，命名空间 `pto`。这些操作不访问 GM；GM 索引访问见 [索引 GM 读写](indexed-memory-rules.md)。

## TCI、TCI_2D、TCI_ROW、TCI_COL

D 为输出目标类型，T 为起始标量类型；dst(out) 不需初始化，s(in) 是起始值。Local Tile 的 `TCI` 二参形式有默认实参 `T start = T{}`，`T` 默认取 `typename D::DType`，`descending` 默认 0；三参形式显式传入 `uint64_t steps`，高 32 位为有符号 RowStep、低 32 位为有符号 ColStep，各取 -1、0 或 1。Writer 目标重载只使用二参形式，起始标量 `s` 必填。TCI_2D、TCI_ROW、TCI_COL 的起始标量同为必填。

TCI 二参形式中 `descending=0` 对应列步长 `(0,1)`，`descending=1` 对应 `(0,-1)`；三参形式与 TCI_2D 的编译期步长都按 `s+r*row_step+c*col_step` 计算，支持多行。TCI_2D 的 `row_step`/`col_step` 为编译期 -1、0 或 1；TCI_ROW 等价于步长 (1,0)，TCI_COL 等价于 (0,1)。

TCI、TCI_2D、TCI_ROW、TCI_COL 的目标支持 Local RowMajor 与 CUBE_M4/M8/M16/M32，dtype 为 S8、S16、S32、FP16、BF16、FP32；有效行数为 1..M，有效列数为 1..Col，M 按目标物理几何推导。Writer 阶段描述经 `Writable` 目标重载接受，其 Part 须具有正的有效行列并落在 Part 物理行列内，`CUBE_M16` 时还要求 `ValidRow <= 16`。TCI 家族没有 Tile 输入，因此不使用 `Readable`。

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using Sequence = Tile<Location::Vec, int32_t, 1, 32, BankDistribution::Contiguous>;
void sequence(Sequence &dst) { TCI(dst, int32_t{10}); }
```

结果依次为 10..41。整数起点按目标宽度解释，结果按目标元素位宽取模。padding 不作为有效序列。

## Reader/Writer

TCI 家族使用 Writable 输出。片段内的坐标和起点见[序列生成](fragment-geometry.md#序列生成)。

各 M 布局支持表中对应的序列类型。
