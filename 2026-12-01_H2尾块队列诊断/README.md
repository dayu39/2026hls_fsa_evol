# H2 尾块 FIFO 与连续请求诊断

被测源码 `H2/`、对照源码 `B/` 均复制自 `../2026-12-01_H2多Tile与H1提前累加/`，设计源码未改。`B_two/`、`H2_two/` 仅为同一 RTL 实例连续两笔请求修改了相同的测试入口与 Tcl 宏；设计代码保持各自 B/H2 版本。工作站目录为 `/home/fpga_user/H2_tail_20261201/`。

配置：Vitis HLS 2024.2，VU37P `xcvu37p_CIV-fsvh2892-2-e`，PE16/head128，10 ns 目标时钟，2.7 ns uncertainty。

## 单笔原始快照复查

旧快照来自 `/home/fpga_user/H1_H2_20261201/{B,H2}/hls/fsa_stream_split_d/build/solution1/sim/verilog`。下列命令重放 XSim，记录顶层、数据流阶段与 `output1` FIFO 的 `if_num_data_valid`、`full_n`、`empty_n`、读写与复位：

```bash
bash /home/fpga_user/H2_tail_20261201/run_queue_diag_remote.sh H2
bash /home/fpga_user/H2_tail_20261201/run_queue_diag_remote.sh B
python3 analyze_queue_diag.py evidence/H2_queue_diag.vcd evidence/H2_queue_diag.json
python3 analyze_queue_diag.py evidence/B_queue_diag.vcd evidence/B_queue_diag.json B
```

`capture_queue_diag.tcl` 会打印所有实际找到的 `QUEUE_SIGNAL` 路径；`evidence/*queue_diag_replay.log` 保留该清单。解析脚本按 `ap_clk` 上升沿计算 `write && full_n`、`read && empty_n`。根据信号路径和生成 Verilog，`output1_U` 为深度 8 的 FIFO，其 `reset` 接 `runQueryTile.ap_rst`。

## 两笔连续请求

使用同一份 `B_two`/`H2_two` testbench，各运行：第一笔 L=17、非 causal、随机种子 `20261129`，第二笔 L=16、非 causal、不同种子 `20261201`；每笔都清空主机端 Q/K/V/O 数组并检查数学参考与尾部 16 个保护 word。testbench 连续调用同一个 HLS 顶层，不在两次调用之间执行显式复位。VCD 中仍需核对实际 reset 和两次 `ap_start/ap_done`：

```bash
cd /home/fpga_user/H2_tail_20261201/B_two # H2_two 同理
bash ./run_timeline.sh
```

两边输入指纹应分别为 `0xe9108579d15a45f3`、`0x2adaf4859319c359`。C 仿真和 Verilog RTL CoSim 的两笔均通过，原始运行日志及 CoSim 报告在 `evidence/`。`run_two_remote.sh` 可并行启动两份完整 Vitis 流程。

完整流程完成后，在工作站分别复放同一个 XSim 快照：

```bash
bash /home/fpga_user/H2_tail_20261201/replay_two_remote.sh B
bash /home/fpga_user/H2_tail_20261201/replay_two_remote.sh H2
```

在本地此目录执行（PowerShell），复制原始波形和已解析的 AXI 事件，再生成逐拍 FIFO 数据与对照：

```powershell
scp FSA-FPGA-NM37-tailBox:/home/fpga_user/H2_tail_20261201/B_two/hls/fsa_stream_split_d/build/solution1/sim/verilog/queue_diag.vcd evidence/B_two_queue_diag.vcd
scp FSA-FPGA-NM37-tailBox:/home/fpga_user/H2_tail_20261201/H2_two/hls/fsa_stream_split_d/build/solution1/sim/verilog/queue_diag.vcd evidence/H2_two_queue_diag.vcd
scp FSA-FPGA-NM37-tailBox:/home/fpga_user/H2_tail_20261201/B_two_axi_events.json evidence/B_two_axi_events.json
scp FSA-FPGA-NM37-tailBox:/home/fpga_user/H2_tail_20261201/H2_two_axi_events.json evidence/H2_two_axi_events.json
python3 analyze_queue_diag.py evidence/B_two_queue_diag.vcd evidence/B_two_queue_diag.json B
python3 analyze_queue_diag.py evidence/H2_two_queue_diag.vcd evidence/H2_two_queue_diag.json H2
python3 compare_two_requests.py
```

结果见 [诊断报告](./诊断报告.md)。两笔请求的 H2 Verilog CoSim PASS；第一次 `ap_done` 时 FIFO 为 8/8，第二笔开始后读完上一笔尾块，未发生中间 reset，输出逐个 WDATA 与 B 一致。此次只做诊断，设计源码未改。设计源码一致性与两笔 testbench 差异见 `evidence/source_audit.txt`。
