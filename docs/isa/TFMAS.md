---
---
# TFMAS

带一个标量的融合乘加：恰好两个 Local Tile 源和一个标量，按数学表达式的顺序传参，逐元素计算 `dst[r,c] = a[r,c] × b[r,c] + c`。三个输入都是 Tile 时使用 [TFMA](TFMA.md)。声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。

## 指令示意图

![TFMAS](../figures/TFMAS.svg)

## 数学语义

对 `0 ≤ r < R`、`0 ≤ c < C`：

```
TFMAS(dst, s, x, y):   dst[r,c] = s      * x[r,c] + y[r,c]
TFMAS(dst, x, s, y):   dst[r,c] = x[r,c] * s      + y[r,c]
TFMAS(dst, x, y, s):   dst[r,c] = x[r,c] * y[r,c] + s
```

标量的实参位置表达计算意图（第一个乘数、第二个乘数或加数），前两种顺序的逐元素结果相同。结果写入新目标，不读取旧 `dst`。

| 标量角色 | C++ 调用 | 逐元素计算 | 标量槽位 |
| --- | --- | --- | --- |
| 第一个乘数 | `TFMAS(dst, s, X, Y)` | `s × X + Y` | 0 |
| 第二个乘数 | `TFMAS(dst, X, s, Y)` | `X × s + Y` | 1 |
| 加数 | `TFMAS(dst, X, Y, s)` | `X × Y + s` | 2 |

绑定次序：标量经 `B.IOR`、Tile 经 `B.IOT`；标量居中（槽位 1）时保留前后两次 Tile 绑定。即使是常量零，标量也按槽位显式经 `B.IOR` 传入。

两个 Tile 源（乘数 `X`、`Y`）可为普通 Local Tile，或与目标兼容的前缀视图（`TREDUCEPREFIXVIEW`）。前缀视图作为源时由 `B.VIEW.SRC` 从所属 `B.IOT` 来源的 CELL 0 读取一个 128 B CELL，不保留其他偏移。目标 `dst` 须为普通 Local Tile，不接受分片范围载体或 `SubTileView`。两个 Tile 源与目标的有效形状及 dtype 相同；动态维度须在调用前设置且不得超过各自容量。

浮点结果执行融合乘加：乘积保持中间精度，最后按目标 numeric profile 舍入一次，不得拆成两条分别舍入的乘法和加法。整数结果按目标位宽取模。

## C++ 接口

声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`：

```cpp
// TFMAS(dst, s, x, y)：标量为第一个乘数
template <typename D, typename X, typename Y>
void TFMAS(D &dst, typename D::DType s, X &x, Y &y);

// TFMAS(dst, x, s, y)：标量为第二个乘数
template <typename D, typename X, typename Y>
void TFMAS(D &dst, X &x, typename D::DType s, Y &y);

// TFMAS(dst, x, y, s)：标量为加数
template <typename D, typename X, typename Y>
void TFMAS(D &dst, X &x, Y &y, typename D::DType s);
```

三个重载按标量所在实参位置选择；`D`、`X`、`Y` 分别独立推导。

### 模板参数

| 模板参数 | 含义或约束 | 默认值 / 推导 |
| --- | --- | --- |
| `D` | `dst` 的类型，普通 Local Tile；[Writable](../operand-roles.md#三类参数)，排除 range 与 SubTileView | 由实参推导 |
| `X` | 第一个 Tile 源的类型；普通 Local Tile 或兼容前缀视图；[Readable](../operand-roles.md#三类参数) | 由实参推导 |
| `Y` | 第二个 Tile 源的类型；普通 Local Tile 或兼容前缀视图；[Readable](../operand-roles.md#三类参数) | 由实参推导 |

`D` 的元素类型仅支持 S16、U16、S32、U32、S64、U64、FP16、BF16、FP32。`X`、`Y` 的元素类型须与 `D` 相同，且须为普通 Local Tile 或兼容前缀视图；两个 Tile 源与目标的有效行数、有效列数须相同（静态值或可兼容的动态值），静态几何不同时须由调用前的有效形状满足。`X`、`Y` 还须满足彼此的有效形状兼容。标量形参类型固定为 `typename D::DType`，不引入独立标量模板参数。

### 参数

| 参数 | 方向 | 含义及单位 | 默认值 |
| --- | --- | --- | --- |
| `dst` | out | 目标，普通 Local Tile；有效形状与两个 Tile 源相同 | 必填 |
| `x`、`y` | in | 两个 Tile 源，可为普通 Local Tile 或兼容前缀视图 | 必填 |
| `s` | in | 标量，按 `typename D::DType` 传值；位于三个重载中恰一个实参位置 | 必填 |

维度选择、计算区域校验及输出元数据遵守[公共有效维度规则](../types.md#有效维度与输出元数据)。

## 示例

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using V = Tile<Location::Vec, float, 8, 8, BankDistribution::Contiguous>;
void example(V &dst, V &x, V &y) {
  float s = 10.0f;
  TFMAS(dst, s, x, y);   // 10*2+3 = 23（槽位 0）
  TFMAS(dst, x, s, y);   // 2*10+3 = 23（槽位 1）
  TFMAS(dst, x, y, s);   // 2*3+10 = 16（槽位 2）
}
```

