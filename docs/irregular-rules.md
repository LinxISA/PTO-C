---
---
# 序列生成：公共规则

**算子声明：** [TCI](isa/TCI.md)、[TCI_2D](isa/TCI_2D.md)、[TCI_COL](isa/TCI_COL.md)、[TCI_ROW](isa/TCI_ROW.md)。

头文件 `<common/pto_tileop.hpp>`，命名空间 `pto`。这些操作不访问 GM；GM 索引访问见 [索引 GM 读写](indexed-memory-rules.md)。

## TCI、TCI_2D、TCI_ROW、TCI_COL

D 为输出目标类型，T 为起始标量类型；dst(out) 不需初始化，s(in) 是起始值，**没有默认实参**。

TCI 的声明为 `template <typename D, typename T, int descending = 0>`，第三个模板参数只能取 0 或 1：`descending=0` 对应列步长 `(0,1)`，`descending=1` 对应 `(0,-1)`，不提供独立的 `RowStep`/`ColStep`。结果按 `s+r*row_step+c*col_step` 计算，支持多行。任意编译期步长 `row_step`/`col_step`（各取 -1、0、1）由 TCI_2D 提供；TCI_ROW 等价于步长 (1,0)，TCI_COL 等价于 (0,1)。

TCI 目标为 Local RowMajor（旧 Local 接口），TEPL 入口接受 Writable 目标，dtype 为 S8、S16、S32、FP16、BF16、FP32。TCI_2D、TCI_ROW、TCI_COL 目标角色为 Location::Left，布局为 CUBE_M4/M8/M16/M32，同样支持上述六种 dtype；TCI_2D 的 `row_step`/`col_step` 同为编译期 -1、0 或 1，结果为 `s+r*row_step+c*col_step`。有效行数为 1..M，有效列数为 1..Col。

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
