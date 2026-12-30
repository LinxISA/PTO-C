---
---
# TIMG2COL

从 GM feature-map 提取卷积窗口，输出 Local CUBE 或 Shared ND。声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`。

## 指令示意图

![TIMG2COL](../figures/TIMG2COL.svg)

## 数学语义

LB0、LB1、LB2 分别绑定 ValidCol、ValidRow、TotalCol。Local 重载以显式 groupRows 或省略时的 dst.ValidRow 作为本次 ValidRow，范围为 1..M。Shared 直接输出与 TIMG2COL_SPART 重载按完整 parent 的有效行列和物理列数提交；Shared Writer 重载按 Writer 分片绑定的有效行列与 parent 物理列数提交，并遵守 `B.VIEW.DST` 阶段协议。

Shared 的 TotalCol 是持久化 ND 行距。Local 的 TotalCol 表示等价 ND 中间矩阵的行距。[Local 目标检查](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/block/model/dispatch/timg2col-execution.asl#L169-L180)按容量、TotalCol 和元素类型推导 M，ValidCol 给出每行实际写入的列数。下例两者均为 16。

### 窗口展开

令元素位宽为 B，`C0 = 256 / B`，`C1 = ceil(Cin / C0)`。支持 8/16/32 位数据时，C0 分别为 32/16/8 个元素。

```text
EffectiveKH = (KH - 1) * dilation_h + 1
EffectiveKW = (KW - 1) * dilation_w + 1
Hout = H + pad_top + pad_bottom < EffectiveKH
       ? 0 : floor((H + pad_top + pad_bottom - EffectiveKH) / stride_h) + 1
Wout = W + pad_left + pad_right < EffectiveKW
       ? 0 : floor((W + pad_left + pad_right - EffectiveKW) / stride_w) + 1
K = KH * KW * C1 * C0
```

输出行按窗口的 `(oh, ow)` 行优先顺序展开；列顺序为 `(kh, kw, c1, c0)`，即 `(((kh*KW + kw)*C1 + c1)*C0 + c0)`。row_start 以窗口为单位，col_start 以展开后的列元素为单位。

窗口访问落在输入 H/W 之外，或通道落在 Cin..C1*C0−1 时，产生定义明确的 raw zero，不访问 GM。有效矩形之外的物理存储尾部不写入、不保证有定义值。目标容量仍须满足布局及 Shared 发布覆盖要求。

## C++ 接口

声明于 `<common/pto_tileop.hpp>`，命名空间 `pto`：

```cpp
struct TIMG2COLParams {
  uint64_t param0 = 0, param1 = 0, param2 = 0;
};

// Local：TIMG2COLParams 形式（无 SourceOrder）
template <typename D, typename G>
void TIMG2COL(D &dst, const G &src, TIMG2COLParams params);

// Local：三参数字形式（SourceOrder 默认 NORM，且仅支持 NORM）
template <LayoutCvtEnum SourceOrder = NORM, typename D, typename G>
void TIMG2COL(D &dst, const G &src,
              uint64_t param0, uint64_t param1, uint64_t param2);

// Local：显式 groupRows 形式（无 SourceOrder）
template <typename D, typename G>
void TIMG2COL(D &dst, const G &src, uint64_t param0, uint64_t param1,
              uint64_t param2, size_t groupRows);

// Shared：Writer 输出形式（SourceOrder 默认 NORM）
template <LayoutCvtEnum SourceOrder = NORM, typename D, typename G>
void TIMG2COL(D &&dst, const G &src, TIMG2COLParams params);

