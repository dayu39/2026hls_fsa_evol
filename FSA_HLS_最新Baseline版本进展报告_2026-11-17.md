# FSA_HLS 最新 baseline 版本进展报告

> 核查日期：2026 年 11 月 17 日（北京时间）  
> 仓库：[diego3893/FSA_HLS](https://github.com/diego3893/FSA_HLS)  
> 报告对象：[`opt/split-d-baseline-20261014`](https://github.com/diego3893/FSA_HLS/tree/opt/split-d-baseline-20261014)，提交 [`4a6fe4762f139075c4208d7729f2acf8e7957822`](https://github.com/diego3893/FSA_HLS/commit/4a6fe4762f139075c4208d7729f2acf8e7957822)

## 1. 版本定位与结论

仓库没有名为“baseline”的正式 Release/Tag。按“**以已测 baseline 为起点、且包含目前最新优化代码的远端分支**”理解，目标版本是 `opt/split-d-baseline-20261014`。GitHub 分支列表显示，该分支头为 `4a6fe476`，提交时间为 **2026-10-14 12:18:19（北京时间）**；它从已测基线 [`ebe529be`](https://github.com/diego3893/FSA_HLS/commit/ebe529be6f4d03f855add5f3fe745af9874fa9d4) 派生。仓库同时保留 [`backup/split-d-pre-baseline-20261014`](https://github.com/diego3893/FSA_HLS/tree/backup/split-d-pre-baseline-20261014)（改动前备份，`68638e3`）及 [`fsa_split_D`](https://github.com/diego3893/FSA_HLS/tree/fsa_split_D)（旧主工作线，`52613ef`）。三者用途不同，不能把备份分支当作本轮优化结果。[项目状态记录](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/PROJECT_CONTEXT.md)

**当前最准确的进展判断：**第 1 轮 PE 算术精简已在 16×16/head128 配置下通过官方 Vitis HLS CSim 和 CSynth，顶层 LUT 估算比 baseline 减少 **160,660（13.24%）**，但 PV 关键循环仍为 **10,888 周期**，尚无实质性能提升。最新提交 `4a6fe476` 增加了第 2 轮 PV 跨 feature 的 wavefront 调度；本地数学测试通过，**尚无该提交的官方 CSim/CSynth 结果**。所以不能把第 1 轮资源数值或性能结论直接写成最新提交的实测指标。[优化日志](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/docs/%E4%BF%AE%E6%94%B9%E6%97%A5%E5%BF%97/2026-10-14_1107_split_d_baseline_opt_%E4%BF%AE%E6%94%B9%E6%97%A5%E5%BF%97.md)

## 2. 项目与该版本的范围

FSA_HLS 将原 FSA Chisel 设计逐步迁移为 HLS C++。仓库主线包含 PE、CMP、阵列、Accumulator、控制器和 DMA 等模块；本报告聚焦独立顶层 `fsa_stream_split_d` 的 **16×16 PE、head dimension 128** 优化，不代表整个 FSA 项目所有顶层均达到相同阶段。[README](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/README.md)

该配置的关键合同如下，来自[编译期配置](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/include/fsa/stream/split_d/split_d_config.hpp)及[HLS 脚本](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/hls/fsa_stream_split_d/run_hls.tcl)：

| 项目 | 当前合同 |
|---|---|
| 计算结构 | 两个 16×8 query worker，合计 256 个 PE、16 列 Accumulator；head128 分 8 轮处理 |
| 数值 | FP16 乘法、FP32 累加；优化需保持既有逐位数值顺序与特殊值处理 |
| 器件和约束 | `xcvu37p_CIV-fsvh2892-2-e`，时钟周期 10 ns，uncertainty 2.7 ns，有效 HLS 预算 7.3 ns |
| 存储/控制接口 | Q/K/V 读、O 写；四路 64-bit `m_axi`，32-bit AXI-Lite 控制；最大序列长度默认 4096 |
| 当前优化目标 | 在不更换阵列规模、精度、器件及接口的前提下，同时降低资源与可核对的计算周期；II=1 已不再是硬性要求 |

数据流可以概括为：从外存读取 Q/K/V → 两个 query worker 分块执行 QK、行归约与 softmax 相关计算、PV → 累加并写回 O。`src/stream/split_d/` 将顶层、控制器、计算和 DMA 拆为独立文件；[`split_d_controller.cpp`](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/src/stream/split_d/split_d_controller.cpp) 是本轮 PV 调度的主要修改位置。这里的“16×16”指逻辑 PE 总规模，不能仅凭 C++ 循环或局部 II 就推定全阵列利用率或板上吞吐。

## 3. 从 baseline 到最新提交的演进

| 节点 | 提交 | 已完成内容 | 验证级别 |
|---|---|---|---|
| 已测 baseline | [`ebe529be`](https://github.com/diego3893/FSA_HLS/commit/ebe529be6f4d03f855add5f3fe745af9874fa9d4) | 16×16/head128 参考状态；CSim 22/22，CSynth 完成 | 官方 CSim、CSynth；无该配置的 CoSim/板测 |
| 第 1 轮优化 | [`0349e7f2`](https://github.com/diego3893/FSA_HLS/commit/0349e7f220858f26da6926c6d6ab62b51cba0a48) | 精简每个 RawFMA PE 的指数位宽、对齐及 sticky 移位路径，保持数值行为 | 独立 PE 差分、本地整机测试、官方 CSim/CSynth |
| 最新第 2 轮 | [`4a6fe476`](https://github.com/diego3893/FSA_HLS/commit/4a6fe4762f139075c4208d7729f2acf8e7957822) | PV 以 `wave = row + context` 调度 8 个 feature 上下文，尝试让一次 PE 调用使用多个 key 行 | 独立原型、本地数学测试；官方结果待测 |

第 1 轮先从面积热点入手。旧设计中两个 128PE RawFMA 块占据大量 LUT；优化后独立 PE 差分 **1,393,216 组逐位一致**，另有独立 PE 的 30,000 组随机及边界测试。远端 Vitis HLS 2024.2 对 `0349e7f2` 执行 16×16/head128 官方流程，CSim 数学 **22/22**，CSynth 完成。这里的“官方”指项目记录中的 Vitis HLS 构建结果，不是本报告重新运行了工具。[优化日志第 5 节](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/docs/%E4%BF%AE%E6%94%B9%E6%97%A5%E5%BF%97/2026-10-14_1107_split_d_baseline_opt_%E4%BF%AE%E6%94%B9%E6%97%A5%E5%BF%97.md)

第 2 轮针对 PV 发射利用率。原算法每次 PE 调用主要使用一个 key 行，8 个 feature 上下文分时轮转；最新提交把不同上下文沿行号错开，同一次调用最多处理 8 个不同的行，并让每个 feature 内部仍按 key 行 0→15 更新。源码中 PE 操作数由每组 `16×8=128` 次改为 `16+8−1=23` 次，另保留 8 次 output accumulator 更新；**这是静态调度调用数的变化，不能直接当成综合后周期或加速比**。反馈依赖距离由 8 改为真实的 1，可能改变 HLS 排程与面积。独立原型 100 组随机输入逐位一致，本地 16×16/head128 数学 **22/22**，但第 2 轮官方 CSim/CSynth 尚未归档。[最新提交差异](https://github.com/diego3893/FSA_HLS/commit/4a6fe4762f139075c4208d7729f2acf8e7957822)

## 4. 可核对的资源与性能数据

以下仅比较**同一 16×16/head128、同一器件和时钟合同**的已测 baseline 与第 1 轮。最新提交暂不填数，避免将旧结果错误归属到新代码。[baseline 原始归档](https://github.com/diego3893/FSA_HLS/blob/68638e3f6d316ffbbb93b67f7512e15020ed5695/docs/evidence/split_d_ebe529b_16x16_timing/summary.json)、[第 1 轮测量记录](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/docs/%E4%BF%AE%E6%94%B9%E6%97%A5%E5%BF%97/2026-10-14_1107_split_d_baseline_opt_%E4%BF%AE%E6%94%B9%E6%97%A5%E5%BF%97.md)

| 指标 | `ebe529be` baseline | `0349e7f2` 第 1 轮 | `4a6fe476` 最新代码 |
|---|---:|---:|---|
| 顶层 LUT 估算 | 1,213,113 | **1,052,453**（−13.24%） | 待官方 CSynth |
| 顶层 FF 估算 | 231,565 | 234,051（+1.07%） | 待官方 CSynth |
| DSP / BRAM_18K | 352 / 8 | 352 / 8 | 待官方 CSynth |
| 顶层估算时钟 | 7.300 ns | 7.300 ns | 待官方 CSynth |
| 单个 128PE 模块 LUT | 459,128 | 378,796（−17.50%） | 待官方 CSynth |
| PE 延迟 / 服务 II | 9 / 5 | 9 / 5 | 待官方 CSynth |
| PV 满 key tile 循环 | 10,888 周期 | 10,888 周期 | 待官方 CSynth |
| 16×16 数学 CSim | 22/22 | 22/22 | 仅本地数学 22/22 |

VU37P 总 LUT 为 1,303,680；第 1 轮 HLS 估算相对总量尚有 251,227 LUT 余量，但这**不证明**最新提交可容纳，也不证明物理布局可行。第 1 轮 PE 模块的估算时钟和资源并没有改善 PV 循环的 10,888 周期瓶颈。顶层 transaction latency 为动态/未定，因此不能由局部循环结果推出端到端延迟。[项目状态记录](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/PROJECT_CONTEXT.md)

## 5. 已达到的阶段与尚未解决的问题

**已达到：**16×16/head128 的 baseline 功能仿真与综合有记录；第 1 轮精简实现已通过同配置官方 CSim/CSynth，在保持 PE 数量和数值合同的情况下显著减少 HLS 估算 LUT；第 2 轮 wavefront 调度源码和本地数学检查完成。旧 4×4 配置曾完成真实 HBM 上板的 26 笔普通加 26 笔背压事务，但这些证据不能外推为 16×16 版本已上板。[4×4 上板报告](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/docs/%E7%BB%BC%E5%90%88%E6%8A%A5%E5%91%8A/Split-D_4x4%E7%9C%9F%E5%AE%9EHBM%E4%B8%8A%E6%9D%BF%E9%AA%8C%E6%94%B6_20261011.md)

**当前关键缺口：**

1. `4a6fe476` 尚无官方 16×16/head128 CSim/CSynth；PV wavefront 是否真正减少周期、是否增加 LUT 过多、是否满足 7.3 ns 有效预算，都未定。
2. 16×16 尚无 CoSim、IP 导出、Vivado 实现、板级时延和 HBM 测试记录。C 仿真通过不覆盖 RTL 背压、活性和真实 AXI 行为。
3. 1024 长序列测试当前暂不运行，因此没有 N=1024 硬件实测时间。与论文中的 16×16 数字比较时，精度、器件、频率和验证阶段均不同，不能直接使用 LUT 比值或论文 9.83 ms 推导本版本优劣。[16×16 测量报告](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/docs/%E7%BB%BC%E5%90%88%E6%8A%A5%E5%91%8A/Split-D_16x16_head128_CSim%E4%B8%8E%E7%BB%BC%E5%90%88%E6%B5%8B%E9%87%8F_20261011.md)
4. 本地 MinGW 数学替身在 4×4/head16 严格位模式上仅 19/24，但两轮本地数学均 24/24，属已有替身差异；不能用它宣布最新代码已通过或未通过官方位级验收。[优化日志第 6 节](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/docs/%E4%BF%AE%E6%94%B9%E6%97%A5%E5%BF%97/2026-10-14_1107_split_d_baseline_opt_%E4%BF%AE%E6%94%B9%E6%97%A5%E5%BF%97.md)

## 6. 建议的下一步与复现入口

优先在隔离环境中对**精确提交 `4a6fe476`**运行 Vitis HLS 2024.2，与 baseline 和第 1 轮使用同样的 D16/H128、器件、时钟及测试覆盖。项目脚本的入口为：

```bash
RUN_CSIM=1 RUN_COSIM=0 EXPORT_IP=0 \
FSA_SPLIT_D_PE_DIM=16 FSA_SPLIT_D_HEAD_DIM=128 \
FSA_SPLIT_D_LONG_CSIM_TEST=0 \
./run_hls.sh fsa_stream_split_d
```

应保存被测 commit、CSim 用例统计、顶层与 PE 的 LUT/FF/DSP/BRAM、估算时钟、PE II、PV 循环 latency/II 和完整日志。只有在官方 CSim 通过、LUT 低于 baseline 且容量可接受、PV 周期确实低于 10,888 后，才能说“资源与计算路径性能同时改善”。若第 2 轮超面积或不提速，应缩小 wavefront 上下文数或重新评估调度；若 HLS 结果有利，再安排 16×16 CoSim 和物理实现测量，最后才讨论真实板上性能。[HLS 脚本](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/hls/fsa_stream_split_d/run_hls.tcl)、[优化日志验收条件](https://github.com/diego3893/FSA_HLS/blob/4a6fe4762f139075c4208d7729f2acf8e7957822/docs/%E4%BF%AE%E6%94%B9%E6%97%A5%E5%BF%97/2026-10-14_1107_split_d_baseline_opt_%E4%BF%AE%E6%94%B9%E6%97%A5%E5%BF%97.md)

## 7. 核查方法与证据边界

本报告于核查日读取 GitHub 远端分支、提交及文件树，逐项查看 `PROJECT_CONTEXT.md`、最新优化日志、提交差异、配置和 HLS 脚本，并对照历史综合报告与归档。仓库内较早的本地副本停留在 2026 年 9 月，**没有用它判断远端最新状态**。本报告没有重新运行 Vitis HLS、Vivado 或 FPGA 板测；所有数值均明确归属于项目现有记录中的被测提交。若远端后续出现新提交，应重新核对本报告的“最新”结论。
