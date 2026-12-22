# H4/H5 PE16 共享阵列优化实验验收报告

实验日期 2026-12-22（北京时间）。基于 H3 direct PE16 的固定物理行映射，研究共享 PE 接收间隔、bank 交错数量和连续 PV 波前宽度对性能与资源的作用。全矩阵严格保持两 worker、两套共享 PE、原 H1 提前累加、整块写回及原数值顺序。本报告的周期是 HLS 综合循环和静态估算口径，历史 H3 RTL 结果单独列出。新增 RTL CoSim、Vivado OOC 与板测本轮均未执行。

{{CONCLUSIONS}}

## 一、基线、源码与冻结

以 2026-12-12_H3双组PV交错/direct 的 89 个设计文件为主基线。逐文件核对 2026-12-13_论文研究线_PV交错建模/src/k2、k3、k4，K2 与 H3 设计一致；K3/K4 仅调度控制器不同，复用已验收的 bank 调度。新十二份设计仅参数化 split_d_internal.hpp 的 FSA_PV_W（默认8），K3/K4 使用已验证控制器和对应真实 distance 字面量。设置 FSA_SPLIT_D_PE_ARRAY_II=1/2/5、FSA_PV_K、FSA_PV_W，并在 CFLAGS/TB_CFLAGS 日志确认实际传入。K2 沿用专用双组实现，K3/4 静态断言核验匹配 K。未修改 QK 或行和原目标 II5、PE 算术/PWL、DMA/FIFO/AXI、FP16/FP32 精度及归约顺序。

器件 xcvu37p_CIV-fsvh2892-2-e，Vitis HLS 2024.2 Build 5238294，16×16 整体 PE、每 worker 16×8，head128，L_MAX4096，目标时钟10 ns、uncertainty2.7 ns。运行宏 RUN_CSIM=1、RUN_COSIM=0、EXPORT_IP=0；每点独立工作目录和日志。冻结本地时间12:55:24，远端确认12:55:53，1580项清单通过 SHA-256 后才启动。冻结的矩阵、假设、脚本保存在 predictions；首次预测未被结果校准覆盖。H3 作为历史复核，H4-D 探索点无事前数字预测。

**核心概念。** H3 的两组调度让同一个 bank 的部分和经过两次全局迭代才被下一 wave 读取。K3/K4 通过轮转多组保持真实 RAW distance=K。对 W，使用静态 FSA_PV_W 改变每组连续送入的 feature 数量。每组 R+W−1 次有效 PE wave 与一次收尾。组内 row0 零起、之后读取同 bank 上一 wave 部分和，末行写入 pv_sum，下一步交给原累加器。对每个 feature 保持 key 归约和 alpha×old_output+pv_sum 的运算顺序。改变 W 不意味着跨任意组无缝衔接。

源码枚举文件 evidence/source_dependence.json 验证每列 128×16=2048 次源级 RAW（非首行部分和 1920 次及完成值 128 次），真实距离与 K 一致。部分和复用有真实 RAW/WAW 与读先于写的次序，保留原 H3 的依赖声明；output_acc inter false 仍由每 tile 对每 feature 恰好更新一次的枚举证明支持。K3 最后一批仅 bank0 活跃，其余两个 bank 共48空控制槽，不发射 PE、不更新状态。W64 的 0/63/64/127 边界以及 K4 W32 的 31/32、63/64、95/96、127 由枚举和实际逐位测试共同覆盖。

公式 N=ceil(G/K)×K×(R+W)，A=G×(R+W−1)，G=ceil(D/W)。W8/16/32/64 时 A=368/248/188/158，U_wave=D/A=34.78%/51.61%/68.09%/81.01%。N=384/256/192/160（K3 W8为432），U_step=D/N 分别33.33%/50%/66.67%/80%，K3 为29.63%。这些是源码控制步和有效行比例，未计入 RTL 空等或接口开销。

## 二、功能验收

