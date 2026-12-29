---
---
# TMATMUL_BIAS

先从零累加乘积，再按列加上 bias，最后执行 options 选定的后处理。声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。

## 指令示意图

![TMATMUL_BIAS](../figures/TMATMUL_BIAS.svg)

## 数学语义

TMATMUL 计算 A[M,K]×B[K,N]。对于逻辑形状为 M×K 的 A 和 K×N 的 B，输出为 M×N，每个输出元素沿 K 维累加乘积。先从零累加乘积，再按列加上 bias，最后执行 options 选定的后处理。有效输出为 M×N。

从零开始。按 K 递增顺序计算。浮点乘积先按 FP32 RNE 舍入，再与累加值相加并独立按 FP32 RNE 舍入。整数乘加每步保留低 32 位。点积结束后加偏置，浮点另做一次 FP32 RNE 加法。整数偏置加法保留低 32 位。随后按 Options 执行逐元素后处理、最终 D 类型的辅助规约，再一起发布输出与状态。不读取旧结果；输出 [padding](../terms.md#常用术语) 不属于数学结果。浮点异常值、渐进下溢和编码规则见[数值参考](../numerics.md)。

## C++ 接口

声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。无 options 重载使用 Attr；需额外后处理操作数时选择 options 重载。带 groupM 重载用于 Local-A/Shared-B 的核级行分配。

```cpp
template <FixpAttr Attr = FixpAttr{}, typename tile_shape_c,
          typename tile_shape_a, typename tile_shape_b,
          typename tile_shape_bias>
  requires(SameMatrixStorage<tile_shape_a, tile_shape_b>)
void TMATMUL_BIAS(tile_shape_c &c, tile_shape_a &a, tile_shape_b &b,
                  tile_shape_bias &bias);

template <FixpAttr Attr = FixpAttr{}, typename tile_shape_c,
          typename tile_shape_a, typename tile_shape_b,
          typename tile_shape_bias>
  requires(LocalSharedMatrix<tile_shape_a, tile_shape_b>)
void TMATMUL_BIAS(tile_shape_c &c, tile_shape_a &a, tile_shape_b &b,
                  tile_shape_bias &bias, size_t groupM);

template <typename tile_shape_c, typename tile_shape_a,
          typename tile_shape_b, typename tile_shape_bias,
          typename Options>
  requires(SameMatrixStorage<tile_shape_a, tile_shape_b>)
void TMATMUL_BIAS(tile_shape_c &c, tile_shape_a &a, tile_shape_b &b,
                  tile_shape_bias &bias, const Options &options);

template <typename tile_shape_c, typename tile_shape_a,
          typename tile_shape_b, typename tile_shape_bias,
          typename Options>
  requires(LocalSharedMatrix<tile_shape_a, tile_shape_b>)
void TMATMUL_BIAS(tile_shape_c &c, tile_shape_a &a, tile_shape_b &b,
                  tile_shape_bias &bias, const Options &options,
                  size_t groupM);
```

### 模板参数

| 模板参数 | 含义或约束 | 默认值 / 推导 |
| --- | --- | --- |
| `Attr` | 不需额外 operand 的 FixpAttr 后处理配置 | `FixpAttr{}` |
| `tile_shape_c` | `c` 的类型，Local 矩阵 Tile | 由实参推导 |
| `tile_shape_a` | `a` 的类型，Local 或 Shared 矩阵 Tile（Left 输入） | 由实参推导 |
| `tile_shape_b` | `b` 的类型，Local 或 Shared 矩阵 Tile（Right 输入） | 由实参推导 |
| `tile_shape_bias` | `bias` 的类型，Local 矩阵 Tile | 由实参推导 |
| `Options` | 后处理与累加选项类型 | 由实参推导 |

### 参数

| 参数 | 方向 | 含义及单位 | 默认值 |
| --- | --- | --- | --- |
| `c` | out | 新矩阵结果输出 | 必填 |
| `a` | in | 矩阵 Left 输入，逻辑 M×K | 必填 |
| `b` | in | 矩阵 Right 输入，逻辑 K×N；Shared 物理排列见矩阵合同 | 必填 |
| `bias` | in | 按列广播的 Bias 输入 | 必填 |
| `groupM` | in | 核级行数，非单 Bank 行数 | 必填 |
| `options` | in | 后处理及累加选项，字段见 Options | 必填 |

表中“必填”适用于包含该参数的重载；按选中重载的参数列表提供实参。

四个重载的输出参数名均为 `c`。`c` 是输出，不读取旧结果，dtype 由 options 决定；`bias` 为按列广播输入。本页各重载按声明接受完整 Left/Right/Acc/Bias/Scale 角色对象，见[三类参数](../operand-roles.md#三类参数)。K 分片使用已完成 C 输入与独立 D 输出形成累加链，对应 [TMATMUL_ACC](TMATMUL_ACC.md)；raw_acc 结果为完整可读 Tile。groupM 指定核级行分配，options 提供后处理及累加控制。布局、dtype 配对、groupM 行分布与累加链见[矩阵公共规则](../matrix-rules.md)，后处理字段见 [Options](../options.md)。


## 示例

### Local 输入与逐重载调用

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace tmatmul_bias_local {
using D = CubeAccumulatorM16<float, 16, 8, BankDistribution::Contiguous, 16, 8>;
using Row = VecTileM16<float, 16, 2, BankDistribution::Contiguous, 16, 1>;
using Bias = CubeBias<float, 8, BankDistribution::Contiguous>;
using A16 = CubeTileM16<__half, 16, 32, BankDistribution::Contiguous, 16, 24>;
using B16 = CubeMatrixB<__half, 32, 8, BankDistribution::Contiguous, 24, 8>;

[[gnu::always_inline]] inline void product(D &by_attr, D &by_options, Row &row, A16 &a, B16 &b, Bias &bias) {
  TMATMUL_BIAS(by_attr, a, b, bias);
  TMATMUL_BIAS(by_options, a, b, bias, fixp::keep_acc().row_max(row));
}

}
```

输入的有效 K=24，物理 K=32；有效 M=16、N=8。所有 primary 的有效元素取数值1。bias 的8个有效元素均为2，乘积和完成后加入。所有输入已经定义；各输出与数学输入、另一个输出分配独立对象。Options调用额外输出每行最大值 row，单个 M16 平面占 128 B，逻辑有效形状 M×1；本例各列值相同，因此row等于该行任一D元素。

两个输出的每个有效元素均为24 + 2 = 26。以上为库数学合同的预期；示例的声明选择与数值执行验证分别记录。

| 声明序号 | 本节调用函数 |
| --- | --- |
| 1 | `product` 中的 `by_attr` 调用 |
| 3 | `product` 中的 `by_options` 调用 |

`A16`、`B16`、`D` 分别表达矩阵左输入、矩阵右输入、结果输出，`Bias` 为按列广播输入，是[Local Tile](../terms.md#常用术语)类型。

### Local A 与 Shared B：显式 groupM

一次调用完成核级 groupM=20 的输出。Bank0/1/2/3 的有效行数依次为 16/4/0/0，物理行块均为 16。D 和 Row 的单 Bank 物理形状分别为 16×8 和 16×2，ValidRows 均为 20，核级有效形状分别为 20×8 和 20×1。Local A 每 Bank 最多 16 行，有效 K 为 35。Shared 输入及其 scale 均须已经发布。Bank2/3 无有效行，D 的对应行号没有可读的有效元素。

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace tmatmul_bias_mixed {
using D = CubeAccumulatorM16<float, 16, 8, BankDistribution::Contiguous, 20, 8>;
using Row = VecTileM16<float, 16, 2, BankDistribution::Contiguous, 20, 1>;
using Bias = CubeBias<float, 8, BankDistribution::Contiguous>;
using A16 = CubeTileM16<__half, 16, 64, BankDistribution::Contiguous, 20, 35>;
using B16 = SharedTile<SharedMatrixRight<__half, 8, 64, BankDistribution::Contiguous, 8, 35>>;

[[gnu::always_inline]] inline void product(D &by_attr, D &by_options, Row &row, A16 &a, B16 &b, Bias &bias) {
  TMATMUL_BIAS(by_attr, a, b, bias, size_t{20});
  TMATMUL_BIAS(by_options, a, b, bias, fixp::keep_acc().row_max(row), size_t{20});
}

}
```

Shared B 按 N×K 存储，有效8×35、物理8×64；所有 primary 的有效元素取数值1。bias 的8个有效元素均为2，乘积和完成后加入。所有输入已经定义；各输出与数学输入、另一个输出分配独立对象。Options调用额外输出每行最大值 row，单个 M16 平面占 128 B，逻辑有效形状 M×1；本例各列值相同，因此row等于该行任一D元素。

两个输出的每个有效元素均为35 + 2 = 37。以上为库数学合同的预期；示例的声明选择与数值执行验证分别记录。

| 声明序号 | 本节调用函数 |
| --- | --- |
| 2 | `product` 中的 `by_attr` 调用 |
| 4 | `product` 中的 `by_options` 调用 |

### Shared A 与 Shared B：推导 groupM

一次调用完成核级 groupM=20 的输出。Bank0/1/2/3 的有效行数依次为 16/4/0/0，物理行块均为 16。D 和 Row 的单 Bank 物理形状分别为 16×8 和 16×2，ValidRows 均为 20，核级有效形状分别为 20×8 和 20×1。Shared 输入及其 scale 均须已经发布。Bank2/3 无有效行，D 的对应行号没有可读的有效元素。

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
namespace tmatmul_bias_shared {
using D = CubeAccumulatorM16<float, 16, 8, BankDistribution::Contiguous, 20, 8>;
using Row = VecTileM16<float, 16, 2, BankDistribution::Contiguous, 20, 1>;
using Bias = CubeBias<float, 8, BankDistribution::Contiguous>;
using A16 = SharedTile<SharedMatrixLeft<__half, 32, 64, BankDistribution::Contiguous, 20, 35>>;
using B16 = SharedTile<SharedMatrixRight<__half, 8, 64, BankDistribution::Contiguous, 8, 35>>;

[[gnu::always_inline]] inline void product(D &by_attr, D &by_options, Row &row, A16 &a, B16 &b, Bias &bias) {
  TMATMUL_BIAS(by_attr, a, b, bias);
  TMATMUL_BIAS(by_options, a, b, bias, fixp::keep_acc().row_max(row));
}

}
```

Shared B 按 N×K 存储，有效8×35、物理8×64；Shared A 有效20×35、物理32×64；所有 primary 的有效元素取数值1。bias 的8个有效元素均为2，乘积和完成后加入。所有输入已经定义；各输出与数学输入、另一个输出分配独立对象。Options调用额外输出每行最大值 row，单个 M16 平面占 128 B，逻辑有效形状 M×1；本例各列值相同，因此row等于该行任一D元素。

两个输出的每个有效元素均为35 + 2 = 37。以上为库数学合同的预期；示例的声明选择与数值执行验证分别记录。

| 声明序号 | 本节调用函数 |
| --- | --- |
| 1 | `product` 中的 `by_attr` 调用 |
| 3 | `product` 中的 `by_options` 调用 |

`B16` 为 `SharedTile<SharedMatrixRight<...>>`、`A16` 为 `SharedTile<SharedMatrixLeft<...>>`，表达矩阵角色，见[公共类型与单位](../types.md)。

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
| bias | Local 独立 M 布局，逻辑 1×N，沿 M 广播 |
| `c` | Local CUBE_M4/M8/M16/M32，逻辑 M×N |

A/B 有效 K 必须相同。Local 单平面有效行数至多为该平面高度，四 Bank 形式按各 Bank 的有效行数求和；N/K 还须可由所选 dtype 的 CELL 物理存储承载。Shared 输入必须已经完成 generation 发布。

- packed 低精度类型不能按 C++ 的 `sizeof` 推导逻辑元素数。
- Local 单对象[分配容量](../types.md#local-与-shared-分配容量) 128 B～64 KiB；Shared 单对象 128 B～256 KiB。

## 约束

| 约束的对象 | 条件 |
| --- | --- |
| `a`、`b` 的元素类型 | A 为左、B 为右，按[普通矩阵配对](../matrix-rules.md#普通矩阵配对)逐行选择 |
| `a`、`b` 的有效 K | 必须相同 |
| `a`、`b` 的内容 | 所有数学输入先初始化 |
| `bias` | 按列广播输入，逻辑 1×N，dtype 为累加类型 |
| K 分片 | 使用已完成 C 输入与独立 D 输出形成累加链，见 [TMATMUL_ACC](TMATMUL_ACC.md) |
| Local `a` | CUBE_M4/M8/M16/M32，与输出同 M 布局；单平面有效行数至多为该平面高度，四 Bank 形式按各 Bank 的有效行数求和 |
| Local `b` | CUBE_M4/M8/M16/M32，按 B 自身几何推导，逻辑 K×N，不允许 TransB |
| Shared `a`、`b` | 非 boxed RowMajor；Shared 输入必须已经完成 generation 发布 |
| `a`、`b` 的存储组合 | Shared TMATMUL 只接受 Local-A/Shared-B 或 Shared-A/Shared-B；Shared A + Local B 不支持 |
| `groupM` | 核级总有效行数 1..128，仅 Local-A/Shared-B 形式；须与 Local A 各 Bank 的有效行数之和一致 |
| 行分布 | D 的有效行按 Bank 行块分布；零行 Bank 没有可读的有效元素 |
| 容量 | A/D 的容量及输入有效区域须覆盖各 Bank 实际参与的计算区域 |
| `c` | 不读取旧结果；各输出与数学输入、另一个输出分配独立对象 |
| `options` 借用的对象 | 可借用参数及辅助输出，必须存活到调用结束 |
| 必须拒绝的调用 | K 不匹配、非法角色/存储组合、左右输入配对不合法、后处理与输出 dtype 不匹配 |
| 检查方式 | 编译期可判定的输入配对、K、布局和 options 冲突由模板检查拒绝；运行时有效维度按本次计算合同校验。运行时地址/Shared 发布错误不统一表现为 C++ 异常 |

本接口同时遵守[Matrix 公共规则](../matrix-rules.md)。该页中的规则与本页声明共同构成调用合同。

编译期已知的类型与常量条件可在实例化时检查；运行时维度、偏移、地址及资源状态由调用者满足相应调用合同，见[类型与调用检查](../types.md#类型与调用检查)。
