---
---
# GM 原子更新与归约：公共规则

**算子声明：** [MGATHER_ADD](isa/MGATHER_ADD.md)、[MGATHER_AND](isa/MGATHER_AND.md)、[MGATHER_CLR](isa/MGATHER_CLR.md)、[MGATHER_DEC](isa/MGATHER_DEC.md)、[MGATHER_EXCH](isa/MGATHER_EXCH.md)、[MGATHER_INC](isa/MGATHER_INC.md)、[MGATHER_MAX](isa/MGATHER_MAX.md)、[MGATHER_MIN](isa/MGATHER_MIN.md)、[MGATHER_OR](isa/MGATHER_OR.md)、[MGATHER_XOR](isa/MGATHER_XOR.md)、[MSCATTER_ADD](isa/MSCATTER_ADD.md)、[MSCATTER_AND](isa/MSCATTER_AND.md)、[MSCATTER_CLR](isa/MSCATTER_CLR.md)、[MSCATTER_DEC](isa/MSCATTER_DEC.md)、[MSCATTER_INC](isa/MSCATTER_INC.md)、[MSCATTER_MAX](isa/MSCATTER_MAX.md)、[MSCATTER_MIN](isa/MSCATTER_MIN.md)、[MSCATTER_OR](isa/MSCATTER_OR.md)、[MSCATTER_POPC](isa/MSCATTER_POPC.md)、[MSCATTER_XOR](isa/MSCATTER_XOR.md)。

头文件 `<common/pto_tileop.hpp>`，命名空间 `pto`。每个有效 lane 对 `base + index[r,c]` 执行一次原子更新。MGATHER 族把观察到的旧值写入 Local 输出；MSCATTER 族仅更新 GM。二者均返回 void，不能将 MSCATTER 当作有旧值输出的接口。比较交换单独见 [MGATHER_CAS](isa/MGATHER_CAS.md)。

## 原子操作选择

索引访存用 B.CATR.AtomicOp 区分普通传输和原子操作。下表中 0 为普通传输，空缺用“—”表示。

| 操作 | MGATHER 返回旧值 | MSCATTER 只更新 GM |
| --- | --- | --- |
| 普通传输 | 0 | 0 |
| CAS | 8 | — |
| EXCH | 9 | — |
| MAX | 10 | 19 |
| MIN | 11 | 20 |
| ADD | 12 | 21 |
| INC | 14 | 22 |
| DEC | 15 | 23 |
| CLR | 16 | 24 |
| OR | 17 | 25 |
| XOR | 18 | 26 |
| POPC | — | 27 |

