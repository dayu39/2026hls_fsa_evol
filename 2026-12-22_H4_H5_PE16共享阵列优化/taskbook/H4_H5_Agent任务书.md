# 请接手并实施 H4、H5 两组 FSA 实验

请直接完成下述源码改造、数值验证、综合、结果采集和分析，保留完整证据。本轮研究对象为 H3 direct 的 PE16 共享阵列。先回答降低阵列接收间隔和扩大连续波前能否让完整计算核更快，再决定下一步是否重构 PE 或 QK。不要只提交方案。任何未执行或不通过的点明确标明，不得用预测代替实测。

## 1. 任务边界和目标

- H4 固定 W=8，调低共享 runPeArray 的目标 II，比较双组、三组、四组。四组为主候选，同时保留同条件双组、三组。先从已有参数入口走，不直接重写浮点 MAC。
- H5 维持按物理行传递的部分和，扩大每个 bank 连续处理的特征数 W，减少每 8 个特征都要重新填充、排空的开销。在原 H3 和较低 PE II 上分别对照。以实际资源、时序、PV 周期及整核收益选择方案。
- 首轮每个点必须做 C++ 验证、Vitis CSim 和 CSynth。完成全矩阵后先形成可单独交付的报告。RTL CoSim 和 OOC 的要求见第 9 节，仅在收到对应阶段的明确指令时执行。未启动时保留可运行脚本，不要把 HLS 最小 latency 当作请求延迟。
- 不做 H6 的 QK 交错、不改变 QK 归约顺序、不合入 H2、不改 DMA、AXI、FIFO、软件接口、计算精度和 PWL。不开启 IP 导出、bitstream 或上板。不覆盖已有实验目录，不修改远端已有作业，不推送代码。

## 2. 先读这些工程

根目录为 D:/workspace/hls/aftermid/。遵守实际工程内适用的 AGENTS.md。

1. 2026-12-12_H3双组PV交错/ 下的 direct/ 是主基线。阅读 实验报告.md、复现.md、direct_design.sha256、analyze_h3.py、capture_h3.tcl、summarize_hls.py。原始 PE16 OOC 结果可从 D:/workspace/hls/2026-12-16_GitHub进度发布/publish/2026-12-12_H3双组PV交错/ 核对。
2. 2026-12-13_论文研究线_PV交错建模/ 下的 src/k2、src/k3、src/k4、direct_to_k3.patch、direct_to_k4.patch、point_v2.sh、model_v2.py、results.csv、研究报告.md 和 复现.md。复用已验证的 bank 调度与波形分析思路，先核对三份设计差异。历史结果使用 PE8，只作先验。
3. 2026-12-21_M2SW与PE8反馈模型验证/ 下的 实验报告.md、脚本和 bitwise.csv 可用于复用定向重缩放、逐位核验和调度分析。不要把动态映射 M2 或 M2-SW 当成 H3。
4. 任务书旁的 matrix.csv 和 matrix.py 为实验计划和步数枚举，运行 python matrix.py 可复算。即使没拿到附件，下面的表格与公式也足够重建。先复制到新实验目录再运行。

新建 YYYY-MM-DD_H4_H5_PE16共享阵列优化/，日期使用本地实际日期。远端优先使用已获授权的 NM37 和全新英文短路径。每点单独 work、log 和 evidence，使用 i2_k4_w32 等不歧义的标签。启动前检查同名工程和正在运行的任务。记录源码 SHA-256、参考版本、diff、编译环境、实际命令、起止时间、退出码和工具原始日志。保留失败版本，修复后用新的 attempt 子目录。禁止裸跑会重置既有工程的脚本。

## 3. 统一配置与旧脚本陷阱

