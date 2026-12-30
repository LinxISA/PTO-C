---
---
# MCOPY_ST

在 GM 与当前 Core 的 Shared Memory 之间按字节搬运 `row_bytes × rows` 矩形区域的写回入口：Shared Memory 写回 GM。对应 ISA 操作 `MCOPY`（`MCOPY.ST`）。反方向读入见 [MCOPY_LD](MCOPY_LD.md)。声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。

## 指令示意图

![MCOPY_ST](../figures/MCOPY_ST.svg)

## 数学语义

对 `0 ≤ r < rows`、`0 ≤ j < row_bytes`：

```
GM[gm_base + r*gm_row_pitch + j]
  = Shared[shared_base + r*shared_row_pitch + j]
```

按字节复制，不做类型转换与舍入。第 r 行从源起点加 r×源行距读取 `row_bytes` 个字节，写到目标起点加 r×目标行距。两个基址均为字节地址，`row_bytes` 与两个行距均以字节为单位；两侧行距可以不同。

## C++ 接口

声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`：

```cpp
inline void MCOPY_ST(uint64_t row_bytes, uint64_t rows, uintptr_t gm_base,
                     uintptr_t shared_base, uint64_t gm_row_pitch,
                     uint64_t shared_row_pitch);
```

### 模板参数

本接口为普通函数，无模板参数；六个函数实参均必填。

### 参数

| 参数 | 方向 | 含义及单位 | 默认值 |
| --- | --- | --- | --- |
| `row_bytes` | in | 每行复制的字节数（`LB0`） | 必填 |
| `rows` | in | 行数（`LB1`） | 必填 |
| `gm_base` | out | GM 侧基址，字节地址 | 必填 |
| `shared_base` | in | Shared Memory 侧基址，字节地址 | 必填 |
| `gm_row_pitch` | in | GM 侧相邻两行起点之间的字节距离 | 必填 |
| `shared_row_pitch` | in | Shared Memory 侧相邻两行起点之间的字节距离 | 必填 |

[MCOPY_LD](MCOPY_LD.md) 与 [MCOPY_ST](MCOPY_ST.md) 的形参列表和寄存器顺序完全相同，均为 GM 侧参数在前、Shared Memory 侧参数在后。方向只由入口名（及对应 ISA 操作的 `B.DATR.C`，`0` 为 LD、`1` 为 ST）选择；实参类型不区分地址空间，交换两侧地址不会在编译期被拒绝，调用者须按参数含义传入合法 GM/Shared 字节地址与行距。

## 示例

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
void store_rect(void *gmOut, uintptr_t sharedBase) {
  MCOPY_ST(32, 4, reinterpret_cast<uintptr_t>(gmOut), sharedBase, 64, 80);
  // 4 行 × 32 字节从 Shared 写回 GM；GM 行距 64 B，Shared 行距 80 B
}
```

接 [MCOPY_LD](MCOPY_LD.md) 的结果：写回后输出 GM 各行起点为 0/64/128/192，有效 128 字节与 Shared 中的数据逐一相等，GM 每行其余 32 字节保持 0xA5 不变。

### 边界核对

按字节复制，无数值边界。绑定或范围非法、源字节不可用或访存失败时，当前步骤不写入目标，也不推进重启位置。

## 类型、布局与容量

| 项目 | 说明 |
| --- | --- |
| 元素类型 | 按字节复制，无元素类型约束；对应 ISA 操作名 `MCOPY` |
| Tile 操作数 | 不绑定 Tile 操作数，不分配 Local Tile 容量 |
| 维度 | `B.DIM` 传入：`LB0 = RowBytes`、`LB1 = Rows`，均须非零 |

## 约束

| 约束的对象 | 条件 |
| --- | --- |
| 操作数绑定 | 六个实参均须显式给出。汇编绑定按 ISA 合同使用两条 `B.IOR`：第一条传 GM 基址、Shared 基址、GM 行距，第二条传 Shared 行距 |
| 范围 | LB0 与 LB1 均须非零；两侧完整访问范围合法，地址计算不得溢出 |
| 常量维度 | 实现若要求常量维度，需用编译期区域参数或常量检查，禁止静默截断 |
| 地址空间 | 调用者须为 `gm_base` 传入合法 GM 字节地址，为 `shared_base` 传入合法 Shared Memory 字节地址。两个基址均为整数地址，类型系统不区分地址空间；参数顺序固定为 GM 在前、Shared 在后，交换两侧地址不会在编译期被拒绝。Shared Memory 按字节地址寻址，不能传入 SharedTile 寄存器号 |
| 失败行为 | 绑定或范围非法、源字节不可用或访存失败时，当前步骤不写入目标，也不推进重启位置 |

绑定、范围和地址空间约束须在搬运启动前按 ISA 合同满足；运行时地址及资源状态由调用者满足相应[调用合同](../types.md#类型与调用检查)。
