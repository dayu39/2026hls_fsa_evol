# M1 / M2 实验交接任务书

请直接接手并完成 FSA 的 M1、M2 实现复核、功能验证和 Vitis HLS C 综合，最后给出四版本同口径对照、证据和研究判断。已有初版代码，请先核查，再补缺失工作。请实际运行实验，不要只给方案。默认本轮止于 CSim 和 CSynth，不运行 RTL CoSim、IP 导出、布局布线或上板，不改 Git 历史，不推送。

## 1. 先检查交接现场

本机工作目录为 `C:\Users\USER\Documents\ChatGPT\flash attention算子\FSA_M1_M2`。参考档案为 `D:\workspace\hls\aftermid\2026-12-12_H3双组PV交错`。下文分别简称工作目录和参考目录。如果你收到的是移交 ZIP，解压后直接以 FSA_M1_M2 为工作目录，以其中的 reference/ 为参考目录。包内附两套基线的必要源码、测试、脚本和历史综合摘要，不含原始大波形或工具构建目录。包内 evidence/ 是快照，缺少 M2 完成日志时应先查原机，无法访问时在新目录补跑。

- 工作目录已有 M1、M2 源码，M1_vs_H1.patch、M2_vs_direct.patch，四份 *_design.sha256，run_cpp.sh、run_hls.py 及 evidence/。初版只复制了实验必需的工程文件。若目录缺失，请按下面的源版本和改动重建。若两处都缺失，请明确报告缺少哪份输入。
- 参考目录的 H1/ 与 direct/ 分别是本轮单组、双组对照。先读其中的 AGENTS.md、参考目录的 实验报告.md、复现.md、run_initial.sh、summarize_hls.py 和 evidence/hls_summary.json。不要修改参考目录。H3 必须使用 direct，不用 fixed、H1+H2、早期五组或上游 wave 代替。
- 上一轮已启动 WSL Ubuntu-24.04 的 run_cpp.sh，串行运行 M1 和 M2。交接时已看到 M1 本地 g++ 的 [math-summary] 22/22 和 [PASS]，M2 请看磁盘最新记录。先查 WSL 进程、Vitis 进程、日志尾部、退出状态和已有构建目录。若仍在运行，请接续观察，勿重复启动、改写正在运行的脚本或覆盖证据。若只剩一版未跑，单独补跑该版。
- 本地 g++ 使用数学 stub，不能代替 Vitis CSim。日志中的 self-test-nan、self-test-inf 是刻意注入的自检，结合最终汇总和退出码判断。交接时没有确认任何 M1/M2 的 CSynth 结果。不得把旧报告当作新结果。
- 需要短路径时，把本轮副本放入独立、全新、纯英文无空格的短目录，按版本分开。Tcl 有 open_project -reset，不要在已有证据的目录直接重跑。所有改动保存在独立实验目录，记录运行路径、命令、工具版本、源码哈希和日志。若已有用户改动，保留它们并在新副本上工作。

## 2. 研究问题与四格对照

固定同一份 H1 提前累加策略、PV 波前顺序、PE 和写回路径，检验部分和按 feature 动态寻址与按物理行固定寻址时，单组与双组调度的性能和代价有何区别。重点看相同 K 下的映射差异、同一映射下双组能否达到共享 PE 的启动间隔，以及二者是否存在交互。接受无差异或反向结果，不预设 M2 一定慢于 H3。

| 中间部分和的存法 | K=1 | K=2 |
|---|---|---|
| 物理行 | H1 参考版 | H3 direct 参考版 |
| 特征 context | M1，基于 H1 | M2，基于 H3 direct |

PE16、HEAD_DIM=128、每组 8 个 feature，共 16 组。每组 23 次 wave 加 1 次收尾。每个 worker 每对有效 tile 应执行 384 个 PV 控制步，其中 368 次有效 PE 调用，128 次 feature 更新。控制步和 PE 调用要分开统计。按源码推导、HLS 报告和 RTL 实测分别标注。

## 3. 设计实现和复核

只允许修改基线的 src/stream/split_d/split_d_controller.cpp 中 PV 的中间部分和声明、分区、依赖及读写地址。测试、运行和分析脚本可单独补充，不改设计的其他部分。核对 include/ 和 src/ 全部文件的 SHA-256，出具两份完整 diff 和变更文件清单。无需为改名重写循环标签。