| 项目 | 取值 |
|---|---|
| 工具 | Vitis HLS 2024.2，优先 Build 5238294 |
| 器件、时钟 | xcvu37p_CIV-fsvh2892-2-e，10 ns，uncertainty 2.7 ns |
| 顶层 | fsa_stream_split_d，沿用原控制协议和 AXI 接口 |
| PE_DIM / HEAD_DIM / L_MAX | 16 / 128 / 4096 |
| 物理结构 | 两个 worker，每个 16 行 × 8 query 列，各一套共享 runPeArray 和一套列累加器 |
| 计算 | FP16 输入乘法、FP32 累加，保持历史舍入、归约、掩码和重缩放顺序 |
| PV 状态 | H3 固定行 pv_row_sum，H1 提前累加，原整块输出 |

务必逐项处理以下已知问题。

- 旧 point_v2.sh 默认 r=8，且固定 L=8，还会在后半段重新开启 RUN_COSIM=1。不要原样执行。旧测试固定用例中可能有 static_assert(PE_DIM==8 && HEAD_DIM==128)，改用 H3 的 PE16 测试或在独立测试副本中正确适配，保留检查。
- src/k2、k3、k4 中 run_hls.tcl 和 run_regression.tcl 的 II 白名单不含 1。新副本显式允许 1，同时检查其他辅助 Tcl。所有宏须传入设计和测试两边的编译参数，打印最终 CFLAGS 并保存。只 export 环境变量不一定会生效。
- include/fsa/stream/split_d/split_d_internal.hpp 已支持 FSA_SPLIT_D_PE_ARRAY_II，但 PV_INTERLEAVE 是写死的 8。新增编译期 FSA_PV_W，默认 8，把 PV_INTERLEAVE 绑定到它。不得将 W 与交错组数 K、8 个 query 列或 AXI 打包宽度混淆。
- src/stream/split_d/split_d_compute.cpp 中 runPeArray 使用 PIPELINE II=PE_ARRAY_II。QK 的 lane 和行和循环另有原始 II=5 约束。主实验先保留这些约束，单独审查是否限制收益。不要全局替换 II=5。K 与 W 之外的意外代码变化要回滚到新副本的基准状态再跑。
- 旧 k2 为专用双组实现，未必由 FSA_PV_K 宏直接决定组数。k3/k4 有静态断言和写死的 DEPENDENCE distance。优先用匹配版本生成独立副本，并审查各版本的 K 一致性。若统一模板，先确认 K2 W8 I5 能复现 H3，保留模板与原始源码的差异。
- 本轮 K、W、I_target 均为静态编译参数。每个设计必须能从日志和源代码确认三者。不得用手工编辑 CSV 代替真实构建。

每点显式设置并核对下列变量，示例为 H5-E。

~~~bash
export FSA_SPLIT_D_PE_DIM=16 FSA_SPLIT_D_HEAD_DIM=128 FSA_MAX_SEQUENCE_LENGTH=4096
export FSA_SPLIT_D_PE_ARRAY_II=2 FSA_PV_K=4 FSA_PV_W=32
export FSA_SPLIT_D_LONG_CSIM_TEST=0 FSA_RTL_TIMELINE_LENGTH=16 FSA_RTL_TIMELINE_PATTERN=0
export RUN_CSIM=1 RUN_COSIM=0 EXPORT_IP=0
vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_regression.tcl
vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_hls.tcl
~~~

先核对 Tcl 是否确实分别执行完整 CSim 和固定输入 CSim+CSynth。按环境实际路径 source Vitis 设置。每点一次完整综合即可，多组数值用例使用独立 C 仿真或测试程序。

## 4. 统一实验矩阵与冻结预测

R=16，D=128。I 是共享 PE 的目标接收间隔，K 是独立交错组数，W 是每组连续特征宽度，N 为包含无效 bank 和收尾的控制迭代数，A 为有效 PE 阵列调用数。下表每个数字对应每个 worker、一个完整 query/KV tile 对。最后两列除 H3 外均为条件预测，均未在本轮实测。

