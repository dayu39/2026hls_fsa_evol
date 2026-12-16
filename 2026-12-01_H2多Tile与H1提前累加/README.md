# H2 多 tile 补验收与 H1 提前累加实验

## 来源与目录

- `B/`：从 B `4bc3ca3fb11fb124107dba53707fce7343f17f51` 的归档副本提取。
- `H2/`：从已验收的 H2 `candidate/` 提取，设计源码未改。
- `H1/`：从原 B 复制，设计源码只改 `src/stream/split_d/split_d_controller.cpp` 的 PV 组调度。
- 三份工程的 `tests/stream/test_fsa_stream_split_d.cpp` 和 `hls/fsa_stream_split_d/run_hls.tcl` 同步增加可选择的 RTL 测试长度与输入模式；这不改变设计源码。

工作站目录为 `/home/fpga_user/H1_H2_20261201/`。使用 Vitis HLS 2024.2、`xcvu37p_CIV-fsvh2892-2-e`、PE16、head128、时钟 10 ns、uncertainty 2.7 ns。

## 运行命令

```bash
cd /home/fpga_user/H1_H2_20261201/B # H2 同理
FSA_RTL_TIMELINE_LENGTH=17 bash ./run_timeline.sh
```

`run_timeline.sh` 运行 CSim、CSynth 和 Verilog RTL CoSim。`L=17` 使用 `20261129` 随机种子、非 causal。输入指纹应为 `0xe9108579d15a45f3`，有效输出 1088 个 64-bit word。

H1 第一阶段只运行 CSim 与 CSynth：

```bash
cd /home/fpga_user/H1_H2_20261201/H1
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
RUN_CSIM=1 RUN_COSIM=0 EXPORT_IP=0 \
  FSA_SPLIT_D_PE_DIM=16 FSA_SPLIT_D_HEAD_DIM=128 \
  FSA_RTL_TIMELINE_LENGTH=16 \
  vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_hls.tcl
```

`FSA_RTL_TIMELINE_PATTERN=1` 会把固定测试入口切换成 `RescaleSecondTile`，用于 L=17 跨 KV tile 重缩放检查。未设置时使用原 `Random` 模式。

定向逐 word CSim 使用 `B_directed/`、`H1_directed/` 中相同的打印 testbench，设计源码各自与 B/H1 相同：

```bash
bash /home/fpga_user/H1_H2_20261201/run_directed_csim.sh
bash /home/fpga_user/H1_H2_20261201/run_h1_regression.sh
```

前者依次对 B、H1 执行 `run_directed.tcl`，后一条在 H1 执行原有 22 例 CSim-only 回归。H1 的固定输入 RTL CoSim 在 CSynth 完成后用 `run_h1_cosim.sh` 复用同一已综合 solution，不重跑设计综合。

`capture_axi_top.tcl` 用 XSim 重放 CoSim 快照，采集顶层 `ap_start/ap_done`、AXI AW/W/B 及 worker 1 输出握手；`analyze_axi_vcd.py` 从同一时钟边沿提取周期和有效 WDATA。所有新测量必须以第一次顶层 `ap_start` 为第 0 拍。

本轮 H1 已通过固定 RTL 逐位对照且整笔提前 1,120 拍。归档 H2 的 L=17 单笔外部输出通过，但尾块 worker 1 的 FIFO 填充数据未被读取，因此本轮不创建 H1+H2 组合；详情见 [验收报告](./验收报告.md)。

重放已综合的 XSim 快照：

```bash
bash /home/fpga_user/H1_H2_20261201/replay_one.sh H2
bash /home/fpga_user/H1_H2_20261201/replay_one.sh B
bash /home/fpga_user/H1_H2_20261201/replay_one.sh H1
```

第一条使用 `capture_axi_top.tcl`，H1 使用 `capture_h1_overlap.tcl`，均由 `analyze_axi_vcd.py` 提取顶层事件与有效 WDATA。归档 B 的 L=16 快照使用 `replay_archived_B_L16.sh` 重放，用来与 H1 固定输入逐位比较。H2 尾块读取量的复查需要使用本目录更新后的 `capture_axi_top.tcl`，其中记录 `output1_read` 与 `output1_empty_n`。
