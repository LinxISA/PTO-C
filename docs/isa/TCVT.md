---
---
# TCVT

按 RMode 将 src 的元素数值转换为目标 dtype；同类型 FP16、BF16、FP32 将有限值舍入到整数值并保持浮点类型。声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。

## 转换示意图

![TCVT](../figures/TCVT.svg)

## 数学语义

`TCVT` 是库的逐元素数值转换接口。0.60 将其数值语义定义为 [内部操作](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/elementwise-tile-tile/format-conversion/TCVT.asl#L1-L10)，[公开指令目录](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/spec/catalog/tile-operations.json#L5427-L5458)已移除独立选择码。下表描述内部舍入规则，具体指令序列由库和工具链实现。

先按[类型配对表](../numerics.md#tcvt-类型配对)选择源、目标和舍入模式。省略 RMode 时选择 RNE。目标为 UE8M0 时必须显式选择 RTM 或 RTP，例如 3.0 向下舍入得到 2，向上舍入得到 4。

| 内部 RMode | 模式 | C++ 双操作数接口 | 作用 |
| --- | --- | --- | --- |
| 000 | RNE | LINX_RNE，默认 LINX_RNONE | 最近，平局取偶 |
| 001 | RNA | LINX_RNA | 最近，平局远离零 |
| 010 | RTM | LINX_RDN | 向负无穷 |
| 011 | RTP | LINX_RUP | 向正无穷 |
| 100 | RTZ | LINX_RTZ | 向零 |
| 101 | RTO | LINX_RTO | round-to-odd |
| 110 | RHY | — | HiF8 或 E1M2 的混合舍入 |
| 111 | RSR | — | 以显式 U32 Random Tile 提供随机位 |

三位值表示内部舍入模式，模板实参使用库符号。双操作数接口覆盖表中列出库符号的模式。RHY 由内部数值规则选择舍入路径。RSR 需要额外的 Random 源，其 M 布局及有效行与数据源相同，有效列为 ceil(ValidCol/G)，G 由类型配对确定。随机位按原始坐标选择。[转换合同](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/elementwise-tile-tile/format-conversion/TCVT.asl#L5-L40)

同类型 FP16、BF16、FP32 支持 RNE、RNA、RTM、RTP 和 RTZ。FP32 的 1.75 按默认 RNE 得到 FP32 的 2.0，按 RTZ 得到 FP32 的 1.0。有限非整数置 NX，负数舍入到零保留负零。

## C++ 接口

声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`：

```cpp
template <int RMode = LINX_RNONE, typename D, typename S>
void TCVT(D &&dst, S &&src);
```

### 模板参数

| 模板参数 | 含义或约束 | 默认值 / 推导 |
| --- | --- | --- |
| `RMode` | 库侧舍入模式 | `LINX_RNONE` |
| `D` | `dst` 的类型，Local Tile；[Writable](../operand-roles.md#三类参数) | 由实参推导 |
| `S` | `src` 的类型，Local Tile；[Readable](../operand-roles.md#三类参数) | 由实参推导 |

### 参数

| 参数 | 方向 | 含义及单位 | 默认值 |
| --- | --- | --- | --- |
| `dst` | out | 目标，结果存储与布局按本页合同 | 必填 |
| `src` | in | 已定义的输入计算视图 | 必填 |

D/S 分别决定目标/源 dtype；dst(out) 接收转换结果，src(in) 提供已定义数值，无普通参数默认值。

维度选择、计算区域校验及输出元数据遵守[公共有效维度规则](../types.md#有效维度与输出元数据)。

## 示例

以下 M 布局示例的容量按单平面列出。四 Bank 等分分配的总容量为单平面容量的四倍。

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using F32 = Tile<Location::Vec, float, 32, 32, BankDistribution::Contiguous>;
using F16 = Tile<Location::Vec, __half, 32, 32, BankDistribution::Contiguous>;
[[gnu::always_inline]] inline void narrow(F16 &dst, F32 &src) { TCVT(dst, src); }
[[gnu::always_inline]] inline void truncate(F32 &dst, F32 &src) { TCVT<LINX_RTZ>(dst, src); }
```

src 全为 1.75 时 narrow 输出 1.75，truncate 输出 1.0；源已定义，输出独立。

`F32`、`F16` 是[Local Tile](../terms.md#常用术语)类型。

### UE8M0 指数 scale 的双向转换

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace tcvt_e8m0 {
using F32 = VecTileM32<float, 32, 8, BankDistribution::Contiguous>;
using UE8M0 = VecTileM32<__fp8_e8m0, 32, 8, BankDistribution::Contiguous>;
[[gnu::always_inline]] inline void encode(UE8M0 &dst, F32 &src) {
  TCVT<LINX_RDN>(dst, src);
}
[[gnu::always_inline]] inline void decode(F32 &dst, UE8M0 &src) {
  TCVT<LINX_RNE>(dst, src);
}
}
```

两个载体的有效形状均为32×8，物理容量分别为1024B和256B。输入已定义，输出独立。`encode` 的源全为2.0时，目标各元素编码为 `0x80`；`decode` 输入各元素编码为 `0x80` 时输出2.0，两次转换均精确。`encode` 的源为零、负数或NaN时，目标为 `0xff` 并置NV；`decode` 的源为 `0xff` 时输出canonical quiet NaN，该转换不新增NV。状态为sticky，已有状态位继续保留。

### E6M2 与 RCPE6M2

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace tcvt_e6m2 {
using F16 = VecTileM32<__half, 32, 8, BankDistribution::Contiguous>;
using E6M2 = VecTileM32<__fp8_e6m2, 32, 8, BankDistribution::Contiguous>;
using RcpE6M2 = VecTileM32<__fp8_rcpe6m2, 32, 8, BankDistribution::Contiguous>;
[[gnu::always_inline]] inline void encode(E6M2 &dst, F16 &src) {
  TCVT<LINX_RNE>(dst, src);
}
[[gnu::always_inline]] inline void decode(F16 &dst, E6M2 &src) {
  TCVT<LINX_RNE>(dst, src);
}
[[gnu::always_inline]] inline void reciprocal_decode(F16 &dst, RcpE6M2 &src) {
  TCVT<LINX_RNE>(dst, src);
}
}
```

F16容量512B，两种scale载体容量均为256B，均为M32、有效32×8。E6M2编码 `0xc4` 表示2，RCPE6M2相同编码表示1/2。因此 `encode` 输入2.0得到 `0xc4`；`decode` 输入 `0xc4` 得到2.0；`reciprocal_decode` 输入 `0xc4` 得到0.5。这三个值均可精确表示，RCPE6M2按其精确倒数语义进行一次目标舍入。

| 函数与输入 | 结果 | 本次新增状态 |
| --- | --- | --- |
| `encode`，FP16 +0或−0 | `0x00`，表示2^-48 | UF、NX |
| `encode`，FP16 −1 | `0xff` | NV |
| `encode`，FP16 +∞，默认Sat=0 | `0xff` | OF、NX |
| `decode`，`0xff` | FP16 canonical quiet NaN | 无 |
| `reciprocal_decode`，`0xff` | FP16 canonical quiet NaN | 无 |

### 两种 packed 浮点格式

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace tcvt_packed {
using F16 = VecTileM32<__half, 32, 8, BankDistribution::Contiguous>;
using E2M1 = VecTileM32<__fp4_e2m1x2, 32, 8, BankDistribution::Contiguous>;
using E1M2 = VecTileM32<__fp4_e1m2x2, 32, 8, BankDistribution::Contiguous>;
[[gnu::always_inline]] inline void encode_e2m1(E2M1 &dst, F16 &src) {
  TCVT<LINX_RNE>(dst, src);
}
[[gnu::always_inline]] inline void decode_e2m1(F16 &dst, E2M1 &src) {
  TCVT<LINX_RNE>(dst, src);
}
[[gnu::always_inline]] inline void encode_e1m2(E1M2 &dst, F16 &src) {
  TCVT<LINX_RNE>(dst, src);
}
[[gnu::always_inline]] inline void decode_e1m2(F16 &dst, E1M2 &src) {
  TCVT<LINX_RNE>(dst, src);
}
}
```

各载体均为32×8逻辑元素。F16容量512B，两种packed目标容量均为128B，每两个4位元素共享一个byte。输入全为1.0时，E2M1逐元素编码为 `0x2`，E1M2为 `0x4`；成对元素在载体中分别为 `0x22` 与 `0x44`。对应decode函数输出1.0，两次转换均精确。所有函数使用已初始化源和独立输出。

| 编码函数与FP16输入 | 4位元素编码与数值 | 本次新增状态 |
| --- | --- | --- |
| `encode_e2m1`，1.25，RNE | `0x2`，1.0 | NX |
| `encode_e1m2`，1.125，RNE | `0x4`，1.0 | NX |
| 任一编码函数，−0 | `0x8`，−0 | 无 |
| 任一编码函数，quiet NaN | `0x0`，+0 | 无 |
| 任一编码函数，signaling NaN | `0x0`，+0 | NV |

上表给出的编码以单个逻辑元素为单位，相邻元素按packed存储规则组合。特殊格式的类型配对与舍入规则见[数值参考](../numerics.md#tcvt-类型配对)。

### Packed 整数的扩展和截断

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace tcvt_integer {
using S4 = VecTileM32<__int4x2, 32, 8, BankDistribution::Contiguous>;
using S16 = VecTileM32<int16_t, 32, 8, BankDistribution::Contiguous>;
[[gnu::always_inline]] inline void widen(S16 &dst, S4 &src) { TCVT(dst, src); }
[[gnu::always_inline]] inline void narrow(S4 &dst, S16 &src) { TCVT(dst, src); }
}
```

S4/S16的容量分别为128B/512B。`widen` 输入4位编码 `0xf` 时，按有符号−1扩展为S16的 `0xffff`；`narrow` 输入S16的−9（`0xfff7`）时，Sat=0保留低4位，得到 `0x7`，即+7。按整数转换路径，这两个操作不新增数值异常位。

## 类型、布局与容量

Tile 类型与布局的编写（`Tile` 模板参数与 `BLayout` 取值、常用 CUBE 别名、`SharedTile` 与 `global_tensor` 视图）见[公共类型与单位](../types.md)。

源目标 dtype 可以不同，分别推导 Part 物理容量；逻辑有效形状和转换类型配对必须合法。Reader 与 Writer 各自使用相应 Part 的容量及几何。

| 布局 | 必须相同 | 允许不同 |
| --- | --- | --- |
| 普通布局 | 容量推导的物理 Row、Col、有效 R/C | dtype 对应的容量和 packing |
| CUBE_M4/M8/M16/M32 | 逻辑有效 R/C，Local 数值存储 | 各自的 M 布局、物理列数、CELL 数和容量 |

普通布局按物理列数区分容量规则：

- 二次幂列数沿用满容量推导物理行数。窄化到1字节类型时，最小128B分配可能扩大推导行数，应为两侧选择相同物理行列及各自容量。例如FP32→E4M3的1×32有效区，可共同使用4×32物理形状，容量分别512B/128B。
- RowMajor的非二次幂列数 profile 接受FP32、FP16、BF16、E2M1、E1M2，并继续检查类型配对。两侧保留相同物理Rows/Cols；容量只须容纳逐行存储。packed行的末尾半byte属于本行padding，每行分别向整byte取整。库为完整Tile选择容纳存储的最小合法二次幂容量，空余容量保留在逻辑矩形之外。32×17 FP16需要1088B存储、2048B容量；32×17 E2M1需要288B存储、512B容量。

完整Local载体和Reader/Writer的Part均按B.IOT及范围编码的128B..64KiB校验。Reader/Writer还需满足各自子视图与组装几何，非二次幂列数的完整Tile转换示例只验证完整目标分支。

LB0、LB1 分别描述有效列、有效行。Local M 布局按各自 dtype、容量和物理列推导。任一侧使用 4 位类型时，有效列数必须为偶数。

- 源目标 dtype 按类型配对规则选择；UE8M0、E6M2、RCPE6M2、packed 格式各有额外转换规则。特殊格式的完整配对表与默认舍入见[数值参考](../numerics.md#tcvt-类型配对)。
- TCVT 的 source/destination Part 需要按各自 dtype 和物理形状独立推导容量及 SizeCode；推导结果可以相同，例如相同几何的 FP32→S32。Writer 不作为输入，Reader 不作为输出。
- Local 单对象[分配容量](../types.md#local-与-shared-分配容量) 128 B～64 KiB。

## 约束

| 约束的对象 | 条件 |
| --- | --- |
| `dst` | 输出有效区域为本次结果形状，物理容量须容纳结果 |
| `src` | 提供已定义的数值输入 |
| 同名源/目标 | 普通同类型目标与源 alias 时读取完整旧源快照 |
| `RMode` | 所选模式须出现在对应源、目标类型的配对行内 |
| 调用后的 `dst` | 除操作页明确规定库侧元数据更新外，输出对象的库侧维度保持原值，getter 不自动读回硬件形状 |

默认 Pad 为 Null、Sat=0、Canonicalize=0；类型/容量/编码预检后一起发布 payload、状态和描述符。运行时数据异常不保证统一 C++ exception；输出不得与尚需读取的源任意 alias。

本接口同时遵守[比较与类型转换公共规则](../compare-convert-rules.md#tcvt)。该页中的规则与本页声明共同构成调用合同。

编译期已知的类型与常量条件可在实例化时检查；运行时维度、偏移、地址及资源状态由调用者满足相应调用合同，见[类型与调用检查](../types.md#类型与调用检查)。