| 编号 | I | K | W | N | A | PV II 假设 | HLS PV 周期假设 |
|---|---:|---:|---:|---:|---:|---:|---:|
| H3 复核 | 5 | 2 | 8 | 384 | 368 | 5 | 1926 历史值 |
| H4-A | 2 | 2 | 8 | 384 | 368 | 4 | 1540 |
| H4-B | 2 | 3 | 8 | 432 | 368 | 2 | 872 |
| H4-C 主候选 | 2 | 4 | 8 | 384 | 368 | 2 | 774 |
| H4-D 探索 | 1 | 4 | 8 | 384 | 368 | 未知 | 未知 |
| H5-A | 5 | 2 | 16 | 256 | 248 | 5 | 1286 |
| H5-B | 5 | 2 | 32 | 192 | 188 | 5 | 966 |
| H5-C | 5 | 2 | 64 | 160 | 158 | 5 | 806 |
| H5-D | 2 | 4 | 16 | 256 | 248 | 2 | 518 |
| H5-E 主候选 | 2 | 4 | 32 | 192 | 188 | 2 | 390 |
| H5-F | 2 | 2 | 32 | 192 | 188 | 4 | 772 |
| H5-G | 2 | 2 | 64 | 160 | 158 | 4 | 644 |

请在看到新综合结果前冻结原始表、预测脚本、假设及源码哈希，记录时间和 SHA-256。保留首次预测。H4-D 是探索点，不人为指定一个 II=1 的成功目标。若完成 H4 后用实测参数校准 H5，请在 H5 开始前单独封存第二版，并与原版分开评分。若并行启动 H5 则仅用首版评价事前预测。

执行优先级为 H3 复核 → H4-A/C → H4-B/D → H5-B/E/F → 其余点。资源允许时独立目录并行，不要因一个点失败放弃其余点。若 H3 复核与历史数据不符，先查时钟、工具、模板、开关、实例、算术及测试差异，明确基线后再作性能归因。

## 5. H4 实施细节

1. H4-A 与 H3 只改共享阵列的目标 II。检查实际 PE latency、PE achieved II、QK II、PV II、归约及其他共享调用的影响。不要沿用旧的反馈时间。
2. H4-B/C 用上一轮验证过的 K3/K4 轮转。每组有自己的 pv_row_sum 和完成值 pv_sum。不复制 PE、不增 worker，不用多个并行 runPeArray 调用点模拟更高吞吐。
3. bank=operation%K。每 K 个全局迭代，局部 wave 推进一步。每组最后一次更新完成后才切批。无效 bank 必须保留控制槽，禁止 PE 发射、部分和写入、输出更新。尤其 K=3 时，16 组占 18 个组位，末批 2 个空位共 48 步，N=432，不得错误计为384。
4. 同 bank 真实部分和反馈及完成结果到提前累加的 RAW distance=K。使用工具可识别的常数字面量或生成版本，核对 HLS 分析日志。禁止对真实依赖加 inter false。原 output_acc 的现有声明仅在每个 feature 每 tile 对更新一次的证明仍成立时保留。
5. H4-D 与 H4-C 仅改目标 I=1。检查是否真的达成、阵列 latency 是否增加、四组是否够用、时序和 DSP 是否恶化。若实际调用间隔不能达到1，给出首个限制和工具消息。即使 PE 达到1也不等于 PV、QK 达到1。若有必要推算所需 K，单独列建议，本轮不盲目扩到 K=8/16。
6. H4 需要回答三个问题。调低 I 本身能省多少？在 I=2 时四组相比双组能额外省多少？三组与四组若实际 II 相同，差距是否来自补位和控制开销？

## 6. H5 实施细节

本轮 H5 的主实验采用加宽连续波前。每个 bank 在重新填充前连续送入 W 个特征。不要把扩大 W 说成已经实现了任意组之间的无缝衔接。若以后另做跨组接续，应另编号并按相同标准验收。

主实验只改变 W 及其必需的编译期尺寸与边界。沿用现有 H3 调度关系。

~~~text
G = ceil(D/W)
batches = ceil(G/K)
group = batch*K + bank
feature_base = group*W
active_contexts = clamp(D-feature_base, 0, W)
s = 本 bank 当前局部步号，范围 0..R+W-1
context = s-row
有效波前阶段为 s < R+W-1
完成结果索引为 completed_context = s-R
~~~

