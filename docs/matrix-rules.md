---
---
# 矩阵、MX 与 GEMV：公共规则

**算子声明：** [TGEMV](isa/TGEMV.md)、[TGEMV_ACC](isa/TGEMV_ACC.md)、[TGEMV_BIAS](isa/TGEMV_BIAS.md)、[TGEMV_MX](isa/TGEMV_MX.md)、[TGEMV_MX_ACC](isa/TGEMV_MX_ACC.md)、[TGEMV_MX_BIAS](isa/TGEMV_MX_BIAS.md)、[TMATMUL](isa/TMATMUL.md)、[TMATMUL_ACC](isa/TMATMUL_ACC.md)、[TMATMUL_BIAS](isa/TMATMUL_BIAS.md)、[TMATMUL_MX](isa/TMATMUL_MX.md)、[TMATMUL_MX_ACC](isa/TMATMUL_MX_ACC.md)、[TMATMUL_MX_BIAS](isa/TMATMUL_MX_BIAS.md)。

头文件 `<common/pto_tileop.hpp>`，命名空间 `pto`。D 始终为新输出；ACC 的 C 为显式已定义输入。完整的 groupM 行分布、左右输入配对、C/D 独立性和 K 分片例子见 [TMATMUL_ACC](isa/TMATMUL_ACC.md)。后处理见 [Options](options.md)。

## 选择操作

`TMATMUL` 及其变体的签名用以下约束区分两个主输入的存储组合。A、B 的布局、类型和分片限制仍按各操作页执行。

| 约束 | A、B 的存储位置 | `groupM` |
| --- | --- | --- |
| `SameMatrixStorage<A, B>` | 均为 Local 或均为 Shared | 不传 |
| `LocalSharedMatrix<A, B>` | A 为 Local，B 为 Shared | 必传 |

| 族 | 初始累加值 | 额外数学输入 |
| --- | --- | --- |
| TMATMUL / TGEMV | 零 | 无 |
| 后缀 _ACC | 显式 C | C 与 D 同有效形状，dtype 为累加类型 |
| 后缀 _BIAS | 零；乘积和完成后再加 Bias | Local 独立 M 布局，逻辑 1×N，dtype 为累加类型 |
| 名称含 _MX | 对 A/B 按 K 分组缩放后乘加 | 由各侧 dtype 决定 scale 是否存在 |

TMATMUL 计算 A[M,K]×B[K,N]；TGEMV 参数先写 mtx 后写 vec，但数学运算是 **vec[1,K]×mtx[K,N]**，D 为 1×N。输入顺序按声明中的 mtx、vec 传入。

## 公共参数

| 名称 | 方向与合同 |
| --- | --- |
| d / dst / 基础 TMATMUL 的 c | out；不读取旧结果；dtype 由 options 决定 |
| ACC 的 c | in；AccType、M×N；与 d 不同 Tile 索引 |
| a / vec | in；Left，M×K / 1×K |
| b / mtx | in；Right 角色，逻辑 K×N；存储可为 Local、Shared Normal（S1–S23）或 Shared Right（S24–S31） |
| bias | in；1×N，沿 M 广播，不能传完整 C 代替 |
| scale_a / sa / svec | in；A/vec 的分组 scale |
| scale_b / sb / smtx | in；B/mtx 的分组 scale |
| options | in；可借用参数及辅助输出，必须存活到调用结束 |
| groupM | in；核级行数 1..128，仅 TMATMUL Local-A/Shared-B 形式；有 options 时位于其后 |
| Attr | 编译期 FixpAttr，默认全零；无 options 形式使用，只能选择不需额外 operand 的设置 |
| ScaleMask | 编译期两位，默认 3；bit0 对应 A/vec scale，bit1 对应 B/mtx scale |

所有数学输入先初始化。输出 padding 不属于数学结果。以下模板参数可由实参推导，默认值逐声明列出；同名 options 和无 options 形式是不同重载。只删去实现 inline attribute，不用宏折叠接口。

## 布局与 dtype

