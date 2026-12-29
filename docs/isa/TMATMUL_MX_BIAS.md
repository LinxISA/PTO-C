---
---
# TMATMUL_MX_BIAS

以零为初值累加按组缩放后的乘积，在 K 累加完成后加上按列广播的 bias，再执行 options 选定的后处理。声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。

## 指令示意图

![TMATMUL_MX_BIAS](../figures/TMATMUL_MX_BIAS.svg)

## 数学语义

TMATMUL 计算 A[M,K]×B[K,N]。对于逻辑形状为 M×K 的 A 和 K×N 的 B，输出为 M×N，每个输出元素沿 K 维累加乘积。以零为初值累加按组缩放后的乘积，在 K 累加完成后加上按列广播的 bias，再执行 options 选定的后处理。有效输出为 M×N。

从零开始。MX 在计算乘积前对各侧输入精确缩放。UE8M0 的 0xff 向乘积传播静默 NaN。按 K 递增顺序计算。浮点乘积先按 FP32 RNE 舍入，再与累加值相加并独立按 FP32 RNE 舍入。点积结束后加偏置，浮点另做一次 FP32 RNE 加法。随后按 Options 执行逐元素后处理、最终 D 类型的辅助规约，再一起发布输出与状态。不读取旧结果；输出 [padding](../terms.md#常用术语) 不属于数学结果。浮点异常值、渐进下溢和编码规则见[数值参考](../numerics.md)。

## C++ 接口

声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。无 options 重载使用 Attr；需额外后处理操作数时选择 options 重载。带 groupM 重载用于 Local-A/Shared-B 的核级行分配。MX 的 scale 参数按输入 dtype 选择，见 [MX scale](../matrix-rules.md#mx-scale)。

```cpp
template <FixpAttr Attr = FixpAttr{}, typename tile_shape_d,
          typename tile_shape_a, typename tile_shape_sa,
          typename tile_shape_b, typename tile_shape_sb,
          typename tile_shape_bias>
  requires(SameMatrixStorage<tile_shape_a, tile_shape_b> &&
           mx_scale_mask_v<tile_shape_a, tile_shape_b> == 3)
void TMATMUL_MX_BIAS(tile_shape_d &d, tile_shape_a &a,
                     tile_shape_sa &scale_a, tile_shape_b &b,
                     tile_shape_sb &scale_b, tile_shape_bias &bias);

template <FixpAttr Attr = FixpAttr{}, typename tile_shape_d,
          typename tile_shape_a, typename tile_shape_sa,
          typename tile_shape_b, typename tile_shape_sb,
          typename tile_shape_bias>
  requires(LocalSharedMatrix<tile_shape_a, tile_shape_b> &&
           mx_scale_mask_v<tile_shape_a, tile_shape_b> == 3)
void TMATMUL_MX_BIAS(tile_shape_d &d, tile_shape_a &a,
                     tile_shape_sa &scale_a, tile_shape_b &b,
                     tile_shape_sb &scale_b, tile_shape_bias &bias,
                     size_t groupM);

template <int ScaleMask = 3, typename tile_shape_d,
          typename tile_shape_a, typename tile_shape_sa,
          typename tile_shape_b, typename tile_shape_sb,
          typename tile_shape_bias, typename Options>
  requires(SameMatrixStorage<tile_shape_a, tile_shape_b> &&
           mx_scale_mask_v<tile_shape_a, tile_shape_b> == ScaleMask)
void TMATMUL_MX_BIAS(tile_shape_d &d, tile_shape_a &a,
                     tile_shape_sa &scale_a, tile_shape_b &b,
                     tile_shape_sb &scale_b, tile_shape_bias &bias,
                     const Options &options);

template <int ScaleMask = 3, typename tile_shape_d,
          typename tile_shape_a, typename tile_shape_sa,
          typename tile_shape_b, typename tile_shape_sb,
          typename tile_shape_bias, typename Options>
  requires(LocalSharedMatrix<tile_shape_a, tile_shape_b> &&
           mx_scale_mask_v<tile_shape_a, tile_shape_b> == ScaleMask)
void TMATMUL_MX_BIAS(tile_shape_d &d, tile_shape_a &a,
                     tile_shape_sa &scale_a, tile_shape_b &b,
                     tile_shape_sb &scale_b, tile_shape_bias &bias,
                     const Options &options,
                                size_t groupM);

template <typename D, typename A, typename B, typename Bias,
          typename Options>
  requires(SameMatrixStorage<A, B> &&
           mx_scale_mask_v<A, B> == 0)
void TMATMUL_MX_BIAS(D &d, A &a, B &b, Bias &bias,
                                       const Options &options);

template <typename D, typename A, typename B, typename SB,
          typename Bias, typename Options>
  requires(SameMatrixStorage<A, B> &&
           mx_scale_mask_v<A, B> == 2)
void TMATMUL_MX_BIAS(D &d, A &a, B &b, SB &sb, Bias &bias,
                                       const Options &options);

template <FixpAttr Attr = FixpAttr{}, typename D, typename A,
          typename B, typename Bias>
  requires(SameMatrixStorage<A, B> &&
           mx_scale_mask_v<A, B> == 0)
void TMATMUL_MX_BIAS(D &d, A &a, B &b, Bias &bias);

template <FixpAttr Attr = FixpAttr{}, typename D, typename A,
          typename B, typename SB, typename Bias>
  requires(SameMatrixStorage<A, B> &&
           mx_scale_mask_v<A, B> == 2)
void TMATMUL_MX_BIAS(D &d, A &a, B &b, SB &sb, Bias &bias);

// 显式核级行分配；scale 存在性由相应便利重载决定。
template <typename D, typename A, typename B, typename Bias,
          typename Options>
  requires(LocalSharedMatrix<A, B> &&
           mx_scale_mask_v<A, B> == 0)
void TMATMUL_MX_BIAS(D &d, A &a, B &b, Bias &bias,
                                       const Options &options, size_t groupM);

template <typename D, typename A, typename B, typename SB,
          typename Bias, typename Options>
  requires(LocalSharedMatrix<A, B> &&
           mx_scale_mask_v<A, B> == 2)
void TMATMUL_MX_BIAS(D &d, A &a, B &b, SB &sb, Bias &bias,
                                       const Options &options, size_t groupM);

template <FixpAttr Attr = FixpAttr{}, typename D, typename A,
          typename B, typename Bias>
  requires(LocalSharedMatrix<A, B> &&
           mx_scale_mask_v<A, B> == 0)
void TMATMUL_MX_BIAS(D &d, A &a, B &b, Bias &bias, size_t groupM);

template <FixpAttr Attr = FixpAttr{}, typename D, typename A,
          typename B, typename SB, typename Bias>
  requires(LocalSharedMatrix<A, B> &&
           mx_scale_mask_v<A, B> == 2)
void TMATMUL_MX_BIAS(D &d, A &a, B &b, SB &sb, Bias &bias, size_t groupM);
```

### 模板参数

| 模板参数 | 含义或约束 | 默认值 / 推导 |
| --- | --- | --- |
| `Attr` | 不需额外 operand 的 FixpAttr 后处理配置 | `FixpAttr{}` |
| `tile_shape_d` | `d` 的类型，Local 矩阵 Tile | 由实参推导 |
| `tile_shape_a` | `a` 的类型，Local 或 Shared 矩阵 Tile（Left 输入） | 由实参推导 |
| `tile_shape_sa` | Attr 形式为完整 scale Tile；Options 形式按 ScaleMask 使用完整 scale Tile 或 NoOperand | 由实参推导 |
| `tile_shape_b` | `b` 的类型，Local 或 Shared 矩阵 Tile（Right 输入） | 由实参推导 |
| `tile_shape_sb` | Attr 形式为完整 scale Tile；Options 形式按 ScaleMask 使用完整 scale Tile 或 NoOperand | 由实参推导 |
| `tile_shape_bias` | `bias` 的类型，Local 矩阵 Tile | 由实参推导 |
| `ScaleMask` | MX scale 存在位；bit0 为 A/vec，bit1 为 B/mtx | `3` |
| `Options` | 后处理与累加选项类型 | 由实参推导 |
| `D` | `d` 的类型，Local 矩阵 Tile | 由实参推导 |
| `A` | `a` 的类型，Local 或 Shared 矩阵 Tile（Left 输入） | 由实参推导 |
| `B` | `b` 的类型，Local 或 Shared 矩阵 Tile（Right 输入） | 由实参推导 |
| `Bias` | `bias` 的类型，Local 矩阵 Tile | 由实参推导 |
| `SB` | `sb` 的类型，B 侧 scale Tile | 由实参推导 |

### 参数

| 参数 | 方向 | 含义及单位 | 默认值 |
| --- | --- | --- | --- |
| `d` | out | 新结果输出 | 必填 |
| `a` | in | 矩阵 Left 输入，逻辑 M×K | 必填 |
| `scale_a` | in | A 的分组 scale；Options 形式对应位为 0 时填 NoOperand | 必填 |
| `b` | in | 矩阵 Right 输入，逻辑 K×N；Shared 物理排列见矩阵合同 | 必填 |
| `scale_b` | in | B 的分组 scale；Options 形式对应位为 0 时填 NoOperand | 必填 |
| `bias` | in | 按列广播的 Bias 输入 | 必填 |
| `groupM` | in | 核级行数，非单 Bank 行数 | 必填 |
| `options` | in | 后处理及累加选项，字段见 Options | 必填 |
| `sb` | in | B 的分组 scale | 必填 |

表中“必填”适用于包含该参数的重载；按选中重载的参数列表提供实参。

所有重载的输出参数名均为 `d`。`d` 是输出，不读取旧结果，dtype 由 options 决定；`bias` 为按列广播输入。Attr 完整参数形式要求两个 scale 均存在（ScaleMask=3）。Options 完整参数形式中，ScaleMask 的 bit0 对应 A/vec，bit1 对应 B/mtx；置位的槽传完整 scale Tile，清零的槽传 `fixp::NoOperand`。便利重载省略缺失的 scale 参数。实际 scale 的 Local/Shared 存储与对应 primary 一致。具体类型、形状和掩码组合见 [MX 重载约束](../matrix-rules.md#mx-重载约束)。

无 scale、仅右侧 scale 的便利重载分别选择 ScaleMask=0、2；带 groupM 的便利重载使用相同选择规则。省略的 scale 不占用实参位置。groupM 的单位、Local-A/Shared-B 条件及各 Bank 行数分配见[矩阵公共规则](../matrix-rules.md)。这些便利重载属于新库接口设计。

本页各重载按声明接受完整 Left/Right/Acc/Bias/Scale 角色对象，见[三类参数](../operand-roles.md#三类参数)。K 分片使用已完成 C 输入与独立 D 输出形成累加链，对应 [TMATMUL_MX_ACC](TMATMUL_MX_ACC.md)；raw_acc 结果为完整可读 Tile。groupM 指定核级行分配，options 提供后处理及累加控制。布局、dtype 配对、groupM 行分布与累加链见[矩阵公共规则](../matrix-rules.md)，后处理字段见 [Options](../options.md)。


## 示例

### Local 输入与逐重载调用

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace tmatmul_mx_bias_local {
using D = CubeAccumulatorM16<float, 16, 8, BankDistribution::Contiguous, 16, 8>;
using Row = VecTileM16<float, 16, 2, BankDistribution::Contiguous, 16, 1>;
using Bias = CubeBias<float, 8, BankDistribution::Contiguous>;
using A16 = CubeTileM16<__half, 16, 32, BankDistribution::Contiguous, 16, 24>;
using B16 = CubeMatrixB<__half, 32, 8, BankDistribution::Contiguous, 24, 8>;
using A8 = CubeTileM16<__fp8_e4m3, 16, 32, BankDistribution::Contiguous, 16, 24>;
using B4 = CubeMatrixB<__fp4_e2m1x2, 32, 8, BankDistribution::Contiguous, 24, 8>;
using SA = VecTileM32<__fp8_e8m0, 32, 4, BankDistribution::Contiguous, 16, 1>;
using SB = VecTileM32<__fp8_e8m0, 32, 4, BankDistribution::Contiguous, 8, 1>;

[[gnu::always_inline]] inline void scale0(D &by_attr, D &by_options, Row &row, A16 &a, B16 &b, Bias &bias) {
  TMATMUL_MX_BIAS(by_attr, a, b, bias);
  TMATMUL_MX_BIAS(by_options, a, b, bias, fixp::keep_acc().row_max(row));
}

[[gnu::always_inline]] inline void scale2(D &by_attr, D &by_options, Row &row, A16 &a, B4 &b, SB &sb, Bias &bias) {
  TMATMUL_MX_BIAS(by_attr, a, b, sb, bias);
  TMATMUL_MX_BIAS(by_options, a, b, sb, bias, fixp::keep_acc().row_max(row));
}

[[gnu::always_inline]] inline void scale3(D &by_attr, D &by_options, Row &row, A8 &a, SA &sa, B4 &b, SB &sb, Bias &bias) {
  TMATMUL_MX_BIAS(by_attr, a, sa, b, sb, bias);
  TMATMUL_MX_BIAS(by_options, a, sa, b, sb, bias, fixp::keep_acc().row_max(row));
}

[[gnu::always_inline]] inline void explicit_slots0(D &dst, A16 &a, B16 &b, Bias &bias) {
  fixp::NoOperand absent;
  TMATMUL_MX_BIAS<0>(dst, a, absent, b, absent, bias, fixp::keep_acc());
}

[[gnu::always_inline]] inline void explicit_slots2(D &dst, A16 &a, B4 &b, SB &sb, Bias &bias) {
  fixp::NoOperand absent;
  TMATMUL_MX_BIAS<2>(dst, a, absent, b, sb, bias, fixp::keep_acc());
}

}
```

输入的有效 K=24，物理 K=32；有效 M=16、N=8。所有 primary 的有效元素取数值1。需要 scale 的一侧使用一个 UE8M0 组，编码为 0x80（2），覆盖 k=0..23。SA、SB 的单平面物理形状均为 32×4，各占 128 B，有效形状分别为 M×1 和 8×1。bias 的8个有效元素均为2，乘积和完成后加入。所有输入已经定义；各输出与数学输入、另一个输出分配独立对象。Options调用额外输出每行最大值 row，单个 M16 平面占 128 B，逻辑有效形状 M×1；本例各列值相同，因此row等于该行任一D元素。

| 函数 | scale 存在位 | 每个有效输出的数学预期 |
| --- | ---: | --- |
| `scale0` | 0 | 24 × 1 + 2 = 26 |
| `scale2` | 2 | 24 × 2 + 2 = 50 |
| `scale3` | 3 | 24 × 4 + 2 = 98 |

`explicit_slots0/2` 使用同一组输入，结果分别与 `scale0/2` 相同；完整 Options 重载显式提供 `NoOperand` 占位。结果按[矩阵数值规则](../matrix-rules.md#数值规则)计算。

| 声明序号 | 本节调用函数 |
| --- | --- |
| 7 | `scale0` 中的 `by_attr` 调用 |
| 5 | `scale0` 中的 `by_options` 调用 |
| 8 | `scale2` 中的 `by_attr` 调用 |
| 6 | `scale2` 中的 `by_options` 调用 |
| 1 | `scale3` 中的 `by_attr` 调用 |
| 3 | `scale3` 中的 `by_options` 调用 |

`A16`/`A8`、`B16`/`B4`、`D`、`SA`/`SB` 分别表达矩阵左输入、矩阵右输入、累加结果、scale 载体，`Bias` 为按列广播输入，是[Local Tile](../terms.md#常用术语)类型。

### Local A 与 Shared B：显式 groupM

一次调用完成核级 groupM=20 的输出。Bank0/1/2/3 的有效行数依次为 16/4/0/0，物理行块均为 16。D 和 Row 的单 Bank 物理形状分别为 16×8 和 16×2，ValidRows 均为 20，核级有效形状分别为 20×8 和 20×1。Local A 每 Bank 最多 16 行，有效 K 为 34。Local SA 使用 M32 存储，有效形状为 20×2，每行有两组 scale。Shared 输入及其 scale 均须已经发布。Bank2/3 无有效行，D 的对应行号没有可读的有效元素。

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace tmatmul_mx_bias_mixed {
using D = CubeAccumulatorM16<float, 16, 8, BankDistribution::Contiguous, 20, 8>;
using Row = VecTileM16<float, 16, 2, BankDistribution::Contiguous, 20, 1>;
using Bias = CubeBias<float, 8, BankDistribution::Contiguous>;
using A16 = CubeTileM16<__half, 16, 64, BankDistribution::Contiguous, 20, 34>;
using B16 = SharedTile<SharedMatrixRight<__half, 8, 64, BankDistribution::Contiguous, 8, 34>>;
using A8 = CubeTileM16<__fp8_e4m3, 16, 64, BankDistribution::Contiguous, 20, 34>;
using B4 = SharedTile<SharedMatrixRight<__fp4_e2m1x2, 8, 64, BankDistribution::Contiguous, 8, 34>>;
using SA = VecTileM32<__fp8_e8m0, 32, 4, BankDistribution::Contiguous, 20, 2>;
using SB = SharedTile<Tile<Location::Vec, __fp8_e8m0, 8, 16, BankDistribution::Contiguous, BLayout::RowMajor, 8, 2>>;

[[gnu::always_inline]] inline void scale0(D &by_attr, D &by_options, Row &row, A16 &a, B16 &b, Bias &bias) {
  TMATMUL_MX_BIAS(by_attr, a, b, bias, size_t{20});
  TMATMUL_MX_BIAS(by_options, a, b, bias, fixp::keep_acc().row_max(row), size_t{20});
}

[[gnu::always_inline]] inline void scale2(D &by_attr, D &by_options, Row &row, A16 &a, B4 &b, SB &sb, Bias &bias) {
  TMATMUL_MX_BIAS(by_attr, a, b, sb, bias, size_t{20});
  TMATMUL_MX_BIAS(by_options, a, b, sb, bias, fixp::keep_acc().row_max(row), size_t{20});
}

[[gnu::always_inline]] inline void scale3(D &by_attr, D &by_options, Row &row, A8 &a, SA &sa, B4 &b, SB &sb, Bias &bias) {
  TMATMUL_MX_BIAS(by_attr, a, sa, b, sb, bias, size_t{20});
  TMATMUL_MX_BIAS(by_options, a, sa, b, sb, bias, fixp::keep_acc().row_max(row), size_t{20});
}

[[gnu::always_inline]] inline void explicit_slots0(D &dst, A16 &a, B16 &b, Bias &bias) {
  fixp::NoOperand absent;
  TMATMUL_MX_BIAS<0>(dst, a, absent, b, absent, bias, fixp::keep_acc(), size_t{20});
}

[[gnu::always_inline]] inline void explicit_slots2(D &dst, A16 &a, B4 &b, SB &sb, Bias &bias) {
  fixp::NoOperand absent;
  TMATMUL_MX_BIAS<2>(dst, a, absent, b, sb, bias, fixp::keep_acc(), size_t{20});
}

}
```

Shared B 按 N×K 存储，有效8×34、物理8×64；所有 primary 的有效元素取数值1。每侧需要 scale 时，第0组用 UE8M0 `0x7f`（1），第1组用 `0x80`（2）。两组分别覆盖 k=0..31 和 k=32..33。Local SA 单平面物理 32×4=128 B，有效 20×2；Shared SB物理8×16=128B、有效8×2。bias 的8个有效元素均为2，乘积和完成后加入。所有输入已经定义；各输出与数学输入、另一个输出分配独立对象。Options调用额外输出每行最大值 row，单个 M16 平面占 128 B，逻辑有效形状 M×1；本例各列值相同，因此row等于该行任一D元素。

| 函数 | scale 存在位 | 每个有效输出的数学预期 |
| --- | ---: | --- |
| `scale0` | 0 | 32 + 2 × 1 + 2 = 36 |
| `scale2` | 2 | 32 + 2 × 2 + 2 = 38 |
| `scale3` | 3 | 32 + 2 × 4 + 2 = 42 |

`explicit_slots0/2` 使用同一组输入，结果分别与 `scale0/2` 相同；完整 Options 重载显式提供 `NoOperand` 占位。结果按[矩阵数值规则](../matrix-rules.md#数值规则)计算。

| 声明序号 | 本节调用函数 |
| --- | --- |
| 11 | `scale0` 中的 `by_attr` 调用 |
| 9 | `scale0` 中的 `by_options` 调用 |
| 12 | `scale2` 中的 `by_attr` 调用 |
| 10 | `scale2` 中的 `by_options` 调用 |
| 2 | `scale3` 中的 `by_attr` 调用 |
| 4 | `scale3` 中的 `by_options` 调用 |

### Shared A 与 Shared B：推导 groupM

一次调用完成核级 groupM=20 的输出。Bank0/1/2/3 的有效行数依次为 16/4/0/0，物理行块均为 16。D 和 Row 的单 Bank 物理形状分别为 16×8 和 16×2，ValidRows 均为 20，核级有效形状分别为 20×8 和 20×1。Shared 输入及其 scale 均须已经发布。Bank2/3 无有效行，D 的对应行号没有可读的有效元素。

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace tmatmul_mx_bias_shared {
using D = CubeAccumulatorM16<float, 16, 8, BankDistribution::Contiguous, 20, 8>;
using Row = VecTileM16<float, 16, 2, BankDistribution::Contiguous, 20, 1>;
using Bias = CubeBias<float, 8, BankDistribution::Contiguous>;
using A16 = SharedTile<SharedMatrixLeft<__half, 32, 64, BankDistribution::Contiguous, 20, 34>>;
using B16 = SharedTile<SharedMatrixRight<__half, 8, 64, BankDistribution::Contiguous, 8, 34>>;
using A8 = SharedTile<SharedMatrixLeft<__fp8_e4m3, 32, 64, BankDistribution::Contiguous, 20, 34>>;
using B4 = SharedTile<SharedMatrixRight<__fp4_e2m1x2, 8, 64, BankDistribution::Contiguous, 8, 34>>;
using SA = SharedTile<Tile<Location::Vec, __fp8_e8m0, 32, 4, BankDistribution::Contiguous, BLayout::RowMajor, 20, 2>>;
using SB = SharedTile<Tile<Location::Vec, __fp8_e8m0, 8, 16, BankDistribution::Contiguous, BLayout::RowMajor, 8, 2>>;

[[gnu::always_inline]] inline void scale0(D &by_attr, D &by_options, Row &row, A16 &a, B16 &b, Bias &bias) {
  TMATMUL_MX_BIAS(by_attr, a, b, bias);
  TMATMUL_MX_BIAS(by_options, a, b, bias, fixp::keep_acc().row_max(row));
}

[[gnu::always_inline]] inline void scale2(D &by_attr, D &by_options, Row &row, A16 &a, B4 &b, SB &sb, Bias &bias) {
  TMATMUL_MX_BIAS(by_attr, a, b, sb, bias);
  TMATMUL_MX_BIAS(by_options, a, b, sb, bias, fixp::keep_acc().row_max(row));
}

[[gnu::always_inline]] inline void scale3(D &by_attr, D &by_options, Row &row, A8 &a, SA &sa, B4 &b, SB &sb, Bias &bias) {
  TMATMUL_MX_BIAS(by_attr, a, sa, b, sb, bias);
  TMATMUL_MX_BIAS(by_options, a, sa, b, sb, bias, fixp::keep_acc().row_max(row));
}

[[gnu::always_inline]] inline void explicit_slots0(D &dst, A16 &a, B16 &b, Bias &bias) {
  fixp::NoOperand absent;
  TMATMUL_MX_BIAS<0>(dst, a, absent, b, absent, bias, fixp::keep_acc());
}

[[gnu::always_inline]] inline void explicit_slots2(D &dst, A16 &a, B4 &b, SB &sb, Bias &bias) {
  fixp::NoOperand absent;
  TMATMUL_MX_BIAS<2>(dst, a, absent, b, sb, bias, fixp::keep_acc());
}

}
```

Shared B 按 N×K 存储，有效8×34、物理8×64；Shared A 有效20×34、物理32×64；所有 primary 的有效元素取数值1。每侧需要 scale 时，第0组用 UE8M0 `0x7f`（1），第1组用 `0x80`（2）。两组分别覆盖 k=0..31 和 k=32..33。Shared SA物理32×4=128B、有效20×2；Shared SB物理8×16=128B、有效8×2。bias 的8个有效元素均为2，乘积和完成后加入。所有输入已经定义；各输出与数学输入、另一个输出分配独立对象。Options调用额外输出每行最大值 row，单个 M16 平面占 128 B，逻辑有效形状 M×1；本例各列值相同，因此row等于该行任一D元素。

| 函数 | scale 存在位 | 每个有效输出的数学预期 |
| --- | ---: | --- |
| `scale0` | 0 | 32 + 2 × 1 + 2 = 36 |
| `scale2` | 2 | 32 + 2 × 2 + 2 = 38 |
| `scale3` | 3 | 32 + 2 × 4 + 2 = 42 |

`explicit_slots0/2` 使用同一组输入，结果分别与 `scale0/2` 相同；完整 Options 重载显式提供 `NoOperand` 占位。结果按[矩阵数值规则](../matrix-rules.md#数值规则)计算。

| 声明序号 | 本节调用函数 |
| --- | --- |
| 7 | `scale0` 中的 `by_attr` 调用 |
| 5 | `scale0` 中的 `by_options` 调用 |
| 8 | `scale2` 中的 `by_attr` 调用 |
| 6 | `scale2` 中的 `by_options` 调用 |
| 1 | `scale3` 中的 `by_attr` 调用 |
| 3 | `scale3` 中的 `by_options` 调用 |

`B16`/`B4` 为 `SharedTile<SharedMatrixRight<...>>`、`A16`/`A8` 为 `SharedTile<SharedMatrixLeft<...>>`，表达矩阵角色，见[公共类型与单位](../types.md)。

### 后处理与辅助输出

完整的转换、RowMax/GroupMax、CScale、raw_acc、acc_hint、量化和转置函数见[Options 组合示例](../options.md#完整组合示例)。M32 的尾行和其他 scale 格式见[矩阵边界示例](../matrix-rules.md#更多形状与格式示例)。

## 类型、布局与容量

Tile 类型与布局的编写（`Tile` 模板参数与 `BLayout` 取值、常用 CUBE 别名、`SharedTile` 与 `global_tensor` 视图）见[公共类型与单位](../types.md)。

| 操作数 | 物理/有效描述 |
| --- | --- |
| Local A | CUBE_M4/M8/M16/M32，与输出同 M 布局，逻辑 M×K |
| Local B | CUBE_M4/M8/M16/M32，按 B 自身几何推导，逻辑 K×N，不允许 TransB |
| Shared A | 非 boxed RowMajor；TransA=0 为 groupM×K，TransA=1 为 K×groupM |
| Shared B | 非 boxed RowMajor；Normal 区（S1–S23）TransB=0 存 [N,K]、TransB=1 存 [K,N]；Right 区（S24–S31）存 [N,K] 且 K 连续，不支持 TransB |
| A 侧 scale | Local CUBE_M4/M8/M16/M32，有效形状 M×G_A；或与 A 同为 Shared |
| B 侧 scale | Local CUBE_M4/M8/M16/M32，有效形状 N×G_B；或与 B 同为 Shared |
| bias | Local 独立 M 布局，逻辑 1×N，沿 M 广播 |
| `d` | Local CUBE_M4/M8/M16/M32，逻辑 M×N |

A/B 有效 K 必须相同。Local 单平面有效行数至多为该平面高度，四 Bank 形式按各 Bank 的有效行数求和；N/K 还须可由所选 dtype 的 CELL 物理存储承载。Shared 输入必须已经完成 generation 发布。

- MX 的 FP16/BF16 路径不带 scale；E4M3/E5M2/E2M1/E1M2 需要 UE8M0 scale，每 32 个 K 元素一组。HiF4 需要 U32 scale，每 64 个 K 元素一组。两侧独立计算 G=ceil(K/group_size)，尾组合法。
- Local scale 按自身几何选用 M4、M8、M16 或 M32，主维有效长度以一个平面高度为上限。
- scale 的 Local/Shared 存储必须与对应 primary 相同。Shared scale 不随 TransA/TransB 转置，转置只影响 primary；TransB 仅对 Normal 区 Shared B 有效。B scale 的语义索引是 [g,n]，物理索引是 [n,g]。以 M32 为例，UE8M0 一个 CELL 为 32×4，U32 为 32×1；先重复 K-group，再重复行/N 块。
- packed 低精度类型不能按 C++ 的 `sizeof` 推导逻辑元素数。
- Local 单对象[分配容量](../types.md#local-与-shared-分配容量) 128 B～64 KiB；Shared 单对象 128 B～256 KiB。

## 约束

| 约束的对象 | 条件 |
| --- | --- |
| `a`、`b` 的元素类型 | A 为左、B 为右，按[MX 输入配对](../matrix-rules.md#mx-输入配对)逐行选择 |
| `a`、`b` 的有效 K | 必须相同 |
| `a`、`b` 的内容 | 所有数学输入先初始化 |
| `bias` | 按列广播输入，逻辑 1×N，dtype 为累加类型 |
| K 分片 | 使用已完成 C 输入与独立 D 输出形成累加链，见 [TMATMUL_MX_ACC](TMATMUL_MX_ACC.md) |
| MX 查询 | A 为左、B 为右。合法配对的 `mx_scale_mask_v` 取 0（无 scale）、2（仅右侧）或 3（两侧），见 [MX 重载约束](../matrix-rules.md#mx-重载约束) |
| ScaleMask | 完整 Options 形式的 ScaleMask 必须与类型一致；缺省 3 仅适合两侧均需 scale 的情况 |
| scale 槽 | 置位的槽传完整 scale Tile，清零的槽传 `fixp::NoOperand`；无 scale、仅右侧 scale 的公开重载用于符合 dtype 的组合，不能为了省参数删除必要 scale |
| 实际 scale | Local/Shared 存储必须与对应 primary 相同；dtype、布局、存储配对和形状在重载匹配后继续校验 |
| Local `a` | CUBE_M4/M8/M16/M32，与输出同 M 布局；单平面有效行数至多为该平面高度，四 Bank 形式按各 Bank 的有效行数求和 |
| Local `b` | CUBE_M4/M8/M16/M32，按 B 自身几何推导，逻辑 K×N，不允许 TransB |
| Shared `a`、`b` | 非 boxed RowMajor；Shared 输入必须已经完成 generation 发布 |
| `a`、`b` 的存储组合 | Shared TMATMUL 只接受 Local-A/Shared-B 或 Shared-A/Shared-B；Shared A + Local B 不支持 |
| `groupM` | 核级总有效行数 1..128，仅 Local-A/Shared-B 形式；须与 Local A 各 Bank 的有效行数之和一致 |
| 行分布 | D 的有效行按 Bank 行块分布；零行 Bank 没有可读的有效元素 |
| 容量 | A/D 的容量及输入有效区域须覆盖各 Bank 实际参与的计算区域 |
| `d` | 不读取旧结果；各输出与数学输入、另一个输出分配独立对象 |
| `options` 借用的对象 | 可借用参数及辅助输出，必须存活到调用结束 |
| 必须拒绝的调用 | K 不匹配、非法角色/存储组合、左右输入配对不合法、缺失 scale、scale 形状错误、后处理与输出 dtype 不匹配 |
| 检查方式 | 编译期可判定的输入配对、K、布局和 options 冲突由模板检查拒绝；运行时有效维度按本次计算合同校验。运行时地址/Shared 发布错误不统一表现为 C++ 异常 |

本接口同时遵守[Matrix 公共规则](../matrix-rules.md)。该页中的规则与本页声明共同构成调用合同。

编译期已知的类型与常量条件可在实例化时检查；运行时维度、偏移、地址及资源状态由调用者满足相应调用合同，见[类型与调用检查](../types.md#类型与调用检查)。
