---
---
# TCI_2D

生成序列 `dst[r,c] = s+r*row_step+c*col_step`，不读取旧 dst。与 [TCI](TCI.md) 共用同一序列语义，目标支持 Local RowMajor 与 CUBE 载体。声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。

## 指令示意图

![TCI_2D](../figures/TCI_2D.svg)

## 数学语义

对 `0 ≤ r < R`、`0 ≤ c < C`：

```
dst[r,c] = s + r*row_step + c*col_step
```

row_step/col_step 是编译期 -1、0 或 1。dst(out) 不需初始化，s(in) 是起始值，必填。整数起点按目标宽度解释，结果按目标元素位宽取模。[padding](../terms.md#常用术语) 不作为有效序列。

## C++ 接口

声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`：

```cpp
template <typename D, typename T, int row_step, int col_step>
void TCI_2D(D &dst, T s);

// Writer 阶段描述
template <typename D, typename T, int row_step, int col_step>
void TCI_2D(D &&dst, T s);
```

### 模板参数

| 模板参数 | 含义或约束 | 传入方式 |
| --- | --- | --- |
| `D` | Local 目标操作数类型，或 Writer 阶段描述；须满足 [Writable](../operand-roles.md#三类参数)。普通 Tile 左值由实参推导为 `V` | 由实参推导 |
| `T` | 起始标量类型，须与目标计算元素类型一致 | 由实参推导 |
| `row_step` | 行步长，可取 −1、0、1 | 显式指定 |
| `col_step` | 列步长，可取 −1、0、1 | 显式指定 |

`row_step` 和 `col_step` 没有默认值，也无法从函数实参推导。若显式指定模板实参，须按声明顺序写出全部四个模板实参，例如 `TCI_2D<V, int32_t, 1, 1>(dst, int32_t{10})`。

### 参数

| 参数 | 方向 | 含义及单位 | 默认值 |
| --- | --- | --- | --- |
| `dst` | out | 目标，结果存储与布局按本页合同 | 必填 |
| `s` | in | 标量值，类型与声明中的计算元素类型匹配 | 必填 |

动态目标或 Part 须预先提供本次有效行列数。Writer 描述经 `Writable` 目标重载接受，Part 须具有正的有效行列并落在 Part 物理行列内；`CUBE_M16` 时还要求 `ValidRow <= 16`。输出有效维度按目标描述绑定。

维度选择、计算区域校验及输出元数据遵守[公共有效维度规则](../types.md#有效维度与输出元数据)。

## 示例

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using V = CubeTileM16<int32_t, 16, 8, BankDistribution::Contiguous>;
void example(V &dst) {
  TCI_2D<V, int32_t, 1, 1>(dst, int32_t{10});
}
```

`V` 是 [M16 CUBE Tile](../terms.md#常用术语) 的类型别名。示例中的 `dst` 是左值；Local Tile 重载形参为 `D &`，显式指定 `D = V` 即可绑定该左值。

输出无需预先初始化。行步长和列步长均为 1，结果为 `dst[r,c] = 10 + r + c`。

### 边界核对

S32起点INT32_MAX、步长(0,1)，第0行前两项为INT32_MAX、INT32_MIN。

## 类型、布局与容量

Tile 类型与布局的编写（`Tile` 模板参数与 `BLayout` 取值、常用 CUBE 别名、`SharedTile` 与 `global_tensor` 视图）见[公共类型与单位](../types.md)。

| 元素类型 | 目标布局 |
| --- | --- |
| S8、S16、S32、FP16、BF16、FP32 | [Local RowMajor 或 CUBE_M4/M8/M16/M32](../irregular-rules.md#tcitci_2dtci_rowtci_col) |

- [TCI_2D、TCI_ROW、TCI_COL 支持 Local RowMajor 与 CUBE_M4/M8/M16/M32](../irregular-rules.md#tcitci_2dtci_rowtci_col)，同样支持上述六种 dtype。有效行数为 1..M，有效列数为 1..Col，M 按目标物理几何推导。
- 各 M 布局支持表中对应的序列类型。
- 这些操作不访问 GM；GM 索引访问见 IndexedMemory 公共规则。
- Local 单对象[分配容量](../types.md#local-与-shared-分配容量) 128 B～64 KiB。

## 约束

| 约束的对象 | 条件 |
| --- | --- |
| 目标有效维度 | 有效行数为 1..M，有效列数为 1..Col；动态目标须预先提供本次有效行列 |
| `dst` | 输出有效区域为本次结果形状，物理容量须容纳结果；不需初始化 |
| `s` | 起始标量，类型与目标计算元素类型一致 |
| `row_step`、`col_step` | 编译期 -1、0 或 1 |
| Writer `CUBE_M16` | Part 的 `ValidRow <= 16`，有效行列须为正并落在 Part 物理行列内 |
| 调用后的 `dst` | 除操作页明确规定库侧元数据更新外，输出对象的库侧维度保持原值，getter 不自动读回硬件形状 |

本接口同时遵守[序列合同](../irregular-rules.md#tcitci_2dtci_rowtci_col)。该页中的规则与本页声明共同构成调用合同。

编译期已知的类型与常量条件可在实例化时检查；运行时维度、偏移、地址及资源状态由调用者满足相应调用合同，见[类型与调用检查](../types.md#类型与调用检查)。
