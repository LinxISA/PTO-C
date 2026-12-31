---
---
# TLG2

逐元素计算 `dst[r,c] = log₂(x)`，其中 x=src[r,c]；结果写入新目标，不读取旧 dst。声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。

## 指令示意图

![TLG2](../figures/TLG2.svg)

## 数学语义

对 `0 ≤ r < R`、`0 ≤ c < C`：

```
dst[r,c] = log2(src[r,c])
```

结果写入新目标，不读取旧 `dst`。

## C++ 接口

声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`：

```cpp
template <PadValue Pad = PadValue::Null, typename D, typename S>
void TLG2(D &&dst, S &&src);
```

### 模板参数

| 模板参数 | 含义或约束 | 默认值 / 推导 |
| --- | --- | --- |
| `Pad` | 有效区域外的填充方式：`PadValue::Zero`（0）、`Max`（1）、`Min`（2）、`Null`（3） | `PadValue::Null` |
| `D` | `dst` 的类型，Local Tile；[Writable](../operand-roles.md#三类参数) | 由实参推导 |
| `S` | `src` 的类型，Local Tile；[Readable](../operand-roles.md#三类参数) | 由实参推导 |

D/S 独立推导输出与输入视图类型；dst 为 out，src 为 in，均无默认实参。有效计算区域来自 src。源目标计算视图的 dtype、形状与布局须匹配。`Pad` 为编译期填充方式，默认 `PadValue::Null`（未定义）；`Zero`、`Max`、`Min` 按所选 dtype 定义有效区域外的物理元素。

### 参数

| 参数 | 方向 | 含义及单位 | 默认值 |
| --- | --- | --- | --- |
| `dst` | out | 目标，结果存储与布局按本页合同 | 必填 |
| `src` | in | 已定义的输入计算视图 | 必填 |

维度选择、计算区域校验及输出元数据遵守[公共有效维度规则](../types.md#有效维度与输出元数据)。

## 示例

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using V = Tile<Location::Vec, float, 8, 8, BankDistribution::Contiguous>;
void example(V &dst, V &src) {
  TLG2(dst, src);
}
```

输入 Tile 已初始化，输出与输入使用不同对象。 src 的前三个有效元素为 0.5、1、8 时，dst 对应为 −1、0、3。

`V` 是元素为 float、形状 8×8 的 [Tile](../terms.md#常用术语)。

### 边界核对

普通输入的结果按默认舍入方式写回原类型；1 得到正零；两种零都得到负无穷并置位 DZ；+∞ 保持不变；负的非零输入产生静默 NaN 并置位 NV；NaN 输入产生规范静默 NaN，信号 NaN 另置位 NV。

## 类型、布局与容量

Tile 类型与布局的编写（`Tile` 模板参数与 `BLayout` 取值、常用 CUBE 别名、`SharedTile` 与 `global_tensor` 视图）见[公共类型与单位](../types.md)。

| 元素类型 | 布局 |
| --- | --- |
| FP16、BF16、FP32 | 普通 RowMajor 或持久 Local CUBE_M4/M8/M16/M32，源与目标一致 |

- 源可使用等位宽的非打包存储载体，指令按运算类型解释位模式，不转换源数据。
- FP64 拒绝。
- Local 单对象[分配容量](../types.md#local-与-shared-分配容量) 128 B～64 KiB。

## 约束

| 约束的对象 | 条件 |
| --- | --- |
| 本次计算区域 | 两轴均须为正，不超过各计算视图的物理行列 |
| `src` | 输入必须已定义。有效区域须覆盖本次计算区域 |
| `dst` | 输出有效区域为本次结果形状，物理容量须容纳结果 |
| 目标与源同名 | 普通目标与源同名时执行 read-old/write-new |
| 调用后的 `dst` | 除操作页明确规定库侧元数据更新外，输出对象的库侧维度保持原值，getter 不自动读回硬件形状 |
| 填充 | `Pad` 编译期选择有效区域外的填充值，默认 `PadValue::Null`（未定义）；`Zero`、`Max`、`Min` 按所选 dtype 定义有效区域外的物理元素 |

输入合法性、definedness、维度、容量和分配检查在发布前完成。[静态非法调用应诊断，动态非法绑定按架构 fault 处理](../elementwise-rules.md#readerwriter-与别名)。

## 实现现状

`linx-0.60` 已公开该操作的普通 Local 重载（声明见 `jcore/sfu.hpp`，经 `<common/pto_tileop.hpp>` 引入），接受满足 `LocalInput` 的源与满足 `LocalOutput` 的目标；目标排除 Shared、分片范围载体与 `SubTileView`。Writer/Reader 分片重载尚未在 `linx-0.60` 落地；本页模板参数表中的 `Writable`/`Readable` 角色为接口设计声明。

编译期已知的类型与常量条件可在实例化时检查；运行时维度、偏移、地址及资源状态由调用者满足相应调用合同，见[类型与调用检查](../types.md#类型与调用检查)。