- 每行仅访问合法 context。row=0 从零开始，非首行从 pv_row_sum[bank][row][col] 读。先构造全部操作数，调用一次共享 PE，再将非末行结果交给 row+1，末行结果写 pv_sum[bank][context][col]。
- 同一 bank 下一步读取完成值。0<=completed_context<active_contexts 时，按原顺序执行 alpha×old_output_acc+pv_sum。每个有效 feature 恰好更新一次，包括最后一个。不要对每个特征重新触发完整清零。
- 应保留父版的数组分区、输出更新、访存与算术。W 扩大时，完整分区的 pv_sum[K][W][8] 可能增加选择器、FF、布线负担。检查 v_tile 读取、output_acc 地址、末行交接、bank 选择和写使能。主实验不要顺手优化，否则无法隔离 W。
- K=4、W=64 时只有两组有效特征，四个 bank 有两个为空，主矩阵不采用该组合。四组 W=32 与双组 W=64 都能整分全部特征。对比两者可观察减少调度步数和缩短 II 的权衡。
- H5-E 与 H5-F 同 I、同 W、同 N 和 A，只改变 K，是最重要的同工作量对照。H5-B 与 H5-F 同 K、同 W，只改变 I。H4-C 与 H5-E 只改变 W。H5-A/B/C 相对 H3 反映原 PE 配置下的独立 W 增益。
- 如果 W 增大导致严重资源膨胀，先保留失败数据，报告是否值得另做每 bank 仅存一份待交接末行结果的版本。该版本不混入主矩阵，也不能假设其新增读写约束一定可满足。

## 7. 性能建模与计数

以下公式适用于本矩阵中 D 可整除 W、固定轮转且保留空槽的情况。非整除 W 的用例需另算有效 wave 与部分宽度，不能直接套用。

~~~text
G = ceil(D/W)
N = ceil(G/K)*K*(R+W)
A = G*(R+W-1)
每 worker 每个完整 tile 对的有效 PV MAC 数 = R*D*QUERY_BLOCK_COLS = 16384
U_wave = R*D/(R*A) = D/A
U_step = R*D/(R*N) = D/N
II_lb = max(I_PE_actual, ceil(F_PV/K))
T_PV_HLS_hat = (N-1)*II_hat+C_HLS
~~~

U_wave 指有效 PE 调用内的平均有效行比例，W=8/16/32/64 时约为 34.78%/51.61%/68.09%/81.01%。U_step 额外计入收尾和空 bank。两者均未计算等待拍、Softmax 和 AXI，不能当成整核实测利用率。尾 tile 有效 query/key 以及 causal 掩码所致的无效工作另计。

计数脚本只核查理想调度。另写或复用独立的源码级枚举，验证每次部分和读均来自对应 bank、组、特征的前一物理行，首行起零，末行先产生后消费，每个输出仅更新一次，空 bank 无副作用。区分源码枚举、综合推断与波形实测。

预测依据如下。

- I_target=5 沿用 H3 假设，I_PE=5、F_PV≈10、K=2 时 II=5，C_HLS=11。
- I_target=2 的参数从 PE8 历史移植，未经 PE16 验证。假设 I_PE=2、F_PV≈6，K=2 的反馈下界为3，因 PE8 曾出现 HLS 200-875，条件预测为4。K=3、4 预测为2。K=2/3/4 的 C_HLS 分别借用 PE8 的8/10/8。该兼容性修正是特定工具经验，不是普遍整除定律。
- 增大 W 后假设上述参数不变，需通过新综合验证。I_target=1 无可靠校准，首轮只登记结构计数。
- 提取每个候选真实 II 和 C_HLS=T_PV_HLS−(N−1)×II_actual。将误差分解为步数、II 和固定项。使用实测参数回算时标注为事后解释。反馈 F 优先用调度读写、相关依赖告警、同 bank 时序验证，不能只用 K×II 倒推后声称预测正确。
- 不把 HLS 循环数直接当 RTL 请求数。对同输入同写回，若后续完成 RTL，可用 T_req,H3−P×[(T_QK,H3−T_QK,new)+(T_PV,H3−T_PV,new)] 作差值模型，所有阶段统一使用 RTL 口径。P 为实际执行的 tile 对数。H4 改了共享 PE，行和、指数等也可能改变，必须报告模型残差和阶段归因。
- 不得将 PV 单阶段降幅当整核加速。整核比较统一给出周期降幅 (T_base−T_new)/T_base 和加速比 T_base/T_new。