[选择码定义](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/memory/gm-atom-red-execution.asl) · [指令族与选择码组合](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/block/model/dispatch/tlsu-gm-atom-red.asl#L11-L20) · [规则矩形的 TSTORE 原子更新](isa/TSTORE.md#原子更新的约束)

规则矩形的 TSTORE 原子写回使用独立的 CMode 选择，公开入口为 [TSTORE_ATOMIC_ADD](isa/TSTORE_ATOMIC_ADD.md)、[TSTORE_ATOMIC_MIN](isa/TSTORE_ATOMIC_MIN.md)、[TSTORE_ATOMIC_MAX](isa/TSTORE_ATOMIC_MAX.md)、[TSTORE_ATOMIC_CLR](isa/TSTORE_ATOMIC_CLR.md)、[TSTORE_ATOMIC_AND](isa/TSTORE_ATOMIC_AND.md)、[TSTORE_ATOMIC_OR](isa/TSTORE_ATOMIC_OR.md)、[TSTORE_ATOMIC_XOR](isa/TSTORE_ATOMIC_XOR.md)、[TSTORE_ATOMIC_INC](isa/TSTORE_ATOMIC_INC.md)、[TSTORE_ATOMIC_DEC](isa/TSTORE_ATOMIC_DEC.md)。其中 [TSTORE_ATOMIC_CLR](isa/TSTORE_ATOMIC_CLR.md) 直接按 `old & ~src` 清除 `src` 为 1 的位；`TSTORE_ATOMIC_AND` 是 `old & src` 语义入口，0.60 先按元素位宽对源取反再以 CLR 提交。

## 公共参数合同

| 参数 | 方向/单位 | 要求 |
| --- | --- | --- |
| old | out | MGATHER 独立 Local 结果，dtype 与 value 相同 |
| base | in，字节地址 | uint64_t，本请求的 GM 基址 |
| index | in，字节位移 | Local S/U32 或 S/U64，不自动乘元素宽度 |
| value | in | 每 lane 的更新值；INC/DEC 中为上限 |
| validCol | in，元素数 | 无默认值；静态维度来自类型，动态维度才使用实参 |
| validRow | in，元素数 | 默认 1；静态维度仍来自类型 |
| range | in，闭区间起点包络 | 可选，位于 validCol 后、validRow 前；见 [范围合同](indexed-memory-rules.md#indexedbyterange) |

所有 Tile 为 Local，有效形状一致，M 布局按各自的物理几何独立推导。每个访问满足 payload 自然对齐和读写权限；输入必须已定义。使用独立 old 输出，不依赖输入/输出 alias。各操作的完整声明见页首链接。

## MGATHER_EXCH

payload dtype：U32/U64。原子更新规则：`new = value`。

## MGATHER_MAX / MSCATTER_MAX

payload dtype：S32/S64/U32/U64。原子更新规则：`new = max(old,value)`。

## MGATHER_MIN / MSCATTER_MIN

payload dtype：S32/S64/U32/U64。原子更新规则：`new = min(old,value)`。

## MGATHER_ADD / MSCATTER_ADD

payload dtype：FP16/BF16/FP32/S32/U32/U64。原子更新规则：`new = old + value`。

## MGATHER_INC / MSCATTER_INC

payload dtype：U32。原子更新规则：`new = old >= limit ? 0 : old+1`。

## MGATHER_DEC / MSCATTER_DEC

payload dtype：U32。原子更新规则：`new = (old == 0 || old > limit) ? limit : old-1`。

## MGATHER_CLR / MSCATTER_CLR

payload dtype：U32/U64。原子更新规则：`new = old & ~value`，B.CATR 选择码分别为 16、24。`value` 为清位掩码，`~value` 按 payload 元素位宽取反。U32 中 `old=0xF0`、`value=0xCC` 时得 `0x30`。

## MGATHER_AND / MSCATTER_AND

payload dtype：U32/U64。原子更新规则：`new = old & value`。

0.60 的 MGATHER/MSCATTER 原子操作由 B.CATR 选择操作。ISA 仅提供 CLR，按 `old & ~value` 更新低元素位；库的 [MGATHER_AND](isa/MGATHER_AND.md)/[MSCATTER_AND](isa/MSCATTER_AND.md) 兼容接口先按元素位宽对 `value` 取反，再以 [MGATHER_CLR](isa/MGATHER_CLR.md)/[MSCATTER_CLR](isa/MSCATTER_CLR.md) 的清位形式提交，调用者传入原始 `value`。U32 中 `old=0xF0`、`value=0xCC` 时 AND 得 `0xC0`，直接 CLR 得 `0x30`。

## MGATHER_OR / MSCATTER_OR

payload dtype：U32/U64。原子更新规则：`new = old | value`。

## MGATHER_XOR / MSCATTER_XOR

payload dtype：U32/U64。原子更新规则：`new = old ^ value`。

## MSCATTER_POPC

目标固定为 U32，每个 lane 对其地址贡献 +1；没有 value 参数，也没有旧值输出。重复地址会贡献多次。

## 原子性、顺序与故障

重复地址的 lane 全部执行，以未指定顺序逐个原子更新。old 各项不构成同一时刻的 GM 快照。原子性属于单 lane，各 lane 分别提交更新。没有 memory_order 参数，不能从 C++ memory clobber 推断系统级 C++ 原子同步。

ISA 在提交前探测所有 active lane 的地址/读写权限并保存输入；本请求的探测错误发生在首个原子事件前，不发布旧值。已经提交的其他执行者请求不回滚。非法类型/部分形状有编译期检查；错误地址可能触发架构 fault。

## 示例：累加并取旧值

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using U = Tile<Location::Vec, uint32_t, 1, 32, BankDistribution::Contiguous, BLayout::RowMajor>;
void add_counters(uint32_t *counters, U &offset, U &increment, U &previous) {
  MGATHER_ADD(previous, reinterpret_cast<uint64_t>(counters),
              offset, increment, 32, IndexedByteRange{0,124});
}
```

offset 已初始化为 `4*i`，increment 全为 1，GM 原值全为 7 时，previous 全为 7，GM 更新为 8。若 offset 全为 0，则同一计数器增加 32，各 lane 获得不同旧值，不能假设按下标递增分配。

## Reader / Writer

所有 Local 输入为 Readable；MGATHER（普通索引读）的旧值结果为 Writable，支持 Writer 组装。MGATHER_* 原子族的 old 为独立 Local 结果，其 Writable 角色与 Writer/Reader 分片重载尚未在 `linx-0.60` 落地，`linx-0.60` 的原子入口仅接受普通 Local Tile。MSCATTER 没有 Local 输出。遵守 [索引操作分片合同](indexed-memory-rules.md#reader--writer-分片合同)，包括独立 Part 几何、字节索引、GM 更新与 finish 的关系。

固定依据：[GMAtomicOperationDataTypeLegal、GMReductionOperationDataTypeLegal、GMIncValue、GMDecValue](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/memory/gm-atom-red.asl)、[旧值/输入类型和独立几何](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/tile/model/memory/gm-atom-red-values.asl)。整数更新按 payload 位宽取模；浮点 ADD 按 `GMFloatingAddPTX` 使用相应格式的原子加法数值规则。

旧值输出以默认 Null 填充物理非有效区，写入已定义零位模式；源、索引和目标各自按 dtype 分配物理列及容量。B.DIM 的有效列/行描述本次元素域，B.IOR.RegSrc0 传入 base；带 range 时 RegSrc1/2 选择 Min/Max GPR，省略时两个 selector 为零。