全部十二个设计均进行两种编译环境验证。原 22/22 数学回归保持，固定随机 L16 非 causal、L17 非 causal 定向重缩放、L33 非 causal/causal、L32 非 causal 整 tile。种子20261129。各点检查状态码、数学参考、有效输出数及输出后16字保护区。逐地址核对每个打包 Q/K/V 及输出 64-bit word，完整 120 组对照（每环境60）均以对应环境 H3 作为参考。L16/17/33/32 的有效 word 数为1024/1088/2112/2048。L33 两模式 Q/K/V 实际字序列完全一致。L17 省略重缩放的误差探针0.172768，通过定向覆盖判定。异常值自检的故意 NaN/Inf 检测告警由最终回归结果确认。

|环境|L|causal|输入 FNV-1a|输出 FNV-1a|
|---|---:|---:|---|---|
|Vitis|16|0|0x73c226fe031dd65|0xa24e0e102f141790|
|Vitis|17|0|0x32ec1390d64ec91f|0xad5ee011531ae15f|
|Vitis|33|0|0x5e11fa4b5240dd42|0x577f4ad5e09445aa|
|Vitis|33|1|0x5e11fa4b5240dd42|0xb7d96501828023e6|
|Vitis|32|0|0xf210ae6197dc0909|0x3c115073ec06d7d2|
|g++|16|0|0x8faebbbce9e95a1e|0x8607e666ba302558|
|g++|17|0|0x32ec1390d64ec91f|0xad5ee011531ae15f|
|g++|33|0|0x389f1ed97737a311|0x7cb81f5d78610a33|
|g++|33|1|0x389f1ed97737a311|0x5ca34ac55d6bd019|
|g++|32|0|0xc7ac78dad2981efc|0xcecabbe354876a69|

随机输入的位模式在本地 g++/数学 stub 与工具 CSim 间有差异，分别严格比较。Vitis 的前四用例指纹与 H3 历史 RTL 完全一致。历史 RTL 请求为 L16 8587、L17 24038、L33 非 causal 48602、causal 36617 拍，本轮没有新的 RTL 请求周期。这些历史值只供后续基线重放。完整逐字日志和哈希见 bitwise.csv。

## 三、综合调度

{{PERFORMANCE}}

两个 worker 独立报告的主要指标一致，实际生成 Verilog 逐实例证明每 worker 各一套共享 runPeArray 与一套 runAccumulatorColumns。PV target II=1、QK 和 row sum target II=5、指数 PWL target II=1。列累加器保持 latency/II=7/1。共享函数报告的实际 II 使用模块/父调用报告，而目标 I 使用实际编译宏（日志 Target II 字段可能显示1）。F_span 为部分和读写调度状态范围的最大包含端点跨度，以 XML 独立抽取，不从 K×II 反推。

### H4：低 II 与交错

H4-A 的真实反馈跨度6，理论双组下界 ceil(6/2)=3。HLS 对 II2 报 200-880，distance2、offset0，具体 pv_row_sum_write_ln429 与 pv_row_sum_load（日志5181/5751）。II3 由 200-875 调用兼容性拒绝（5183/5753），最后 II4。K3/K4 允许同一 bank 间隔至少6拍，所以 achieved II2。H4-C 相比 A 少766拍，B 比 C 多98拍，48空槽×2=96，固定项C差2。H4-D 的 PE latency3/II1、状态跨度4，K4 达到 II1；QK 仍受原目标5。D PV 的关键路径 HLS 200-1016（6655–6657、7224–7226）显示调用返回7.042ns + 部分和写入0.387ns =7.429ns，比有效预算多0.129ns。共享 PE 实例和 DSP 未增加。

### H5：加宽波前

{{H5_ANALYSIS}}

## 四、资源与时序

{{LOCAL_RESOURCES}}

{{TOP_RESOURCES}}

每点顶层 DSP=352，BRAM18K=8，URAM=0。报告中的局部 PV 不计已共享的 PE 与累加器模块算术资源。低 II 的变化主要体现为 PE FF、控制选择器和部分状态寄存器开销。HLS 顶层资源估算与历史 H3 post-route LUT（413259）、FF（208002）、WNS +0.078 ns 的实际物理实现口径不同。VU37P 整器件可用 LUT1303680、FF2607360、DSP9024、BRAM18K4032、URAM960，单 SLR LUT 434560；HLS LUT 估算超过单 SLR 的情况仅提示物理实现风险，已有 H3 的布线实际与估算差异很大。有效预算7.3ns，等于预算的配置无正裕量，超过则时序风险标记。不能从 HLS 估计宣布100 MHz 已实现。