M1 基于 H1。把 pv_row_sum[PE_DIM][QUERY_BLOCK_COLS] 改为 pv_partial_sum[detail::PV_INTERLEAVE][QUERY_BLOCK_COLS]，保留初始化和完全分区。读取改为 row==0 ? accZero() : pv_partial_sum[context][col]。非末行把 pe_result[row][col].out_accType 写回 pv_partial_sum[context][col]。末行仍写独立的 pv_sum[context][col]，供下一步提前累加使用。中间状态真实的跨迭代 RAW 距离为 1。

M2 基于 H3 direct。把 pv_row_sum[2][PE_DIM][QUERY_BLOCK_COLS] 改为 pv_partial_sum[2][detail::PV_INTERLEAVE][QUERY_BLOCK_COLS]。非首行从 pv_partial_sum[bank][context][col] 读取，非末行写回同一 bank 和 context，末行写独立的 pv_sum[bank][context][col]。保留 bank=operation & 1、A0 B0 A1 B1 的次序、A/B 共用一套 PE、同 bank 的下一步间隔两次迭代、空 B 槽和最后收尾。同 bank 的部分和与完成结果均保留真实 RAW distance=2。保留 complete dim=0，不对 WAW、WAR 或 RAW 加未经证明的 false 依赖。

两版均检查以下正确性条件。

1. context=wave-row，先检查 0<=context<active_contexts 再寻址。单个 wave 内有效 row 对应不同 context。同一 context 的下一次有效使用是下一 wave 的下一行。
2. row=0 强制从零开始，不能读取上一组残留，不能增加整组清零循环。所有读操作取本 wave 开始前的值，先构造 operand，再调用 PE，最后写回。
3. 末行完成值和在途部分和分开。保持 completed_context、alpha×old_output_acc+pv_sum 计算时机、累加精度与每个输出的浮点归约顺序。无效 context 和空 bank 不写状态。
4. 每个 worker 保持一套共享 runPeArray 和一套列累加器，总共两个 worker。保持 QK、Softmax、PE 算术、AXI、FIFO、顶层接口、原写回路径和所有无关 pragma。不能合入 H2，不能复制 PE 来换 II，也不能为得到好看的数据修改时钟、精度或组数。
5. 记录中间数组的逻辑槽位由每 bank 16 行变为 8 个 context，列数不变。物理寄存器资源以报告为准。相同 K 的匹配版本允许这个自然的存储容量变化，不将结果解释成纯 MUX 效应。

交接时控制器 SHA-256 如下，若有变化请先解释来源并保留版本。

- M1  ce387c6c7a395634f40b9add1d16f548dc342208583398ad9632a7872f999229
- M2  6894881c2ff9a902d1109085c5776831010e7c185a3770a6632e1eca92126db8

## 4. 运行条件及验收顺序

优先使用与参考档案完全相同的 Vitis HLS 2024.2 工具构建和环境。若本机 Windows 工具与 NM37 参考环境不同，记录差异，并尽量在同一环境复跑 H1 和 H3 direct；否则将旧数据标为历史参照，不能无条件归因于映射。使用可用且已授权的环境，不要求上板。

- 器件 xcvu37p_CIV-fsvh2892-2-e，目标 10.00 ns，时钟不确定度 2.70 ns。顶层 fsa_stream_split_d。PE_DIM=16、HEAD_DIM=128、最大长度 4096，原 FP16 乘、FP32 累加，其他设置与参考相同。
- 显式设置 FSA_SPLIT_D_PE_DIM=16、FSA_SPLIT_D_HEAD_DIM=128、FSA_MAX_SEQUENCE_LENGTH=4096、FSA_SPLIT_D_LONG_CSIM_TEST=0、FSA_RTL_TIMELINE_LENGTH=16、FSA_RTL_TIMELINE_PATTERN=0、RUN_CSIM=1、RUN_COSIM=0、EXPORT_IP=0。不要裸跑旧 run_hls.tcl，其默认开关可能启用 CoSim 和 IP 导出。
- 工作目录 run_hls.py 是尚待实际验证的启动草稿。先检查环境和文件路径，可指定 VITIS_RUN 后分别运行 python run_hls.py M1 和 python run_hls.py M2。可改进脚本的断点续跑、日志、退出码和检查方式。不要把脚本退出失败直接等同于设计失败，先读原生工具日志。
- 在各独立工程目录下，第一步运行 vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_regression.tcl，确认完整 CSim 数学 22/22、[PASS]、工具零错误。该 Tcl 只做 CSim。第二步用上述显式开关运行 vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_hls.tcl，确认 L=16 固定输入 CSim 及 csynth_design 完成，保存两个 worker 的原始报告和生成的 Verilog 层次。若第一轮只通过了一版，保留其结果，继续诊断另一版。
- 在 C/C++ 层对 M1 与 H1、M2 与 H3 direct 使用完全相同 Q/K/V，至少覆盖 L=16 随机输入和 L=17 第二块定向重缩放。使用原 testbench 的 seed=20261129、对应 Random/RescaleSecondTile。可用独立测试副本导出有效输出并逐地址逐 64 位 word 比较，分别 1024 和 1088 个 word，核对状态、保护区及软件参考。若只拿到哈希一致，写清楚只有哈希核验。不要把 C 级检查写成 AXI 握手或 RTL 证据。定向测试用单独 C 仿真，不必为此重做全量综合。
- 若已有完整结果且哈希、工具、参数、口径都匹配，可以复用并标明出处。若现实环境无法综合，完成其余工作，记录原始报错、尝试过的修复和具体阻塞点。不能编造 II、资源、RTL 周期或物理时序。

