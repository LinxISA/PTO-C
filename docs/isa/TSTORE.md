---
---
# TSTORE

把已定义 Local 源的有效矩形写入 [GM](../terms.md#常用术语)；CUBE 源按逻辑元素转换为 GM ND 排列。Shared 源不可直接写回 GM：Normal 区（S1–S23）先经 [TMOV](TMOV.md) 搬运到 Local；Right 区（S24–S31）仅由 FP16 TLOAD 直装、不参与 TMOV，需要写回 GM 的数据应保留在可写回的 Local 中。声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。

## 指令示意图

![TSTORE](../figures/TSTORE.svg)

## 数学语义

普通 RowMajor、非 packed 元素的地址关系为：

```
GM[dst.base + r * row_stride_bytes + c * sizeof(element)] = src[r,c]
```

- `R`、`C` 是 `src` 的有效行数和有效列数，`0 <= r < R`，`0 <= c < C`。
- `dst.base` 是 GM 视图的起始地址，`row_stride_bytes` 是相邻两行起点之间的字节距离，`sizeof(element)` 是单个元素的字节数。

`global_tensor` 构造器的 stride 按**元素**表达，wrapper 的 `GetStrideBytes(3)` 换算为汇编所需**字节**跨度。传入 pitched 子矩阵时不能提前再乘一次元素字节数。访问子区域时按元素指针 `base + row * stride + col` 计算新视图基址并重新构造 `global_tensor`。

写入有效矩形，GM 地址与行距来自 `global_tensor`，写入元素数由有效矩形确定。CUBE 形式按逻辑元素转换到 GM ND 布局；不能把 CUBE 原始 CELL 排列当作普通连续矩阵。GM dtype、可访问范围与源有效矩形必须匹配；不承诺把 padding 写入 GM。传输保留 dtype，不执行算术转换。

## C++ 接口

声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`：

```cpp
// TSTORE(dst, src)：接收 Local 源
template <GlobalMemoryView G, Readable S>
void TSTORE(G &dst, S &&src);
```

仅此一个公开形式。Shared 源不参与重载解析，`SharedReadable` 实参匹配失败；需要写出 Normal 区 Shared 数据时先以 [TMOV](TMOV.md) 搬运到 Local，Right 区数据无 TMOV 出口、写回 GM 应保留 Local 载体。

### 模板参数

| 模板参数 | 含义或约束 | 默认值 / 推导 |
| --- | --- | --- |
| `G` | `dst` 的类型，GM 视图（元素类型、基址和访问属性）；[GlobalMemoryView](../types.md#globalmemoryview) | 由实参推导 |
| `S` | `src` 的类型，Local Tile；[Readable](../operand-roles.md#三类参数) | 由实参推导 |

### 参数

| 参数 | 方向 | 含义及单位 | 默认值 |
| --- | --- | --- | --- |
| `dst` | out（GM 内存） | 可写 GM 视图；其指向的 GM 内存接收结果 | 必填 |
| `src` | in | 已定义的输入计算视图 | 必填 |

该重载接收 Local 源；Normal 区 Shared 数据须先搬运到 Local，Right 区无搬运出口。

## 示例

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using V = Tile<Location::Vec, float, 32, 32, BankDistribution::Contiguous>;
using G = global_tensor<float, RowMajor<32, 32>>;
[[gnu::always_inline]] inline void example(float *output, V &src) {
  G dst(output);
  TSTORE(dst, src);
}
```

`output` 指向可写的 32×32 连续 float 区域，`src` 已定义。`src` 全为 3 时，GM 的 1024 个元素均写为 3。

`V` 是 [Tile](../terms.md#常用术语) 类型。`G` 是可写目标使用的 [GM 视图](../terms.md#常用术语)。

### 故障边界

Shared 值写回 GM：Normal 区（S1–S23）先以 [TMOV](TMOV.md) 搬运到 Local 再调用本操作；Right 区（S24–S31）不参与 TMOV，需要写回 GM 的数据应保留在 Local 中。

## 类型、布局与容量

普通传输按 [TileRegularTLSUDataTypeSupported](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/legality/dtype-layout.asl) 选择 8、16、32 或 64 位载体。

Tile 类型与布局的编写（`Tile` 模板参数与 `BLayout` 取值、常用 CUBE 别名、`SharedTile` 与 `global_tensor` 视图）见[公共类型与单位](../types.md)。

传输 dtype 同 [TLOAD 的类型表](TLOAD.md#类型布局与容量)。Local 支持普通 RowMajor 及合法 M4/M8/M16/M32 转换，b64 按各布局专用规则检查。GM 视图元素行距转换为字节 B.IOR。源只读、目标只写有效矩形，padding 不写回。

| 源的形式 | 可写回的元素类型 | 布局限制 |
| --- | --- | --- |
| Local 源，普通 RowMajor | FP64/32、TF32、HF32、FP16、BF16、HiF8、E4M3、E5M2、E3M2、E2M3、UE8M0；S/U 8、16、32、64 | 普通 RowMajor 传输按普通 TLSU 类型域检查。目标 GM 元素类型与存储源匹配 |
| Local CUBE 源（CubeM4、CubeM8、CubeM16、CubeM32） | 按源目标相同的传输 dtype 搬运，M 布局由容量、物理列和元素位宽推导。64 位元素使用 M32，每列两个 CELL | [Local CUBE 传输类型](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/block/model/dispatch/tlsu-layout-conversion.asl#L11-L26)要求类型同时满足普通 TLSU 与 CUBE 存储规则 |

## 约束

| 约束的对象 | 条件 |
| --- | --- |
| `src` | 已定义 Local 输入；Shared 源不可直接写回 |
| `dst` | 可写 GlobalMemoryView。目标 GM 必须可写，元素类型与存储源匹配 |
| GM 范围 | GM dtype、可访问范围与源有效矩形必须匹配。GM 形状和步长约束仍按本页传输规则检查，不能仅凭满足类型协议省略地址、范围和权限要求 |
| GM 视图 | 构造器须与 Layout 的 DYNAMIC 维度匹配：全静态用单参、单维动态用两参 `(base, stride)`、双维动态用三参 `(base, dynamicRow, dynamicCol)`；静态行距由 `RowMajor<Rows, Cols, RowStride>` 给出，不得小于 cols，视图跨度须有底层存储覆盖 |
| `src` 的来源 | Normal 区 Shared 值经 `TMOV` 落到 Local；Right 区（S24–S31）无 TMOV 出口。本操作不接收 SharedReadable |
| 内存故障 | 普通 `TSTORE` 在首个内存故障处停止，先前完成的写入和事件可保留 |

编译期已知的类型与常量条件可在实例化时检查；运行时维度、偏移、地址及资源状态由调用者满足相应调用合同，见[类型与调用检查](../types.md#类型与调用检查)。

## 原子更新

`TSTORE_ATOMIC_ADD`、`TSTORE_ATOMIC_MIN`、`TSTORE_ATOMIC_MAX`、`TSTORE_ATOMIC_CLR`、`TSTORE_ATOMIC_AND`、`TSTORE_ATOMIC_OR`、`TSTORE_ATOMIC_XOR`、`TSTORE_ATOMIC_INC`、`TSTORE_ATOMIC_DEC` 按规则矩形 GM 地址逐元素原子更新，无 Local 返回值。地址由 GM base、行距和逻辑列计算，不接受 indexed offset。

| 接口 | 每个活动位置以旧 GM 值 `old` 执行 | `src` dtype（GM dtype 相同） |
| --- | --- | --- |
| `TSTORE_ATOMIC_ADD` | `new = old + src` | FP16/BF16/FP32/S32/U32/U64 |
| `TSTORE_ATOMIC_MIN` | `new = min(old, src)` | S32/S64/U32/U64 |
| `TSTORE_ATOMIC_MAX` | `new = max(old, src)` | S32/S64/U32/U64 |
| `TSTORE_ATOMIC_CLR` | `new = old & ~src` | U32/U64 |
| `TSTORE_ATOMIC_AND` | `new = old & src` | U32/U64 |
| `TSTORE_ATOMIC_OR` | `new = old | src` | U32/U64 |
| `TSTORE_ATOMIC_XOR` | `new = old ^ src` | U32/U64 |
| `TSTORE_ATOMIC_INC` | `new = old >= src ? 0 : old + 1` | U32 |
| `TSTORE_ATOMIC_DEC` | `new = (old == 0 || old > src) ? src : old - 1` | U32 |

INC/DEC 的 `src` 表示 limit。`TSTORE_ATOMIC_CLR` 直接以 `src` 为清位掩码，清除 `old` 中 `src` 为 1 的位；`TSTORE_ATOMIC_AND` 按 `old & src` 语义由库先对 `src` 按元素位宽取反（`TNOT`），再调用 `TSTORE_ATOMIC_CLR` 提交，两个入口的调用者均传入原始 `src`。

- 整数 ADD 按目标位宽取模，MIN/MAX 按 dtype 符号比较，位运算仅使用目标有效位。
- INC 以 `src` 为 limit，`old≥limit` 时写 0；DEC 在 `old=0` 或 `old>limit` 时写 limit，否则写 `old−1`。INC 的 limit0 始终写 0，DEC 的 old0 写 limit。
- 浮点 ADD 逐次 RMW 按自身 dtype 使用 RN-even 并保留 subnormal；NaN 或异号无穷相加为 canonical NaN，同为负零得负零，其余精确抵消得正零；不产生数值状态写入。
- 每个 GM 元素独立提交原子更新；重复地址执行多次更新，先后次序不作 lane 顺序保证。输出 `void`，不产生 old Tile。

### 重载

规则地址原子写回见 [TSTORE_ATOMIC_ADD](TSTORE_ATOMIC_ADD.md) 及其同族入口：[TSTORE_ATOMIC_MIN](TSTORE_ATOMIC_MIN.md)、[TSTORE_ATOMIC_MAX](TSTORE_ATOMIC_MAX.md)、[TSTORE_ATOMIC_CLR](TSTORE_ATOMIC_CLR.md)、[TSTORE_ATOMIC_AND](TSTORE_ATOMIC_AND.md)、[TSTORE_ATOMIC_OR](TSTORE_ATOMIC_OR.md)、[TSTORE_ATOMIC_XOR](TSTORE_ATOMIC_XOR.md)、[TSTORE_ATOMIC_INC](TSTORE_ATOMIC_INC.md)、[TSTORE_ATOMIC_DEC](TSTORE_ATOMIC_DEC.md)。

```cpp
template <GlobalMemoryView G, Readable S>
void TSTORE_ATOMIC_ADD(G &dst, S &&src);

template <auto PredInv = false,
          GlobalMemoryView G, Readable S, PredicateReadable P>
void TSTORE_ATOMIC_ADD(G &dst, S &&src, P &&active);
```

| 重载 | `src` | `active` |
| --- | --- | --- |
| Local | Local RowMajor/M4/M8/M16/M32 | 无此参数 |
| 谓词形式 | Local CUBE_M16/M32 | 必填，Local PredicateReadable |

| 模板参数 | 含义或约束 | 默认值 / 推导 |
| --- | --- | --- |
| `G` | GlobalMemoryView 的元素类型、基址和访问属性 | 由实参推导 |
| `S` | 对应函数参数的计算视图类型，约束见声明 | 由实参推导 |
| `PredInv` | 谓词形式：仅接受 `bool` 模板实参且当前只允许 `false`；整型 PE mask 与 `true` 均被拒绝 | `false` |
| `P` | 对应函数参数的计算视图类型，约束见声明 | 由实参推导 |

| 参数 | 协议或存储角色 | 普通 Tile |
| --- | --- | --- |
| `src`（Local） | `Readable` | Local |
| `src`（谓词形式） | `Readable` | Local CUBE_M16/M32 |
| `active`（谓词形式） | `PredicateReadable` | Local CUBE_M16/M32 Predicate |

| 参数 | 方向 | 含义及单位 | 默认值 |
| --- | --- | --- | --- |
| `dst` | 输入（GM 内存读写） | 目标，结果存储与布局按本页合同 | 必填 |
| `src` | 输入 | 已定义的输入计算视图 | 必填 |
| `active` | 输入 | 谓词形式的活动元素输入 | 该重载必填 |

Predicate 的每个有效逻辑位置是一个布尔条件，规则见 [Predicate 类型与分片](../predicate.md)。

### 原子更新的约束

- 普通写回使用 `Canonicalize=0, CMode=0`。原子写回由 B.DATR 的 `Canonicalize=1` 与 CMode 选择，B.CATR 省略或设置 `atom=0`。LB2 表示 GM 物理列数，默认 1，必须覆盖 ValidCol。B.IOR 行距以字节为单位。源的 CELL 排列由 Local 描述符决定。
- 对相同地址的每个活动位置分别执行一次读改写，按实际执行次序取旧值。不同宽度的部分重叠访问会被拒绝。预检失败时本 Core 的本次请求没有原子副作用。首个更新提交后，剩余更新须各完成一次。[指令合同](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/memory-and-data-movement/regular/TSTORE.asl#L35-L59)
- Local 源支持 RowMajor/M4/M8/M16/M32，b64 使用 RowMajor/M32；原子族同样只接收 Local 源。
- `active` 形式只允许 Local CUBE_M16/M32；谓词与源的 BFractal 布局、有效行和有效列必须一致。`PredInv` 仅接受 `bool` 模板实参且当前只允许 `false`；整型 PE mask 与 `true` 均被拒绝。需要反选时在构造谓词时使用互补条件（例如将 `GE` 改为 `LT`）。未活动位置不更新 GM，不做 zero-fill。
- 有效行列来自源计算视图。GM 元素类型与源相同，访问地址须满足该元素的读写权限和对齐。
- 本请求先快照源并探测全部活动地址，成功后逐元素提交原子更新。谓词关闭的位置不访问 GM。一个请求的失败不撤回其他执行者已经提交的更新。
- 同一请求若最后一个活动地址不可写，在首个原子效果前拒绝该请求。

### 原子更新的示例

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using V = Tile<Location::Vec, uint32_t, 1, 32, BankDistribution::Contiguous>;
using G = global_tensor<uint32_t, RowMajor<1, 32>>;
[[gnu::always_inline]] inline void example(uint32_t *memory, V &src) {
  G dst(memory);
  TSTORE_ATOMIC_ADD(dst, src);
}
```

`memory` 指向对齐的 32 个可读写 U32；`src` 已定义；无其他并发访问。各 GM 元素初值为 5、`src` 全为 1 时，每个位置更新为 6。

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using Cube = VecTileM32<uint32_t, 32, 4, BankDistribution::Contiguous>;
using Pred = PredicateTile<Cube>;
using GM = global_tensor<uint32_t, RowMajor<32, 4>>;
[[gnu::always_inline]] inline void selected_rows(uint32_t *memory, Cube &source, Pred &active) {
  GM dst(memory);
  TSTORE_ATOMIC_ADD<false>(dst, source, active);
}
```

调用前将可读写且元素对齐的 `memory[128]` 初始化为 5，`source` 全部有效元素为 1。`active` 由调用者使用 TCMPS 对 U32 M32 输入逐元素与零比较（NE）得到，偶数行全真、奇数行全假。`selected_rows` 仅偶数行变为 6，奇数行保持 5。U32 M32 单平面占 512 B，四 Bank 合计 2048 B，谓词按 PredicateCell 独立推导。当前只允许 `PredInv=false`；需要反选活动集合时，应在构造谓词时使用互补比较条件（例如将 `GE` 改为 `LT`），不能写 `PredInv=true`，该写法会在实例化时被拒绝。