输入 Tile 已初始化，输出与输入使用不同对象。 x 全为 2、y 全为 3、s 为 10 时，前两种调用得到 23，第三种调用得到 16。

`V` 是元素为 float、形状 8×8 的 [Tile](../terms.md#常用术语)。

### 边界核对

FP32 融合判据：`(1+2⁻²³)×(1−2⁻²³)−1` 的融合结果为 −2⁻⁴⁶，若拆成乘、加两次分别舍入则得 0。整数元素必须有定义；浮点源元素和浮点标量必须具有合法编码。

## 类型、布局与容量

Tile 类型与布局的编写（`Tile` 模板参数与 `BLayout` 取值、常用 CUBE 别名、`SharedTile` 与 `global_tensor` 视图）见[公共类型与单位](../types.md)。

| 元素类型 | 布局 |
| --- | --- |
| S16、U16、S32、U32、S64、U64、FP16、BF16、FP32 | 普通 RowMajor 或持久 Local CUBE_M4/M8/M16/M32，两个 Tile 源与目标的有效形状和操作类型一致 |

- S8、U8、FP64 拒绝。
- Local 单对象[分配容量](../types.md#local-与-shared-分配容量) 128 B～64 KiB。

## 约束

| 约束的对象 | 条件 |
| --- | --- |
| 操作数构成 | 恰好两个 Tile 源和一个标量；两个或三个标量在重载选择阶段拒绝；目标为普通 Local Tile，源为普通 Local Tile 或兼容前缀视图 |
| 形状与类型 | 各源 Tile 和目标的有效形状、运算类型必须相同；目标须有足够容量；标量按 `typename D::DType` 传入 |
| `src`（两个 Tile 源） | 两个源的全部有效元素须已定义 |
| 视图源 | 前缀视图须与目标具有相同行数、列数、有效行列及 BFractal，作为 `B.IOT` 的来源 0 或 1 绑定；标量居中时两次 `B.IOT` 各自只有来源 0 |
| 融合语义 | 浮点不得拆成两条分别舍入的乘法和加法 |
| 失败行为 | 上述检查失败时，在读取源快照前拒绝执行，目标和数值状态保持不变 |
| 调用后的 `dst` | 除操作页明确规定库侧元数据更新外，输出对象的库侧维度保持原值，getter 不自动读回硬件形状 |

输入合法性、definedness、维度、容量和分配检查在发布前完成。[静态非法调用应诊断，动态非法绑定按架构 fault 处理](../elementwise-rules.md#readerwriter-与别名)。

## 实现现状

`linx-0.60` 已公开上述三个重载，接受普通 Local Tile 目标、普通 Local Tile 或兼容 `TREDUCEPREFIXVIEW` 源以及 `typename D::DType` 标量。Writer/Reader 分片重载尚未在 `linx-0.60` 落地，本页接口不接受 Writer 阶段描述或 Reader 片段；模板参数表中的 `Writable`/`Readable` 仅标识计算视图的角色语义。

编译期已知的类型与常量条件可在实例化时检查；运行时维度、偏移、地址及资源状态由调用者满足相应调用合同，见[类型与调用检查](../types.md#类型与调用检查)。