## 8. 首轮必须完成的功能与综合验收

### 功能

1. 每个点完成现有本地 g++ 回归及 Vitis CSim 22/22。若本地数学 stub 与工具的随机数据位模式不同，分别按同环境对照。异常值自检以最终结果和退出码为准。
2. 至少检查 L=16 非 causal 随机、L=17 非 causal 第二块定向重缩放、L=33 非 causal 和 causal。采用 H3 参考输入和 seed=20261129。确认 L=17 的省略 alpha 探针有辨别力，L=33 两个模式使用完全相同的 Q/K/V。
3. 对照同一编译环境的 H3 direct，核对每个输入字、每个有效输出字、状态码、软件参考和输出后16字保护区。L=16/17/33 的有效64位输出数为 1024/1088/2112。逐地址逐位比较，记录第一处差异；哈希只能辅助。额外用例可使用测试副本，在一次 C 仿真内批量运行，不要为不同 L 重做综合。
4. K3 专门核查最后一批只有 bank 0 有效。W64 核查两个 bank 的边界特征 0、63、64、127。K4 W32 核查 31/32、63/64、95/96 和最后一次收尾。补充 L=32 或 L=64 的无尾 tile 测试，避免只用尾块衡量加速。
5. 若只在 C 仿真通过，不得写成 RTL 验收。源码正确但出现时序或面积风险的点保留记录，不能删掉这些结果。

### 硬件证据

每个 worker 分开提取，保存原始日志、关键报告行号、调度文件和 RTL 实例清单。

- runPeArray 目标/实际 II、latency，QK 和 PV 各自的目标 II、实际 II、循环次数、迭代延迟、循环周期。列累加器 latency/II、行和、指数等复用 PE 的其他阶段及内部 run 静态最小延迟。
- 查 HLS 200-880、200-875、200-885、200-1470 及实际出现的时序、资源冲突、RAW/WAW/WAR 记录。追踪具体变量、源码行、distance、被拒绝的 II 和最终 II。若没有明确告警，标为原因待查。
- 保存每 worker 的 PV LUT、FF、MUX LUT、共享 PE 模块资源和顶层 LUT、FF、DSP、BRAM、URAM、Estimated Clock。核对生成 Verilog 中两个 worker 各只有一套 runPeArray 和一套列累加器，不能仅凭 DSP 数推断。降低 II 可能使共享 PE 内部算术单元增加，保留资源代价，不为维持 352 DSP 而篡改算术。
- 10−2.7=7.3 ns 是 HLS 有效预算。超过者单列时序风险，等于预算无正裕量。CSynth 成功不代表布线后 100 MHz 可用。若资源超过器件容量，标明超限。
- 若仅有 HLS 结果，列出 PV 最快点、QK+PV 最快点、满足资源和时序初筛的候选及其 Pareto 权衡。QK+PV 仅为阶段代理。未测完整请求时，不得宣布整核最快。

## 9. 选择性执行的第二阶段，需用户明确启用

仅当用户明确指定执行本节的 RTL 或 OOC 时才启动对应部分。未启用时请在交付包中列明推荐候选和下一步命令。启用后按以下顺序执行，不需重复首轮已经核验的工作。

### 9A. Verilog RTL CoSim

