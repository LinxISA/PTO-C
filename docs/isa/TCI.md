---
---
# TCI

生成序列 `dst[r,c] = s + r*row_step + c*col_step`，`descending` 选择列步长方向（0 递增，1 递减），不读取旧 dst。声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。

## 指令示意图

![TCI](../figures/TCI.svg)

## 数学语义

对 `0 ≤ r < R`、`0 ≤ c < C`：

```
descending = 0: dst[r,c] = s + c
descending = 1: dst[r,c] = s - c
```

三参形式与 `descending` 形式统一写作：

```
dst[r,c] = s + r*row_step + c*col_step
```

`dst(out)` 不需初始化，`s(in)` 是起始值。Local Tile 二参形式省略 `s` 时取 `T{}`，`T` 默认取目标元素类型 `typename D::DType`，`descending` 默认 0；`descending=0` 对应 `(row_step, col_step)=(0,1)`，`descending=1` 对应 `(0,-1)`。三参形式显式传入打包的 `uint64_t steps`：高 32 位为有符号 `RowStep`，低 32 位为有符号 `ColStep`，每个 32 位字只能取 `-1`、`0` 或 `1`（位模式 `0xffffffff`、`0`、`1`），可独立指定行、列方向。Writer 目标重载使用二参形式，`s` 必填。`descending` 是编译期 0 或 1，默认 0。需要任意编译期步长时也可使用 [TCI_2D](TCI_2D.md)；TCI_ROW 等价于步长 (1,0)，TCI_COL 等价于 (0,1)。整数起点按目标宽度解释，结果按目标元素位宽截断回绕。[padding](../terms.md#常用术语) 不作为有效序列。

## C++ 接口

声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`：

```cpp
// Local Tile：显式打包行列步长
template <typename D, typename T>
void TCI(D &dst, T start, uint64_t steps);

// Local Tile：省略 start 时取 T{}，T 默认取目标元素类型
template <typename D, typename T = typename D::DType, int descending = 0>
void TCI(D &dst, T start = T{});

// Writer 阶段描述
template <typename D, typename T, int descending = 0>
void TCI(D &&dst, T s);
```

### 模板参数

| 模板参数 | 含义或约束 | 默认值 / 推导 |
| --- | --- | --- |
| `D` | `dst` 的类型；Local Tile，或 Writer 阶段描述（[Writable](../operand-roles.md#三类参数)） | 由实参推导 |
| `T` | 起始标量类型，须与目标计算元素类型一致；二参 Local Tile 重载默认取 `typename D::DType` | Local Tile 二参重载有默认值；三参及 Writer 重载由实参推导 |
| `descending` | 列步长方向，只能取 0 或 1：0 对应步长 `(0,1)`，1 对应 `(0,-1)` | `0`（三参重载不含此模板参数） |

### 参数

| 参数 | 方向 | 含义及单位 | 默认值 |
| --- | --- | --- | --- |
| `dst` | out | 目标，结果存储与布局按本页合同 | 必填 |
| `start` / `s` | in | 起始标量值，类型与目标计算元素类型一致 | Local Tile 二参重载为 `T{}`；三参及 Writer 重载必填 |
| `steps` | in | 打包的 `uint64_t`：高 32 位有符号 RowStep、低 32 位有符号 ColStep，各取 -1、0 或 1 | 必填（仅三参 Local Tile 重载） |

Local Tile 动态目标须在执行前提供本次有效行列；起点标量须与目标计算元素类型一致。Writer 阶段描述经 `Writable` 目标重载接受，其 Part 须具有正的有效行列并落在 Part 物理行列内；`CUBE_M16` 时还要求 `ValidRow <= 16`。TCI 只写目标，没有 Tile 输入，因此不使用 `Readable`。

维度选择、计算区域校验及输出元数据遵守[公共有效维度规则](../types.md#有效维度与输出元数据)。

## 示例

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using V = Tile<Location::Vec, int32_t, 1, 32, BankDistribution::Contiguous>;
void example(V &dst) {
  TCI(dst, int32_t{10});
  TCI(dst);                    // 默认起点 int32_t{0}
  TCI(dst, int32_t{10}, uint64_t{1} << 32); // RowStep=1, ColStep=0
}
```

输出无需预先初始化。首次调用输出为 10..41；省略起点的调用输出为 0..31；三参调用按打包步长生成序列。

`V` 是[Local Tile](../terms.md#常用术语)类型。

### 边界核对

S32起点INT32_MAX、`descending=0`（步长 {0,1}）时前两项为INT32_MAX、INT32_MIN；`descending=1`（步长 {0,-1}）时前两项为INT32_MAX、2147483646。三参形式同样可传入 {0,0} 等任意合法行列步长组合。

## 类型、布局与容量

Tile 类型与布局的编写（`Tile` 模板参数与 `BLayout` 取值、常用 CUBE 别名、`SharedTile` 与 `global_tensor` 视图）见[公共类型与单位](../types.md)。

| 元素类型 | 目标布局 |
| --- | --- |
| S8、S16、S32、FP16、BF16、FP32 | [Local RowMajor 或 CUBE_M4/M8/M16/M32，有效行数为 1..M，有效列数为 1..Col，M 按目标物理几何推导](../irregular-rules.md#tcitci_2dtci_rowtci_col) |

- 这些操作不访问 GM；GM 索引访问见 IndexedMemory 公共规则。
- Local 单对象[分配容量](../types.md#local-与-shared-分配容量) 128 B～64 KiB。

## 约束

| 约束的对象 | 条件 |
| --- | --- |
| 目标有效维度 | 有效行数为 1..M，有效列数为 1..Col，M 按目标物理几何推导；动态目标须预先提供本次有效行列 |
| `dst` | 输出有效区域为本次结果形状，物理容量须容纳结果；不需初始化 |
| `s` / `start` | 起始标量，类型与目标计算元素类型一致 |
| `steps` | `uint64_t` 高 32 位为 RowStep、低 32 位为 ColStep，每个 32 位字只取 -1、0 或 1 |
| `descending` | 编译期 0 或 1；0 对应列步长 +1（步长 `{0,1}`），1 对应列步长 -1（步长 `{0,-1}`） |
| Writer `CUBE_M16` | Part 的 `ValidRow <= 16`，有效行列须为正并落在 Part 物理行列内 |
| 调用后的 `dst` | 除操作页明确规定库侧元数据更新外，输出对象的库侧维度保持原值，getter 不自动读回硬件形状 |

本接口同时遵守[序列合同](../irregular-rules.md#tcitci_2dtci_rowtci_col)。该页中的规则与本页声明共同构成调用合同。

编译期已知的类型与常量条件可在实例化时检查；运行时维度、偏移、地址及资源状态由调用者满足相应调用合同，见[类型与调用检查](../types.md#类型与调用检查)。
