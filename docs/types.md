---
---
# 公共类型与单位

公开入口 `<common/pto_tileop.hpp>`，命名空间 `pto`。Tile 是编译器管理的 Tile 值及几何描述。本手册不为 `tile[i]`、取 payload 地址或跨普通函数 ABI 传递硬件句柄定义语义。

## Tile

```cpp
enum class BankDistribution { Contiguous, Split };

template <Location Loc, typename Element, int Rows, int Cols,
          BankDistribution Distribution,
          BLayout Layout = BLayout::RowMajor,
          int ValidRows = Rows, int ValidCols = Cols,
          SLayout SubLayout = SLayout::NoneBox,
          int FractalSize = 512, PadValue Pad = PadValue::Null,
          CompactMode Compact = CompactMode::Null,
          bool ElementProfile = false>
struct Tile;
```

Tile 模板以静态常量 `Distribution` 暴露该取值，算子读取该常量决定分片方式；成员别名模板 `WithDistribution<NewDistribution>` 返回仅替换分布参数的 Tile 类型。

| 参数 | 含义 |
| --- | --- |
| Loc | Vec、Left、Right、Acc、Bias 等操作数角色 |
| Element | backing dtype；packed 低精度类型不能按 C++ sizeof 推导逻辑元素数 |
| Rows/Cols | 编译期物理行列，元素单位。RowMajor 为整块行列；CUBE 的 Rows 表示单平面高度，四 Bank 分配共 4×Rows 行 |
| ValidRows/ValidCols | 有效行列；默认取 Rows/Cols，DYNAMIC 表示运行时维度。四 Bank 分配按核级总有效行数分布 |
| Layout | RowMajor、ColMajor 或 CubeM4/CubeM8/CubeM16/CubeM32，按具体操作和角色选择 |
| SubLayout/FractalSize | boxed 存储配置；不能凭默认 Tile 能构造就推定算子支持 boxed |
| Pad/Compact/ElementProfile | 存储 profile 参数，由类型定义固定 |
| Distribution | Local Tile 的 Bank 行分布：Contiguous 连续填充或 Split 均分；没有默认值，声明 Tile 类型时必须显式指定 |

### Local Tile 的 Bank 行分布

`Tile` 的 `Rows`/`Cols` 之后是必填模板参数 `BankDistribution`，没有默认值。参数 `Distribution` 描述 Local Tile 的 Bank 行分布：Contiguous 按物理行连续填充，Split 将有效行按 Bank 均分。分片视图和临时 Tile 从父 Tile 提取分布，引用同一份数据时保留原分布；读取已有源时不得覆盖其分布。

```cpp
using V = Tile<Location::Vec, float, 128, 64,
               BankDistribution::Contiguous, BLayout::RowMajor, 65, 64>;

using S = Tile<Location::Vec, float, 128, 64,
               BankDistribution::Split, BLayout::RowMajor, 65, 64>;
```

Split 只对支持该分布的 Local 创建路径开放：创建时在 B.DIM 的 LB0 后附加 Split 标记，LB1 仍传总有效行，LB2 仍按指令传物理列。同形双源算子（如 TADD）分开推导两个源类型，逐片检查容量、有效行、全局起始行及列坐标；结果继承主源分布，显式目标分布不兼容时诊断。Local 到 Local 的 TMOV 要求形状、布局及分布相同。

### 元素类型写法