## 5. 结果提取与原因分析

以每个 worker 的同级 PV 循环为准，不能把顶层 run 的 min latency 当作请求耗时。参考目录的 summarize_hls.py 可复用，但要核查它写死的循环标签、报告路径和 M2 沿用的 h3_pv_steps 名称。若标签改变，请按源循环和层次重新定位。每个数据给出相对路径、报告行号或 JSON 键。

必须汇总两版和两份基线的以下指标。

- CSim 回归、定向测试、版本和哈希。PV trip count、目标及实际 II、迭代延迟、PV 循环 latency。QK II、QK latency。共享 runPeArray 的 latency/II，列累加器的 latency/II。
- 两个 worker 各自 PV 模块的 LUT、FF、Multiplexer LUT，顶层 LUT、FF、DSP、BRAM、URAM、估计时钟。检查实际生成的 Verilog 中每个 worker 的 PE 和累加器实例数，不能只凭 DSP 猜测。
- 依赖分析和最终调度分开看。提取 pv_partial_sum、pv_sum、output_acc、runPeArray 的相关 RAW/WAW/WAR，特别是 HLS 200-880、200-875、被拒绝的候选 II 和最终 II。记录具体操作、源码行、distance、offset、是否有跨 bank 的约束。关注声明 RAW distance=2 后是否仍有 distance=1 的 WAW 或其他限制。无证据时写未确认。
- 分清实际数学依赖、编译器识别出的约束、可能的 MUX 或路由开销。MUX LUT 下降不能单独证明 II 下降的原因。某个候选 II 被工具拒绝也不能推广成硬件物理定律。若两版结果出乎预期，先检查 pragma 是否生效、PE 是否复制、状态是否被优化、存储端口、读写路径、循环边界和目标时钟，不要修改主实验去迎合预期。

参考档案中的历史 PE16 综合值如下，仅用于核对口径。H1 为 384 步、II=10、PV=3841 拍、单 worker PV MUX LUT=1890。H3 direct 为 384 步、II=5、PV=1926 拍、单 worker PV MUX LUT=3527。两者 QK II=10、QK=1281 拍，共享 PE latency/II=9/5，顶层 DSP=352。历史 RTL 中的 3842/1927 拍是另外的测量口径。

分别用 PV 综合周期计算以下差值和对应相对降幅，正值表示节省，百分比以各自起始版本为分母。

- 固定单组换存法的收益为 T(M1)−T(H1)，固定双组为 T(M2)−T(H3)。
- 动态存法的交错收益 Δfeature=T(M1)−T(M2)，固定行存法的交错收益 Δrow=T(H1)−T(H3)。
- 报告 Δrow−Δfeature，并结合两种相对降幅和是否达到 PE II 下限解释。两版起点不同，不能单凭绝对节省值大小宣布协同作用。若只有综合数据，只讨论综合指标。若映射没有显著影响，直接说明。

## 6. 交付与决策

交付一个独立目录，含 M1/M2 源码、基线来源、哈希、两份 diff、可复现脚本、完整日志、原始报告、实例清单、逐项数据 results.csv、复现.md、实验报告.md 和待办。报告开头用通俗中文直接说明功能是否通过、M1/M2 各自实际 II 和 PV 周期、动态双组能否达到 II=5、增加的资源代价、最有力的原因证据、哪些仍是假设，以及是否值得继续这个论文方向。

本轮先完成四格主实验。若结果有明确差异，提出最小的下一步机制验证和 PE8 外推建议。若表现相同，指出是否只剩面积差异，是否应收缩论文主张。不要自行扩展到 K=3/4/5、其他算子、H2、RTL CoSim 或板测。完成后给出可点击的本地文件链接，并清楚区分本地 g++、Vitis CSim、CSynth、RTL 和上板的验证范围。
