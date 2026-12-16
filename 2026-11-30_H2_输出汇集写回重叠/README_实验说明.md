# H2：B 版输出汇集与 AXI 写回重叠

实验开始：2026-11-30，Asia/Shanghai。远端目录：`/home/fpga_user/H2_output_overlap_20261130`。

## 源码与单变量

- `baseline/` 与 `candidate/` 均从交接包 `B版_4bc3ca3_完整工程.zip` 的 `B_4bc3ca3/` 解出，源提交 `4bc3ca3fb11fb124107dba53707fce7343f17f51`。
- 两边覆盖了同一份历史固定 tile testbench 和 HLS Tcl，并在 testbench 同时增加了输出指纹与首 16 个保护 word 检查。两边验证代码相同。
- **设计源码只有** `candidate/src/stream/split_d/split_d_controller.cpp` 与基线不同。候选把 `gatherQueryTile` 的整块 `normalized` 缓冲及其后的 `storeOutputTile` 调用，替换为独立的 `packQueryTile` 和 `writeQueryTile` DATAFLOW 阶段。打包端每拍读一个 FP32，每两个值复用 `dma_pack_acc_word` 生成一个 64-bit word，深度 64 的中间 FIFO 接原 O AXI 端口。无效 query 行仍从 worker 流读取，但不向写端发送 word。
- `baseline_dump/` 与 `candidate_dump/` 是只用于 CSim 逐 word 打印的验证副本；其设计源码分别与对应的正式目录一致。

## 固定输入和命令

Vitis HLS 2024.2、`xcvu37p_CIV-fsvh2892-2-e`、PE16、head128、10 ns、uncertainty 2.7 ns。testbench 固定非 causal、L=16、种子 20261129。双方 CSim 均打印输入指纹 `0x73c226fe031dd65`。

在工作站对 `baseline` 和 `candidate` 分别执行：

```bash
cd /home/fpga_user/H2_output_overlap_20261130/baseline  # 或 candidate
bash ./run_timeline.sh
```

脚本设定 `RUN_CSIM=1 RUN_COSIM=1 EXPORT_IP=0 FSA_SPLIT_D_PE_DIM=16 FSA_SPLIT_D_HEAD_DIM=128`，依次运行固定输入 CSim、CSynth 和 Verilog RTL CoSim，完整日志位于各目录 `evidence/vitis_timeline.log`。

完整 22 例数值回归（含非整 tile 和新增保护区检查）另用 CSim-only Tcl 执行，避免其重复综合：

```bash
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
cd /home/fpga_user/H2_output_overlap_20261130/baseline  # 或 candidate
FSA_SPLIT_D_PE_DIM=16 FSA_SPLIT_D_HEAD_DIM=128 \
  vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_regression.tcl \
  > regression.log 2>&1
```

位级对照采用 `baseline_dump/` 和 `candidate_dump/` 下相同的 `run_dump.tcl`，只运行固定输入 CSim，每个输出 word 打印 `[h2-output-word] index hex`；比较 0–1023 共 1,024 行。两份原始转储日志在 `evidence/`。

波形采集脚本 `capture_h2_top.tcl` 已在历史 B 的 XSim 快照验证，`analyze_h2_vcd.py` 从采样时钟边沿提取顶层 `ap_start/ap_done`、AXI W/B 握手、WLAST 和 worker 1 输出接受事件。历史快照复现 `ap_done=11622`、AXI 首写 `10498`、末写 `11551`、末响应 `11617`。

## 验收范围

固定输入逐位一致、22 例 CSim 和保护区检查已独立完成；CSynth、RTL CoSim、资源和完整事务周期以同文件夹的最终报告及原始证据为准。该实验不包含 Vivado 布局布线、NM37 上板或显式注入的 AXI 背压。