规范正文以 dtype（FP16、E4M3、S4 等）描述数值类型。`__` 前缀类型的 C++ 类型名由 Linx 编译器内建头 [linx_blkc.h](https://github.com/LinxISA/llvm-project/blob/main/clang/lib/Headers/linx_blkc.h) 定义；`double`、`float` 与定宽整型为 C++ 标准类型。规范示例代码统一包含 `<common/pto_tileop.hpp>`。示例列给出规范示例中使用该写法的页面，未出现者标 —。

| dtype | C++ 类型名 | 示例 |
| --- | --- | --- |
| FP64 | `double` | — |
| FP32 | `float` | 各操作页通用 |
| TF32 | `__tf32` | — |
| HF32 | `__hf32` | — |
| FP16 | `__half` | [TGEMV](isa/TGEMV.md)、[TMATMUL](isa/TMATMUL.md) |
| BF16 | `__bf16` | [TMATMUL](isa/TMATMUL.md)、[选项](options.md) |
| HiF8 | `__hif8` | — |
| E4M3 | `__fp8_e4m3` | [TGEMV_MX](isa/TGEMV_MX.md)、[TMATMUL_MX](isa/TMATMUL_MX.md) |
| E5M2 | `__fp8_e5m2` | — |
| E6M2 | `__fp8_e6m2` | [TCVT](isa/TCVT.md) |
| RCPE6M2 | `__fp8_rcpe6m2` | [TCVT](isa/TCVT.md) |
| UE8M0 | `__fp8_e8m0` | [TCVT](isa/TCVT.md)、[矩阵规则](matrix-rules.md) |
| E3M2 | `__fp6_e3m2` | — |
| E2M3 | `__fp6_e2m3` | — |
| E2M1 | `__fp4_e2m1x2` | [TCVT](isa/TCVT.md)、[矩阵规则](matrix-rules.md) |
| E1M2 | `__fp4_e1m2x2` | [TCVT](isa/TCVT.md) |
| HiF4 | `__fp4_hif4x2` | [矩阵规则](matrix-rules.md) |
| S4 | `__int4x2` | [TCVT](isa/TCVT.md) |
| S8 | `int8_t` | [TSEL](isa/TSEL.md) |
| S16 | `int16_t` | — |
| S32 | `int32_t` | [TLEA](isa/TLEA.md)、[索引访存](indexed-memory-rules.md) |
| S64 | `int64_t` | — |
| U8 | `uint8_t` | [TAND](isa/TAND.md)、[TXOR](isa/TXOR.md) |
| U16 | `uint16_t` | — |
| U32 | `uint32_t` | [TPACK](isa/TPACK.md) |
| U64 | `uint64_t` | [TLEA](isa/TLEA.md)、[选项](options.md) |
| U4 | `__uint4x2` | — |

E3M2 与 E2M3 为 6 位格式，类型名前缀为 `__fp6`。FP32 的类型名 `__fp32` 是 `float` 的别名，规范示例直接写作 `float`；S/U8/16/32/64 为 C++ 标准整型，规范示例使用 `<stdint.h>` 定宽写法。C++ 模式下 `__bf16` 由 `linx_blkc.h` 定义为 `__blkc_bf16` 的宏别名。

## 形状与容量

| 量 | 来源 | 用途 |
| --- | --- | --- |
| 物理形状 | Rows、Cols 和布局。CUBE 的物理映射按 CELL 和布局推导 | 确定元素位置和所需存储 |
| 有效形状 | 静态有效维，或动态轴在对象中保存的值 | 描述有效矩形。操作页规定本次计算取哪个操作数的维度 |
| 分配容量 | 根据元素类型、布局及物理形状选择可编码的容量 | 确定 Tile 占用的存储字节数 |

例如，以下 RowMajor FP32 类型采用允许非二次幂物理列数的形状规则。

```cpp
using V = pto::Tile<pto::Location::Vec, float, 85, 12,
                    pto::BankDistribution::Contiguous, pto::BLayout::RowMajor, 80, 10>;
```

这个例子按普通 RowMajor 的连续存储计算。每行存储 12 个 FP32，占 48 B。85 行共需 4080 B，分配容量为 4096 B，容量尾部剩余 16 B。有效区有 80 行，每行 10 个元素，相邻两行的起点仍相距 48 B。

### 按布局查约束

RowMajor 物理形状按以下规则匹配容量：

- 二次幂物理列数按容量和 dtype 推导完整物理行数，描述符的物理行数须与推导结果相符。
- FP32、FP16、BF16 及架构允许按行成对存储的 packed 类型具有非二次幂物理列数路径，完整行存储须装入容量。各操作页进一步规定可用的类型配对。
- packed 类型按各行的存储单元分别取整。例如 17 个四位元素的一行占 9 B；32 行占 288 B，选择 512 B 容量。

CUBE M 布局由每个平面的容量、物理列和元素类型共同确定。M4、M8、M16、M32 分别表示一个平面的物理高度。64 位元素使用 M32，每列占两个 CELL。各操作开放的布局见对应操作页。[M 布局推导](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/shape/cube-double-cell.asl#L20-L48)

单个 M32 平面有 32 行。四 Bank 等分的 Local 分配中，每 Bank 一个 M32 平面，合计 128 个物理行。以 FP32、物理列数 8 为例，一个平面占 1024 B，四个平面合计 4096 B。核级有效行按 [Bank 行分布](#local-tile-的-bank-行分布) 分配。有效形状改变时，既有分配容量和物理映射保持不变。

### Local 与 Shared 分配容量

| 存储 | 单对象分配容量 | 编码 |
| --- | --- | --- |
| Local | 128 B～64 KiB | B.IOT SizeCode 1..10 |
| Shared | 128 B～256 KiB | B.IOS SizeCode 1..12 |

容量按二次幂选择。库根据 dtype、布局和物理形状计算所需存储，向上选择至少 128 B 的最小可用容量。例如需要 384 B 存储时选择 512 B。单对象容量与同时存活对象占用的存储池总量分别受架构限制；运行时分配还须有足够资源。

### 有效维度查询

静态 Tile 默认构造只建立载体，不能视为已初始化。动态形状构造的 `(valid_rows, valid_cols)` 按行、列顺序；许多算子的维度实参反而是列、行，必须按声明使用。`GetValidRow()` / `GetValidCol()` 查询库侧保存的有效维度：普通静态 Tile 取模板值，动态轴取对象中保存的运行时值。getter 不读取硬件 Tile 描述符，也不因硬件产生尾片而自动改变返回值；操作若更新库侧元数据，须在该操作页明确规定。payload 的已定义范围由 producer 的执行合同确定。修改有效区不改变物理布局或容量。

## 类型与调用检查

| 检查对象 | 应满足的条件 | 查询位置 |
| --- | --- | --- |
| Tile 类型 | 物理维度为正；静态有效维在物理范围内；dtype 与存储配置匹配；容量可编码 | 本页及布局规则 |
| 操作数角色 | Local、Shared、Predicate、矩阵输入和累加器采用该参数接受的类型 | 操作页的参数角色表 |
| 操作组合 | dtype 配对、布局组合、源目标几何关系符合操作定义 | 操作页“约束与默认值” |
| 调用维度 | 按操作选取默认来源；显式值满足计算区域及编码范围 | 本页“有效维度与输出元数据”及操作页 |
| 输入内容 | 本次读取的元素已由 producer 定义，借用对象保持有效 | [Reader](reader.md)、[操作数角色](operand-roles.md)及操作页 |
| 分片范围 | CELL 偏移、Part 容量、布局边界及 Parent 覆盖符合要求 | [Reader/Writer 的片段位置与范围](fragment-geometry.md)、[Writer](writer.md) |
| GM 访问 | 地址、跨度、步长、对齐和权限满足具体访问形式 | [索引访存](indexed-memory-rules.md)、[原子操作](atomics-rules.md) |
| Shared 使用 | generation 发布、就绪及同步条件成立 | [Shared 存储合同](storage-boundaries.md)及操作页 |

编译期已知的类型与常量条件可在实例化时检查；运行时维度、偏移、地址及资源状态由调用者满足相应调用合同。具体操作的异常条件见相应操作页。

Layout 与 SubLayout 共同描述存储。外层 ColMajor 与内层 RowMajor 可组合为 boxed 矩阵布局。查询操作支持情况时使用完整布局组合与操作数角色。行归约的普通 RowMajor 结果使用物理单列；M4/M8/M16/M32 的结果按对应 CUBE 规则存储，见 [归约规则](reduction-rules.md)。

容量和 RowMajor 形状依据：[B.IOT](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/docs/block/operands/B.IOT.md)、[B.IOS](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/docs/block/operands/B.IOS.md)、[物理行列规则](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/shape/rows-columns.asl)。

## reinterpret_tile

`reinterpret_tile` 创建借用输入视图，消费操作按 NewDType 解释原始元素位。它保留 backing dtype、物理字节、布局、有效维度及 parent 身份，返回值满足 Readable。该接口本身只构造描述，源 payload 保持原值。

```cpp
template <typename NewDType, typename S>
auto reinterpret_tile(S &&src);
```

| 参数 | 含义 | 默认值 / 推导 |
| --- | --- | --- |
| NewDType | 消费操作使用的元素类型 | 显式指定 |
| S | Local 数值输入计算视图 | 由 src 推导 |
| src | 已定义普通 Local Tile 左值，或 Local Reader 片段描述 | 必填 |

NewDType 须有合法类型编码，与 backing dtype 等位宽，并满足布局及消费操作的 carrier 兼容条件。消费操作分别检查操作类型、backing 类型和源内容的编码合法性；例如 TEX2DIF 使用非 packed 的等宽 carrier，并按其类型配对表选择输出。此视图的用途是输入解释，输出仍由消费操作的 Writable 参数指定。

普通 Tile 通过引用借用；Reader 片段通过保存其 parent 引用、CELL 偏移及本次几何借用。消费操作须接受重解释后的片段类型。需要保存片段描述时按值保存，不保存指向 `read` 返回临时对象的引用，否则临时对象结束会使该引用失效；描述所借用的 parent 仍须在每次使用时有效。两种形式的借用均须在 parent 有效生命周期内使用。普通 Tile 临时值、Shared、Predicate 及 Writer 输出描述均不满足此接口的输入约束。

先由 Reader 选择 backing 类型的 Part，再对该片段调用 reinterpret_tile。视图保留原 CELL 偏移、容量和显式有效维度；消费时将这些信息绑定到同一个源操作数。

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using Bits = VecTileM32<uint32_t, 32, 8, BankDistribution::Contiguous>;
using BitPart = VecTileM32<uint32_t, 32, 4, BankDistribution::Contiguous>;
[[gnu::always_inline]] inline auto first_part(Bits &source) {
  TileReader<Bits> reader(source);
  return reinterpret_tile<float>(reader.read<BitPart>(0));
}
```

返回视图借用 source 的前 4 个 CELL，共 512 B。对应位置的 U32 位模式 0x40000000 按 FP32 解释为 2。调用者在使用视图期间须保持 source 有效。

相关：[Reader](reader.md)、[操作数角色](operand-roles.md)、[TEX2DIF 类型配对](isa/TEX2DIF.md)。

## 常用 CUBE 别名

下列别名模板参数均为 `<Element, Rows, Cols, BankDistribution Distribution, ValidRows=Rows, ValidCols=Cols>`。Rows 表示单平面高度。四 Bank 分配时，ValidRows 为总有效行数，上限为 4×Rows。以 Rows=32 且 ValidRows 取默认值为例，Contiguous 分配为 32/0/0/0，Split 分配为 8/8/8/8。矩阵 B 的行维表示 K，按[矩阵规则](matrix-rules.md#local-矩阵与四-bank-行数)校验。

| 别名 | 角色 | 布局 |
| --- | --- | --- |
| VecTileM16 / VecTileM32 | Vec | CubeM16 / CubeM32 |
| CubeTileM16 / CubeTileM32 | Left | CubeM16 / CubeM32 |
| CubeMatrixB | Right | CubeM4 / CubeM8 / CubeM16 / CubeM32 |
| CubeAccumulatorM16 / CubeAccumulatorM32 | Acc | CubeM16 / CubeM32 |

`CubeMatrixB<Element, K, N, Distribution, ValidK=K, ValidN=N>` 表示 Local Right。按模板 K 选择能容纳该高度的 M4、M8、M16 或 M32，ValidK、ValidN 描述逻辑 K×N。单平面 ValidK 上限为 32。

`CubeBias<Element, Cols, Distribution, ValidCols=Cols>` 使用 Bias 角色和 M4 布局，有效形状为 1×ValidCols。

```cpp
using Input = VecTileM32<float, 32, 8, BankDistribution::Contiguous>;
using Left = CubeTileM16<float, 16, 16, BankDistribution::Contiguous>;
using Right = CubeMatrixB<float, 16, 8, BankDistribution::Contiguous>;
using Result = CubeAccumulatorM16<float, 16, 8, BankDistribution::Contiguous>;
```

这些类型分别表达向量运算、矩阵左输入、矩阵右输入、累加结果，不能只因 float 相同就互换角色。

## Shared 与 GM

`SharedTile<LocalTile>` 使用对应 Tile 的 dtype/几何描述 Shared 存储；Shared 数据由相应 producer 写入。必须由合法 producer 发布后才能读。SharedMatrixLeft/SharedMatrixRight 表达矩阵角色，Shared primary 物理形状与 Local CUBE 不同，见矩阵章节。

`global_tensor<Element, RowMajor<Rows,Cols>>` 用 GM 指针建立外部矩阵视图，不分配内存。TLOAD/TSTORE 使用它的形状和步长；索引 GM 操作只用基址加字节位移。const 输入指针不能被用作可写 GM 输出。

```cpp
using GM = global_tensor<float, RowMajor<16, 8>>;
using GMInput = global_tensor<const float, RowMajor<16, 8>>;
// GMInput input(input_pointer); // 128 个 float 的外部可读区域
// GM output(output_pointer); // 128 个 float 的外部可写区域
```

### SharedTile 构造与维度查询

```cpp
template <class Shape>
class SharedTile {
public:
  SharedTile();
  explicit SharedTile(const Shape &shape);
  int GetValidRow() const;
  int GetValidCol() const;
};
```

默认构造使用Shape的静态有效维度；DYNAMIC轴初始为0，生产前须提供有效形状。动态形状可通过 `SharedTile<Shape>(shape)` 从已经设置维度的Shape对象取得；该构造只复制几何描述，payload由producer写入。GetValidRow/GetValidCol查询库侧保存的有效维度，生产操作的元数据更新按各页约定执行。Shared存储容量及RowMajor布局与包装Shape一同校验，嵌套SharedTile不合法。

### Shared 矩阵形状别名

```cpp
template <typename Element, int Rows, int Cols,
          BankDistribution Distribution,
          int ValidRows = Rows, int ValidCols = Cols>
using SharedMatrixLeft =
    Tile<Location::Left, Element, Rows, Cols, Distribution, BLayout::RowMajor,
         ValidRows, ValidCols>;
template <typename Element, int Rows, int Cols,
          BankDistribution Distribution,
          int ValidRows = Rows, int ValidCols = Cols>
using SharedMatrixRight =
    Tile<Location::Right, Element, Rows, Cols, Distribution, BLayout::RowMajor,
         ValidRows, ValidCols>;
```

这些别名定义带Left/Right角色的RowMajor形状；Shared存储对象写为 `SharedTile<SharedMatrixLeft<...>>` 或 `SharedTile<SharedMatrixRight<...>>`。Left/Right 是操作数角色标记，与运行时槽位无关：矩阵 B 无论位于 Normal 区（S1–S23）或 Right 区（S24–S31），都用 `SharedMatrixRight` 描述，能否转置按[矩阵公共规则](matrix-rules.md#布局与-dtype)的存储区域表区分。Rows/Cols描述存储轴。A的未转置有效形状为groupM×K；B的未转置有效形状为N×K。转置时分别按K×groupM和K×N准备存储。动态有效维度沿用Tile的DYNAMIC和构造规则。

```cpp
using AShape = SharedMatrixLeft<__half, 32, 16, BankDistribution::Contiguous, 20, 16>;
using BShape = SharedMatrixRight<__half, 8, 16, BankDistribution::Contiguous>;
using AShared = SharedTile<AShape>;
using BShared = SharedTile<BShape>;
```

A物理1024B、有效20×16，B物理256B、有效8×16；发布后参与groupM=20、K=16、N=8的矩阵计算。默认构造建立目标描述；payload由合法producer发布后消费。scale使用独立SharedTile并按[MX scale](matrix-rules.md#mx-scale)准备M/N×groups几何。此别名定义对应固定PTO-C `include/common/pto_tile.hpp`，新库保留其形状与角色含义。

### SharedTileSlot

```cpp
template <unsigned Slot, typename LocalTile>
class SharedTileSlot;
```

`SharedTileSlot` 是命名架构 Shared 槽位 S1..S31 的空载体：它不分配存储，也不是可构造的 C++ 值，而是复用 `LocalTile` 的 dtype、几何、布局与容量描述；接受槽位的操作直接在 `B.IOS` 操作数中输出 `S<Slot>`。

| 约束项 | 条件 |
| --- | --- |
| `Slot` | 1..31；不存在 S0 |
| `LocalTile` | 须为 Tile 类型，且 `Loc != Location::Shared`；不能包装 SharedTile |
| `Slot` 24..31 | 仅允许 `LocalTile::Loc == Location::Right` 且元素类型为 FP16（S24..S31 保留给 FP16 Right 矩阵） |

`SharedTileSlot<Slot, LocalTile>` 对外暴露 `LocalTileType = LocalTile`、`Slot`、`Loc = Location::Shared` 与 `Role = LocalTile::Loc`，并转发 `LocalTile` 的 `DType`、Rows/Cols、ValidRow/ValidCol、BFractal/SFraction、Distribution、容量与布局属性。`is_shared_tile_v` 将槽位载体视为 Shared 类型，`is_shared_tile_slot_v` 单独识别该载体。

## 单位、padding 与掩码

| 项目 | 单位/意义 |
| --- | --- |
| 有效行列、groupM、GroupN | 元素行数/列数 |
| Reader/Writer cell_offset | 128 B CELL，字节偏移为128×cell_offset |
| GM index / IndexedByteRange | 字节位移；range 两端包含访问起点 |
| TCMP/TCMPS Tile 结果 | RowMajor：packed predicate；CUBE：PredicateCell。表示与分片见 [Predicate](predicate.md) |

容量选择见[形状与容量](#形状与容量)，源和目标的转换约束见 [TCVT](isa/TCVT.md#约束)。

TmaPadValue 的枚举为 Zero=0、Max=1、Min=2、Null=3。具体操作对 Null 和非有效区的 definedness 可以不同；索引 gather 及原子输出的 Null 写已定义零位模式，不应推广到所有普通 load。输入 padding 除非该操作明确允许，否则不可消费。

## Reader/Writer

操作数角色与接口签名见 [Tile / Readable / Writable](operand-roles.md)。普通 Tile、只读片段和只写片段不能由一个同类型 `is_tile_data_v` 声明混同表达。

完整签名与阶段规则见 [Reader](reader.md)/[Writer](writer.md) 参考。Reader/Writer 与普通 Tile 的可用角色由各算子定义；不提供旧 assemble range 分片协议。`TADD_ASS` 仅接受 Writer 的非 INIT 阶段输出描述（middle、last），不属于旧 range 兼容接口，也不接受完整 Writer、first 或 single。

## GlobalMemoryView

`GlobalMemoryView` 是 GM 内存视图的模板约束，`global_tensor<Element, Layout>` 属于该协议。视图提供 GM 基址、元素类型和布局信息，并保留底层元素的 const 属性及访问属性。它描述已有内存，不分配 Tile 或 GM 存储。

| 项目 | 合同 |
| --- | --- |
| 基址 | 指向操作访问的 GM 存储；调用期间保持有效 |
| 元素类型 | 决定访问宽度和数值类型；与 Local payload 的 dtype 匹配 |
| 布局 | 供使用形状/步长寻址的操作解释；MGATHER/MSCATTER 仅使用基址和逐元素字节位移 |
| 读权限 | MGATHER 的 GM 源必须可读 |
| 写权限 | MSCATTER 的 GM 目标必须可写；底层 const 元素视图不能用作目标 |

`GlobalMemoryView` 与 Local Tile 的 `Readable` / `Writable` 是不同协议。GM 视图不接受 Reader 片段或 Writer 输出描述，也不参与 Writer 的组装生命周期。

`const G &` 限制的是视图描述对象的修改，不代表所指 GM 内存只读；`G &` 也不自动保证底层内存可写。接口须检查元素类型和访问属性能静态判定的权限；实际映射的访问权限、地址有效性及对齐由调用者保证，违反架构访问规则可能触发 fault。

使用裸 `uint64_t base` 的原子接口没有 G 模板参数，调用者必须保证对应 GM 地址可读写；不能从整数地址的 C++ 类型推导权限。

## 计算视图类型查询

`element_type_t<O>` 提取操作数 O 的计算元素类型，查询前移除 C++ 引用及顶层 cv 限定。普通 Tile 取其 DType；Reader 片段和 Writer 输出描述取 Part 的 DType，不取 Parent 的类型。该查询只决定标量参数类型，不意味着可以读取 Writer 的数据。

Readable/Writable 约束解决角色合法性；算子仍须独立检查存储位置、布局、有效形状、容量和 dtype 配对。各页保留的 `is_tile_data_v` / `is_local_tile_v` 表示完整 Local Tile 类型约束，`is_shared_tile_v` 表示 SharedTile 类型约束（含 `SharedTileSlot` 槽位载体），二者本身均不包含分片描述。`is_local_or_shared_left/right` 进一步限定矩阵左/右输入角色；几何条件见 [矩阵规则](matrix-rules.md)。

## 有效维度与输出元数据

显式维度指定本次指令的计算范围。源视图仍须满足操作的形状合同。以 [TADD](isa/TADD.md) 为例，两个源的实际有效形状均须等于本次有效形状。处理子区域时，先按 [Reader](reader.md) 的分片规则取得满足该形状的视图。

具有 `UserValidCol = 0, UserValidRow = 0` 的逐元素接口按每一轴独立选择有效维度：非零参数为本次覆写，零参数取第一数值输入计算视图的有效维度。TAND/TOR/TXOR 的双谓词重载取 src0 的 U8 存储视图，具体重载选择表见对应操作页。普通 Tile 的默认维度按上述库侧元数据取得；Reader 片段取本次 Part 描述中的有效维度，显式传入 read 的维度优先于 Part 模板默认值。例如 Part 模板有效行数为 16 而 read 显式传入 4 行时，消费者默认使用 4 行。Writer 描述保存的 Part 有效维度供按目标选择区域的操作使用；按输入选择区域的操作使用上述来源，绑定方式见 [Writer 的维度与范围绑定](writer.md#维度与范围绑定)。不能把 DYNAMIC 的 -1 转为无符号维度。本次计算的两轴均须为正，不超过各计算视图的物理行列（四 Bank 分配的核级物理行数按四个 Bank 合计，见[按布局查约束](#按布局查约束)）；所有输入须具有本次计算所需的有效元素，输出物理容量须容纳结果。

输出的实际有效形状由各操作的语义及本次维度绑定决定。静态类型和动态类型均可承载尾片，输出物理容量须容纳本次结果。硬件结果描述符按操作语义更新；除操作页明确规定库侧元数据更新外，输出对象的库侧维度保持原值，getter 不自动读回硬件形状。后续操作须绑定实际合法的有效区域，可使用操作的显式维度参数或 Reader 的显式 Part 维度；不得仅凭 getter 返回值推定硬件结果的有效区域。Writer 的 Parent 覆盖与 Part 绑定遵守组装合同；归约、转换和 Bank 行分布的结果形状分别按对应操作解释。

这些规则不重定义原子接口中没有默认值的 validCol，或矩阵 groupM 等专用参数。

## GM 视图构造与子区域

API 另提供 `global_tensor(const Element *base)` 重载接受只读指针，内部以 `const_cast` 保存基址；调用者须只在只读路径使用由 const 指针构造的视图。下面给出 RowMajor 视图的构造接口；所有行列与 stride 均为逻辑元素单位。

```cpp
template <typename Element, typename Layout>
class global_tensor {
public:
  using DType = Element;
  global_tensor(Element *base); // Rows、Cols 均非 DYNAMIC，形状和行距来自 Layout
  global_tensor(const Element *base);
  global_tensor(Element *base, int stride); // Rows、Cols 恰有一维为 DYNAMIC
  global_tensor(Element *base, int dynamicRow, int dynamicCol); // Rows、Cols 均为 DYNAMIC
};
```

- 全静态布局：单参构造，形状与行距来自 `Layout`；`RowMajor<Rows, Cols, RowStride>` 的第三参默认等于 `Cols`，取更大值时描述父矩阵中行距更大的子区域。
- 单维动态：`Rows`、`Cols` 恰有一维为 `DYNAMIC` 时用两参构造，第二参按 API 形参名 `stride` 传入该动态维度的取值。
- 双维动态：`Rows`、`Cols` 均为 `DYNAMIC` 时用三参构造 `(base, dynamicRow, dynamicCol)`，按 `dynamicRow` 行、`dynamicCol` 列建立稠密 RowMajor 视图，每行元素跨度等于 `dynamicCol`。
- API 不提供四参数运行时行距构造器，也不提供 `global_tensor` 成员 `subview`。

访问 GM 子区域时不复制数据：对普通非 packed 类型，按元素指针 `base + row * row_stride + col` 计算新基址，再用对应逻辑形状和布局重新构造 `global_tensor`；新视图的行距和底层存储覆盖由调用者保证。packed 类型的起点必须落在可表示的完整存储单元边界，不允许通过截断字节地址静默舍弃半元素偏移。

```cpp
using GM = global_tensor<float, RowMajor<16, 8>>;
using Pitched = global_tensor<float, RowMajor<4, 32, 160>>; // 逻辑 4×32，行距 160 个 float
GM input(input_ptr); // input_ptr: const float* 或 float*
Pitched window(input_ptr + 16 * 160 + 32); // 父矩阵 (16, 32) 起的 4×32 子区域
// TLOAD(tile, window);

using DynamicGM = global_tensor<float, RowMajor<DYNAMIC, DYNAMIC>>;
DynamicGM output(out_ptr, 32, 32); // 32 行、32 列，稠密 RowMajor
```

谓词的公开类型、basis 和分片协议见 [PredicateTile](predicate.md)。Shared 与矩阵是否接收分片见 [操作边界](storage-boundaries.md)。

TEXPANDS 没有输入，零有效维度参数取已提供的目标/Part 有效形状；动态目标必须先给出有效形状。带 UserPhysicalCol 的操作对物理列覆写单独校验，不能用改变物理列隐式修改输入数据排列。

## Shared 操作数协议

SharedReadable 接受已发布 SharedTile 或其 Reader 描述；SharedWritable 接受完整 SharedTile 目标或其 Writer 输出描述。二者与 Local 数值 Readable/Writable 分开，禁止未完成 generation 出现在输入上。计算类型查询按 Part 进行，行距和发布条件见 [Shared 存储合同](storage-boundaries.md)。

`SharedAssemblyOutput` 仅接受 Shared Writer 的阶段输出描述，是 SharedWritable 的子集，不接受完整 SharedTile 或 Writer 对象；具体阶段与偏移限制由使用该协议的操作定义。

GM 与 Tile 匹配元素类型时忽略 GM 元素类型的顶层 const/volatile；权限单独检查。const GM 可作为加载源，不能作为存储或原子更新目标。

## 物理列覆写

具有 UserPhysicalCol 参数的接口：0 保留当前计算视图的物理列描述；非零值以元素为单位，须覆盖本次有效列且不超过类型 Cols，并满足布局及容量规则。该参数描述已有的物理寻址几何。TADD 要求该值与两个源视图的物理列数相等。Writer 输出以 Part 校验，不以 Parent 总列数校验。