矩阵配对按左右顺序查表。TMATMUL 以 A 为左、B 为右。TGEMV 先传 mtx，查表时以 vec 为左、mtx 为右。Local A、C、D 使用相容的同一 M 布局。Local B 按 K×N 独立推导 M 布局。GEMV 仅 Local，Left 的有效行数为 1；不支持 Shared、transpose 或 CScale。

### 普通矩阵配对

| 左输入 | 可配的右输入 | 累加类型及未转换的 D |
| --- | --- | --- |
| S8 | S8、S4 | S32 |
| FP16 | S8、FP16、S4、E4M3 | FP32 |
| BF16 | S8、BF16、S4、E4M3 | FP32 |
| FP32 | FP32 | FP32 |
| HiF8 | HiF8 | FP32 |
| E4M3 | E4M3、E5M2 | FP32 |
| E5M2 | E4M3、E5M2 | FP32 |

例如 FP16×S8 使用 FP32 累加，S8×S4 使用 S32 累加。[规范配对函数](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/legality/matrix-shape.asl#L25-L45)

### MX 输入配对

| 左输入 | 可配的右输入 | 累加类型及未转换的 D |
| --- | --- | --- |
| FP16 | FP16、E2M1、HiF4 | FP32 |
| BF16 | BF16、E2M1、HiF4 | FP32 |
| HiF4 | E2M1、HiF4 | FP32 |
| E4M3 | E4M3、E5M2、E2M1、HiF4 | FP32 |
| E5M2 | E4M3、E5M2 | FP32 |
| E1M2 | E1M2、E2M1 | FP32 |
| E2M1 | E1M2、E2M1 | FP32 |

[规范配对函数](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/legality/matrix-functions.asl#L61-L92)

### Shared 输入

Shared TMATMUL 只接受 Local-A/Shared-B 或 Shared-A/Shared-B。只有 Normal 主输入可以转置，B 能否转置按存储区域区分（设逻辑 B 为 K×N）：

| B 所在位置 | TransB=0 | TransB=1 |
| --- | --- | --- |
| Local B | 逻辑 K×N | 不支持 |
| Shared Normal（S1–S23） | 存储 [N,K] | 存储 [K,N] |
| Shared Right（S24–S31） | 存储 [N,K]，K 连续 | 不支持 |

Shared A 在 TransA=0 时存 groupM×K，置位后存 K×groupM。打包四位的 Shared 输入要求 K、父 Tile 物理列数和存储有效列数均为偶数；四位 Shared A 转置时 groupM 须为偶数，四位 Shared B 转置时 N 须为偶数。groupM 的 Bank 行分布及尾行见 [TMATMUL_ACC](isa/TMATMUL_ACC.md#groupm-与-bank-的行分布)。

Shared 槽位按数据用途分配：普通值只使用 Normal 区 S1–S23；矩阵 A 只使用 Normal 区（S1–S23），矩阵 B 可用 S1–S31，其中 Right 区 S24–S31 仅作矩阵 B，由 FP16 TLOAD 直装、不参与 TMOV，按 [N,K] 存储且 K 连续、不可转置；Shared-A 形式下 Local A 用 S0 占位。两个主矩阵可在 Normal 区同名，读取同一版本并分别检查形状与转置。Shared ScaleA/ScaleB 均使用 Normal 区（S1–S23），即使 B 位于 Right 区；ScaleB 形状不随主矩阵转置。

### Local 矩阵与四 Bank 行数

| 操作数 | 有效形状 | 布局与范围 |
| --- | --- | --- |
| Local A、C、D | M×K、M×N、M×N | M4、M8、M16、M32 中相同的 M 布局。单平面有效行数以平面高度为上限 |
| Local B | K×N | 独立使用 M4、M8、M16 或 M32。K 是 B 的有效行数，单平面最大为 32 |
| Bias | 1×N | 按自身几何推导 M 布局，库别名 CubeBias 使用 M4 |
| 向量量化参数、PReLU 斜率 | 1×N | U64 M32，每个物理列占两个 CELL |

全 Local 调用中，例如 M=16、K=24、N=8，A 和 D 可用 M16，B 使用 M32。更长的 K 可以按 [K 轴分片](programming-model.md) 逐次累加。矩阵乘还可选用 Shared B，按其描述符校验 K。

四 Bank 路径中，groupM 表示整次调用的有效行总数。Local A 决定每 Bank 高度和有效前缀。本手册的 C++ 接口对 Local A、C、D 用 Rows 表示单 Bank 物理高度，用 ValidRows 表示核级总有效行数，核级总行数由 Local A/Shared B 调用的 groupM 或 Shared A 的逻辑 M 给出（TransA=0 取存储有效行数，TransA=1 取存储有效列数）。以 M16、Contiguous、groupM=20 为例，四个 Bank 分别承担 16、4、0、0 行；Shared B 的 K 仍为每个参与 Bank 共同使用的完整归约长度。Shared A 的结果采用 Contiguous 放置。

[主操作数规则](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/legality/matrix-cube-primary.asl#L3-L50) · [辅助操作数规则](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/legality/matrix-postprocess.asl#L4-L12) · [四 Bank 矩阵乘](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/execution/banked-matrix.asl#L5-L12)

## MX 重载约束

先按 [MX 输入配对](#mx-输入配对) 检查左右类型。`mx_scale_mask_v<Left, Right>` 查询两侧是否需要 scale，bit0 对应左侧，bit1 对应右侧。Shared 取 payload 类型，GEMV 按 `<Vec, Mtx>` 查询。任一类型在 MX 域外时查询值为 -1。

合法配对可选 0（无 scale）、2（仅右侧）或 3（两侧）。例如 FP16×E2M1 取 2，E4M3×E2M1 取 3。完整 Options 形式的 ScaleMask 必须与查询值一致，缺失的槽传 `fixp::NoOperand`。

## MX scale

MX 的 FP16/BF16 路径不带 scale；E4M3/E5M2/E2M1/E1M2 需要 UE8M0 scale，每 32 个 K 元素一组。HiF4 需要 U32 scale，每 64 个 K 元素一组。两侧独立计算 `G=ceil(K/group_size)`，尾组合法。

| scale | Local 物理布局/有效形状 | Shared 物理布局/有效形状 |
| --- | --- | --- |
| A | CUBE_M4/M8/M16/M32，M×G_A | RowMajor，groupM×G_A |
| B | CUBE_M4/M8/M16/M32，N×G_B | RowMajor，N×G_B |

Local scale 按自身几何选用 M4、M8、M16 或 M32，主维有效长度以一个平面高度为上限。Shared scale 使用 Normal 区 S1–S23。

scale 的 Local/Shared 存储必须与对应 primary 相同。Shared scale **不随 TransA/TransB 转置**，转置只影响 primary；TransB 仅对 Normal 区 Shared B 有效。B scale 的语义索引是 [g,n]，物理索引是 [n,g]。以 M32 为例，UE8M0 一个 CELL 为 32×4，U32 为 32×1；先重复 K-group，再重复行/N 块。HiF4 字解释见 [数值与编码](numerics.md)。

无 scale、仅右侧 scale 的公开重载用于符合 dtype 的组合，不能为了省参数删除必要 scale。完整 options 形式的 ScaleMask 必须与类型一致；GEMV 中 bit0 是 vec，虽然 vec 在参数列表后面。缺省 3 仅适合两侧均需 scale 的情况。

## 示例：矩阵乘与列偏置

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using A = CubeTileM16<float, 16, 16, BankDistribution::Contiguous>;
using B = CubeMatrixB<float, 16, 8, BankDistribution::Contiguous>;
using D = CubeAccumulatorM16<float, 16, 8, BankDistribution::Contiguous>;
using Bias = CubeBias<float, 8, BankDistribution::Contiguous>;
[[gnu::always_inline]] inline void product(D &plain, D &biased, A &a, B &b, Bias &bias) {
  TMATMUL(plain, a, b);
  TMATMUL_BIAS(biased, a, b, bias, fixp::keep_acc());
}
```

a/b 全为 1，bias 全为 2 时，plain 每项为 16，biased 每项为 18。输入由调用者初始化。GEMV 将 A 的有效行数设为 1，并改用 `TGEMV(d,mtx,vec)`；其他 N/K 关系不变。

## 更多形状与格式示例

### groupM 大于64的 M32 尾行

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace matrix_group70 {
using A = CubeTileM32<__half, 32, 64, BankDistribution::Contiguous, 70, 35>;
using B = SharedTile<SharedMatrixRight<__half, 8, 64, BankDistribution::Contiguous, 8, 35>>;
using MXA = SharedTile<SharedMatrixLeft<__fp8_e4m3, 128, 64, BankDistribution::Contiguous, 70, 35>>;
using MXB = SharedTile<SharedMatrixRight<__fp8_e4m3, 8, 64, BankDistribution::Contiguous, 8, 35>>;
using SA = SharedTile<Tile<Location::Vec, __fp8_e8m0, 128, 4, BankDistribution::Contiguous, BLayout::RowMajor, 70, 2>>;
using SB = SharedTile<Tile<Location::Vec, __fp8_e8m0, 8, 16, BankDistribution::Contiguous,
                           BLayout::RowMajor, 8, 2>>;
using D = CubeAccumulatorM32<float, 32, 8, BankDistribution::Contiguous, 70, 8>;
using Row = VecTileM32<float, 32, 1, BankDistribution::Contiguous, 70, 1>;
using Bias = CubeBias<float, 8, BankDistribution::Contiguous>;
[[gnu::always_inline]] inline void product(D &dst, Row &row, A &a, B &b) {
  TMATMUL(dst, a, b, fixp::keep_acc().row_max(row), size_t{70});
}
[[gnu::always_inline]] inline void accumulate(D &dst, Row &row, D &c, A &a, B &b) {
  TMATMUL_ACC(dst, c, a, b, fixp::keep_acc().row_max(row), size_t{70});
}
[[gnu::always_inline]] inline void biased(D &dst, Row &row, A &a, B &b, Bias &bias) {
  TMATMUL_BIAS(dst, a, b, bias, fixp::keep_acc().row_max(row), size_t{70});
}
[[gnu::always_inline]] inline void scaled(D &dst, Row &row, MXA &a, SA &sa, MXB &b, SB &sb) {
  TMATMUL_MX(dst, a, sa, b, sb, fixp::keep_acc().row_max(row));
}
[[gnu::always_inline]] inline void scaled_accumulate(D &dst, Row &row, D &c,
                       MXA &a, SA &sa, MXB &b, SB &sb) {
  TMATMUL_MX_ACC(dst, c, a, sa, b, sb,
                 fixp::keep_acc().row_max(row));
}
[[gnu::always_inline]] inline void scaled_biased(D &dst, Row &row, MXA &a, SA &sa,
                   MXB &b, SB &sb, Bias &bias) {
  TMATMUL_MX_BIAS(dst, a, sa, b, sb, bias,
                  fixp::keep_acc().row_max(row));
}
}
```

普通示例用 Local A 显式传入 groupM=70。MX 示例从 Shared MXA 的有效形状 70×35 推导 groupM，Shared SA 有效 70×2，物理 128×4，占 512 B。全部 Shared 输入已发布。D、Row 的核级有效形状为 70×8、70×1，C 与 D 同形。每 Bank 物理高度为 32，有效行为 32/32/6/0，单 Bank 的 Row 占 128 B，D 占 1024 B。

primary有效元素均为1，C/bias均为2。两侧scale第0组为 `0x7f`、第1组为 `0x80`，最后3个K元素使用第二组。普通三个函数的D及Row分别为35/37/37；三个MX函数的数学预期分别为44/46/46。相应操作页还给出groupM=20的16行块、4行尾块及零行Bank例子。

### Packed MX 与 HiF4 的不同组长

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace matrix_scale_formats {
using D = CubeAccumulatorM16<float, 16, 8, BankDistribution::Contiguous>;
using HalfA = CubeTileM16<__half, 16, 32, BankDistribution::Contiguous, 16, 24>;
using PackedB = CubeMatrixB<__fp4_e2m1x2, 32, 8, BankDistribution::Contiguous, 24, 8>;
using E8Scale = VecTileM32<__fp8_e8m0, 32, 4, BankDistribution::Contiguous, 8, 1>;
using HiFA = CubeTileM16<__fp4_hif4x2, 16, 32, BankDistribution::Contiguous, 16, 24>;
using HiFB = CubeMatrixB<__fp4_hif4x2, 32, 8, BankDistribution::Contiguous, 24, 8>;
using HiFScaleA = VecTileM32<uint32_t, 32, 2, BankDistribution::Contiguous, 16, 1>;
using HiFScaleB = VecTileM32<uint32_t, 32, 2, BankDistribution::Contiguous, 8, 1>;
[[gnu::always_inline]] inline void packed(D &dst, HalfA &a, PackedB &b, E8Scale &sb) {
  TMATMUL_MX(dst, a, b, sb, fixp::keep_acc());
}
[[gnu::always_inline]] inline void hif4(D &dst, HiFA &a, HiFScaleA &sa, HiFB &b, HiFScaleB &sb) {
  TMATMUL_MX(dst, a, sa, b, sb, fixp::keep_acc());
}
}
```

`packed` 的 K=24，E2M1 的 1 编码为 0x2。A、B 全为 1，SB 的唯一一组为 UE8M0 的 0x7f（1）。输出为 24，A、B、SB 的单平面容量依次为 1024 B、128 B、128 B。

`hif4` 的 K=24，两侧 HiF4 元素均为 1（编码 0x4）。每个 U32 scale 字为 0x000000c0，低 8 位 E6M2 表示 1，指数增量均为 0。每侧各一组，输出为 24。A、B 的容量分别为 256 B、128 B，SA、SB 各 256 B，有效形状分别为 16×1、8×1。

本节所有输入均已定义，输出独立。带 scale 示例按下文数值规则计算，容量覆盖物理存储，有效形状保留 K 尾组。

## 诊断与分片

K 不匹配、非法角色/存储组合、左右输入配对不合法、缺失 scale、scale 形状错误、后处理与输出 dtype 不匹配必须拒绝。共享输入须已完成发布；完整 bundle 的 schema 检查在消费输入或发布输出前完成。浮点结果按每次调用的 K 累加顺序和舍入规则确定。

K 分片通过完整 C→D 累加链表达：前一调用的 D 作为下一调用的 C。每次调用独立遵守 Shared 发布和 scale 配对规则。见 [操作边界](storage-boundaries.md)。

## Shared packed primary

Shared Matrix有任一4位primary时，K及该packed parent的物理列距均为偶数；TransA保持此条件。M、groupM和N按各自形状合同校验。此条件作用于Shared packed primary，Local packed A搭配非packed Shared B按原Local几何校验。依据[TMATMUL_ACC legality](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/matrix-and-matrix-vector/matrix-matrix/TMATMUL_ACC.asl)。

## 数值规则

基础操作从零开始，ACC 从显式 C 开始。MX 在计算乘积前对各侧输入精确缩放。UE8M0 的 0xff 向乘积传播静默 NaN。按 K 递增顺序计算。浮点乘积先按 FP32 RNE 舍入，再与累加值相加并独立按 FP32 RNE 舍入。浮点 BIAS 在点积后单独执行一次 FP32 RNE 加法。这些步骤丢弃异常标志。整数乘加和偏置加法每步保留低 32 位。RMode 和 Sat 仅控制适用的最终 FPATR 转换。

例如 FP32 ACC 取 K=1，A=1+2⁻²³、B=1−2⁻²³、C=−1。乘积 1−2⁻⁴⁶ 舍入到 1，再加 C 得 +0。[规范计算顺序](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/execution/matrix-scale.asl#L75-L95)

点积完成后按 Options 执行逐元素后处理、最终 D 类型的辅助规约，再一起发布输出与状态。

浮点异常值、渐进下溢和编码规则见[数值参考](numerics.md)。