- 选择 H3 direct、H4-C 和 H5-E。若某主候选失败或另一版本明显占优，则完整记录原因，选各阶段通过功能及综合初筛的实际最佳点，必要时补充同条件对照。
- 先做 L16、L17 定向、L33 非 causal/causal。再做 H3 与最终候选的 L128 非 causal。L256、512、1024 仅在明确要求长序列扩展时执行，优先减少大波形，保留必要的事件记录与结果证据。
- 同一时钟和 AXI 模型，主口径为首次采样 ap_start 到 ap_done，另列工具事务延迟。逐位核对 AXI 地址、写数据、数量、WSTRB、WLAST、响应及保护区，采集两路 QK/PV 周期、同 bank 间隔、相邻有效发射间隔、空槽边界、首末写和最终完成时间。不能假设旧脚本中的层次名、组宽、K、数据量和波形时长仍正确。
- H3 历史顶层参考为 L16 8587、L17 24038、L33 非 causal 48602、causal 36617。历史 H3 单 tile 对的 PV 为 HLS 1926、RTL 1927，QK RTL 1281。发现口径差异先定位。
- 在非 causal 下，以 4×L²×D 计有用 FLOP，以实际请求周期换算每拍有用 FLOP。若按100 MHz 估算时间和 GFLOP/s，明确是频率假设或 OOC 通过的核级换算。不得称为板测。对 causal 单独定义有效运算量。

### 9B. Vivado OOC

- 对 H3 和最终候选复用归档的同器件、同范围 OOC Tcl/XDC 和100 MHz 约束，核对历史综合、实现策略及顶层端口处理。记录原始 post_route_timing、utilization、route_status，报告 setup/hold、WNS、TNS、WHS、THS、资源与布线状态。
- 历史 H3 direct 的布线结果为 413259 LUT、208002 FF、352 DSP、WNS +0.078 ns，基准时序裕量很小。不要把 HLS 顶层 LUT 与布线 LUT 混比。不能放宽约束来宣称候选通过。

## 10. 最终交付

请输出独立可复现目录，至少包含以下内容。

~~~text
实验报告.md
复现.md
predictions/          首次预测、二次预测如有、冻结记录和哈希
src/                  干净源码或可还原的基线与生成器
patches/              配置和设计改动，测试改动另列
scripts/              构建、复算、逐位检查、结果抽取、可选第二阶段入口
evidence/             各点原始日志、报告、关键调度和实例清单
results.csv           每点每 worker 一行，带路径索引
comparison.csv        每设计一行，含 H3 相对值、匹配对照和风险
bitwise.csv
prediction_errors.csv
failures.csv
figures/
SHA256SUMS
完整复现包.zip
~~~

请从 CSV 自动生成三张报告图，分别展示 I 与 K 对 QK/PV 的影响、W 对步数及实际 PV 周期的影响、性能与 LUT/FF/DSP 的权衡。用不同标记标出预测、HLS、RTL 和时序风险点，缺失数据留空。打包后检查 ZIP 可读、文件和脚本可复算，原始构建目录无需全部放入 ZIP。

报告开头用通俗中文回答以下问题。

1. PE16 的共享 PE 实际能否达到 II=2 或1，代价是什么？与 PE8 的表现有何差异？
2. 四组什么时候比双组快？与三组相比的收益是否只是少了空槽？
3. H5 的 W 扩大后，N 是否按预期下降？节省的步数是否被 II、反馈或资源增长抵消？
4. 双组 W64 和四组 W32 谁更快，谁更省资源？为什么？同 W32 的双组、四组结果是否支持解释？
5. 降低 I 是否连带改变 QK、Softmax 其他阶段？下一处瓶颈是 QK、PV、数据搬运还是其他阶段？证据不足就保留判断。
6. 分开列出已证实事实、预测失败及未验证推断。推荐一个性能候选和一个资源均衡候选，说明是否值得继续做 H6 或先补 RTL/OOC。
7. 明确哪些是新增结果、历史参考或理论预测。即使 H3 仍是最优方案也如实报告。

收到本任务书后请实际执行首轮，不要只写计划。工具不可用时先做全部可完成的独立工作，保留真实报错和恢复入口，不得虚构通过结果。