## 五、预测检验

{{PREDICTION}}

{{PRED_ANALYSIS}}

首次预测冻结前建立的 I2 经验模型来自 PE8，PE16 实际共享 PE latency/II、F_span、PV 至多约束结果以本轮独立综合核对。I1 探索点只登记工作量。C_HLS = T−(N−1)II。误差按 ΔN×II_hat、(N_actual−1)×ΔII、ΔC 分解，保持真实符号。没有使用新增初始化解释替换原始 PV 预测。

## 六、初始化产生的整核静态开销

{{INITIALIZATION}}

原 C++ 在每个 KV tile 的控制体声明 pv_row_sum 与 pv_sum 时进行零初始化。HLS 将其 lowered 为独立 Pipeline_23/24 清零循环，分别 K×16×8、K×W×8，II1，并与 K/V 装载 Pipeline_VITIS_LOOP_144_6_VITIS_LOOP_145_7 及多个初始化子函数安排在同一父模块调度状态2–3。逐 worker 原始 XML 的调用和对应 latency 见 initialization.csv、init_parallel_calls.csv。装载模块 latency514拍，短清零可被该并行阶段覆盖；较大 pv_sum 清零 1026 拍使该并行状态延长512拍。H5-E 比 H4-C 的 PV 少384拍，但静态 run min 多128拍；与 H5-F 比 PV 少382拍、静态 run min 多130拍。该差分与同状态最大调用差512拍吻合。

init_model.csv 使用上轮已揭晓的八点推导的事后解释形式 T_run,min=B(I)+T_PV+max(0,T_init_group−514)，B(I=5/2/1) 从 H3/H4-A/H4-D 分别回算4442/3829/3940。本轮 PV 首次预测仍保留独立记录。剩余四点在 H5 作业已启动时作了探索性静态推算，见 H5初始化开销分析.md。此处只能解释 HLS 静态最小延迟，真实系统的 KV FIFO 装载、并行清零的覆盖情况需通过 RTL 时间线实测。

{{INIT_ANALYSIS}}

## 七、候选及下一步

{{RECOMMEND}}

本轮完整实验矩阵仍保持原初始化语义，没有为了改善静态 min 额外删除清零或改变状态容量。下一轮若继续，可以先用 RTL 比较指定点的 K/V 装载、初始化、QK/PV、AXI 首末写和最终 ap_done，再决定是否通过证明覆盖性来重构状态初始化，或者将每 bank 的 pv_sum 缩为待交接末行寄存器。前者需要证明每个读取前有对应有效写入，后者需要重新核对跨迭代 RAW 及达成 II，均作为独立实验。QK 在 I2 已下降至769拍，并成为 H5 部分配置的更长计算阶段，后续 H6 值得单独研究，当前不应只依赖 PV 的阶段降幅推断整核性能。

## 八、交付及复现

- [H4 阶段报告](H4阶段报告.md)、[H5 初始化开销分析](H5初始化开销分析.md)、[复现命令](复现.md)
- [逐 worker 数据](results.csv)、[全矩阵对照](comparison.csv)、[冻结预测误差](prediction_errors.csv)、[逐字验证](bitwise.csv)、[原始调度](schedule_ops.csv)、[依赖告警](dependency_warnings.csv)、[初始化模型](init_model.csv)、[源码枚举](evidence/source_dependence.json)
- [任务书](taskbook/H4_H5_Agent任务书.md)、[首次预测](predictions/冻结预测.md)、[配置矩阵](predictions/matrix.csv)、[源审计](source_audit.json)、[完整复现包](完整复现包.zip)
- [Figure 1 低 II 与 K](figures/figure1_H4.png)、[Figure 2 W、PV 与 run 静态 min](figures/figure2_H5.png)、[Figure 3 资源权衡](figures/figure3_tradeoff.png)

所有构建源码独立存放于 src/，原始工程未修改。远端网络在14:22左右短时断开，14:31恢复；原后台作业持续运行，已记录连接诊断并校验归档。本地原始证据保留实际路径及原始冻结哈希，公开 GitHub 副本按既有发布方式处理工作站路径并另行生成公开校验清单。RTL/OOC 脚本已准备，尚未经本轮运行验收。