// Shared：直接输出形式（SourceOrder 默认 NORM，src 为非常量引用）
template <LayoutCvtEnum SourceOrder = NORM, typename Shape, typename G>
void TIMG2COL(SharedTile<Shape> &dst, G &src, TIMG2COLParams params);
```

另有 `TIMG2COL_SPART(SharedTile<Shape> &dst, G &src, TIMG2COLParams params)`，模板参数与 Shared 直接输出形式相同（`SourceOrder` 默认 `NORM`，`src` 为非常量引用），以单条 `B.IOS` 发布完整 Shared parent；Shared Writer 分片输出使用上方 `TIMG2COL` 重载。

| 重载 | 输出 | 模板/参数形式 | 本次有效行数 |
| --- | --- | --- | --- |
| Local，TIMG2COLParams | 完整 Local CUBE | 无 `SourceOrder`；`params` | dst 的 ValidRow |
| Local，三参数字 | 完整 Local CUBE | `SourceOrder = NORM`，仅支持 NORM；`param0`、`param1`、`param2` | dst 的 ValidRow |
| Local，显式 groupRows | 完整 Local CUBE | 无 `SourceOrder`；`param0`、`param1`、`param2`、`groupRows` | groupRows |
| Shared，Writer 输出 | Shared Writer Part | `SourceOrder = NORM`（可选 `DN2ND`）；`params` | Writer 分片有效行数 |
| Shared，直接输出 | 完整 SharedTile | `SourceOrder = NORM`（可选 `DN2ND`）；`src` 为非常量引用；`params` | 目标的 ValidRow |
| TIMG2COL_SPART | 完整 SharedTile | `SourceOrder = NORM`（可选 `DN2ND`）；`src` 为非常量引用；`params` | 目标的 ValidRow |

### 模板参数

| 模板参数 | 含义或约束 | 默认值 / 推导 |
| --- | --- | --- |
| `SourceOrder` | GM 图像顺序 NORM=NHWC、DN2ND=NCHW；Local 的 TIMG2COLParams 与 groupRows 重载无此模板参数，三参数字重载仅支持 NORM；Shared Writer、Shared 直接输出与 TIMG2COL_SPART 可选 NORM 或 DN2ND | 带该参数的重载默认 `NORM` |
| `D` | Local 目标 Tile 或 Shared Writer Part 类型 | 由实参推导 |
| `G` | GM 视图的元素类型、基址和访问属性；Shared 直接输出与 TIMG2COL_SPART 的 `src` 形参为非常量 `G &`；[GlobalMemoryView](../types.md#globalmemoryview) | 由实参推导 |
| `Shape` | 完整 Shared 形状类型 | 由实参推导 |

### 参数

| 参数 | 方向 | 含义及单位 | 默认值 |
| --- | --- | --- | --- |
| `dst` | out | 目标，结果存储与布局按本页合同 | 必填 |
| `src` | in | 已定义源或可读 GM 视图，依重载；Shared 直接输出与 TIMG2COL_SPART 形参为非常量引用 | 必填 |
| `param0` | in | TIMG2COL 输入与核形状参数字 | 必填 |
| `param1` | in | TIMG2COL padding、stride、dilation 参数字 | 必填 |
| `param2` | in | TIMG2COL 窗口/列起点参数字 | 必填 |
| `groupRows` | in | TIMG2COL 本次输出行数，元素单位 | 必填 |
| `params` | in | TIMG2COL 三个参数字的集合 | 必填 |

表中“必填”适用于声明中包含该参数的重载。

### 参数字

| 字 | 位段 | 字段与范围 |
| --- | --- | --- |
| param0 | 15:0 / 31:16 / 47:32 | input_h / input_w / cin，各 1..65535 |
| param0 | 55:48 / 63:56 | kernel_h / kernel_w，各 1..255 |
| param1 | 7:0 / 15:8 / 23:16 / 31:24 | pad_top / left / bottom / right，各 0..255 |
| param1 | 36:32 / 41:37 | dilation_h / w，各 1..31 |
| param1 | 47:42 / 53:48 | stride_h / w，各 1..63 |
| param1 | 54 / 58:55 / 62:59 / 63 | 保留位 / ParamVersion / ExtensionClass / 保留位，基础合同全部为 0 |
| param2 | 31:0 / 63:32 | row_start / col_start，各 0..2^32−1 |

D 在 Local 重载中必须是完整 Local CUBE，在 Shared Writer 重载中须为 Writer Part；`Shape` 是完整 Shared RowMajor 的形状类型。块内绑定从 BSTART.TLS TIMG2COL 起：连续两条只提供源的 B.IOR，第一条绑定 GM 基址并补两个零，第二条依次绑定三个参数字；目标由一条 B.IOS（Shared）或 B.IOT（Local）绑定。宏汇编签名显式列出 Param0GPR 与 Param1GPR，执行时第二条 B.IOR 还读取提供 row_start、col_start 的第三源；C++ 接口的 `param2` 对应该源。

`SourceOrder` 指定 GM 存储顺序：NORM 表示 NHWC，DN2ND 表示 NCHW。库按源顺序选择 ISA 布局码，映射见[类型、布局与容量](#类型布局与容量)。Local 形式仅支持 NORM：三参数字重载对非 NORM 的 `SourceOrder` 进行编译期拒绝，TIMG2COLParams 与 groupRows 重载没有 `SourceOrder` 模板参数；DN2ND 仅 Shared 输出（Writer、直接输出与 TIMG2COL_SPART）支持。

## 示例

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using D = CubeTileM16<__half, 16, 16, BankDistribution::Contiguous>;
using G = global_tensor<__half, RowMajor<20, 16>>;
[[gnu::always_inline]] inline void example(D &dst, __half *image) {
  G src(image);
  constexpr uint64_t p0 = uint64_t{4} | (uint64_t{5} << 16)
    | (uint64_t{16} << 32) | (uint64_t{1} << 48) | (uint64_t{1} << 56);
  constexpr uint64_t p1 = (uint64_t{1} << 32) | (uint64_t{1} << 37)
    | (uint64_t{1} << 42) | (uint64_t{1} << 48);
  constexpr uint64_t p2 = 0;
  TIMG2COL(dst, src, p0, p1, p2, 16);
}
```

输入是连续 FP16 NHWC 4×5×16，卷积核 1×1，stride=dilation=1，无 padding。`p2=0` 从窗口 0、列 0 开始，`groupRows=16` 取前 16 个窗口。

`D` 是 16×16 的 [Local Tile](../terms.md#常用术语)，`G` 是 [GM](../terms.md#常用术语) 的 `global_tensor` 视图。

### 隐式行数与尾片消费

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using Local = CubeTileM16<__half, 16, 16, BankDistribution::Contiguous>;
using Image = global_tensor<__half, RowMajor<20, 16>>;
using Output = global_tensor<__half, RowMajor<4, 16>>;
constexpr TIMG2COLParams image_params() {
  return {uint64_t{4} | (uint64_t{5} << 16) | (uint64_t{16} << 32)
            | (uint64_t{1} << 48) | (uint64_t{1} << 56),
          (uint64_t{1} << 32) | (uint64_t{1} << 37)
            | (uint64_t{1} << 42) | (uint64_t{1} << 48), 0};
}
[[gnu::always_inline]] inline void implicit_rows(Local &dst, __half *image) {
  Image src(image);
  auto p = image_params();
  TIMG2COL(dst, src, p.param0, p.param1, p.param2);
}
[[gnu::always_inline]] inline void tail_to_gm(Local &dst, __half *image, __half *output) {
  Image src(image);
  auto p = image_params();
  TIMG2COL(dst, src, p.param0, p.param1, uint64_t{16}, size_t{4});
  TileReader<Local> reader(dst);
  Output out(output + 16 * 16);
  TSTORE(out, reader.read<Local>(0, 4, 16));
}
```

输入同上，所有源元素已定义。`implicit_rows` 取前 16 个窗口。`tail_to_gm` 将 param2 的低 32 位设为 16，从窗口 16 开始取 4 行。输出缓冲区共 320 个 FP16 元素，TSTORE 写入第 16 至 19 行，其余行保持原值。

### Shared 单次发布

```cpp
#include <common/pto_tileop.hpp>
using namespace pto;
using ParentShape = Tile<Location::Vec, __half, 32, 16, BankDistribution::Contiguous,
                         BLayout::RowMajor, 20, 16>;
using Shared = SharedTile<ParentShape>;
using ImageView = global_tensor<__half, RowMajor<20, 16>>;
[[gnu::always_inline]] inline void publish_shared(Shared &dst, __half *image, TIMG2COLParams params) {
  ImageView src(image);
  TIMG2COL<NORM>(dst, src, params);
}
```

params由前例image_params()构造。一次调用读取 GM 并发布完整 parent：Shared 有效 20×16 逐元素等于输入，其余物理尾部保持未定义；parent 物理容量 1024 B。函数按内联设备代码使用，dst 的消费遵守发布/就绪合同。输入同前例。params.param1置bit54时，参数预检拒绝；col_start=1不满足FP16的C0=16要求。

## 类型、布局与容量

Tile 类型与布局的编写（`Tile` 模板参数与 `BLayout` 取值、常用 CUBE 别名、`SharedTile` 与 `global_tensor` 视图）见[公共类型与单位](../types.md)。

GM 与目标 dtype 匹配，支持 FP32、TF32、HF32、FP16、BF16、HiF8、E4M3、E5M2、UE8M0、S/U8/16/32。源顺序与目标布局按下表映射到 ISA 布局码。

| SourceOrder | GM 索引顺序 | Shared ND 或 Local CELL 的布局码 |
| --- | --- | --- |
| NORM | NHWC | NORM |
| DN2ND | NCHW | DN2ND |

目标绑定决定 Shared 或 Local。Local 的 M 由容量、TotalCol 和元素位宽推导。例如 H=W=2、Cin=16 时，坐标 (h=0,w=1,c=0) 在 NCHW 中的元素偏移为 1，在 NHWC 中为 16。[地址计算](https://github.com/PTO-ISA/pto-spec/blob/v0.60.0.0/asl/block/model/dispatch/timg2col-schema.asl#L158-L250)

GM 从 src.base 开始保存一个连续的 H×W×Cin feature-map；NCHW 元素地址索引为 `(c*H+h)*W+w`，NHWC 为 `(h*W+w)*Cin+c`。GM 寻址使用上述连续布局公式。

| 目标 | 本次 ValidRow |
| --- | --- |
| Local M4/M8/M16/M32 | 1..M |
| Shared ND | 1..128，且满足 parent 容量与几何要求 |

- Local 单对象[分配容量](../types.md#local-与-shared-分配容量) 128 B～64 KiB；Shared 单对象 128 B～256 KiB。

## 约束

| 约束的对象 | 条件 |
| --- | --- |
| ValidCol、TotalCol | 均须为 1..65535，且 ValidCol≤TotalCol |
| ValidCol、TotalCol、col_start | 都必须是 C0 的整数倍 |
| row_start、col_start | `row_start + ValidRow <= Hout*Wout` 且 `col_start + ValidCol <= K`，使用足够宽的整数检查，不能回绕 |
| 有效窗口空间 | 为空时不能提交非空输出 |
| GM 与目标 dtype | 匹配 |
| `src` | 输入必须已定义 |
| 目标容量 | 须满足布局及 Shared 发布覆盖要求 |

对超过 M 行的 Local 结果，按窗口行切分。每次将 row_start 增加已处理的窗口数，以剩余行数和 M 的较小值作为 groupRows，保持 col_start 不变。

编译期已知的类型与常量条件可在实例化时检查；运行时维度、偏移、地址及资源状态由调用者满足相应调用合同，见[类型与调用检查](../types.md#类型与调用检查)。
