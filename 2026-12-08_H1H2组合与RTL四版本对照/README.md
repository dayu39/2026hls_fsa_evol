# B + H1 + H2 组合与 RTL 对照

**验收已完成。** 详细周期、逐位对照、资源、尾块 FIFO 波形与证据边界见 [验收报告.md](验收报告.md)。固定 `L=16` 的组合版 `ap_done=9,443` 拍，较 B 提前 2,179 拍；定向 `L=17` 与连续 `L=17 → L=16` 的有效输出均与 B 逐位一致。尾块第一次 `ap_done` 时内部填充 FIFO 仍满，详见报告第 6.1 节。

日期：2026-12-08。工具：Vitis HLS 2024.2；目标 `xcvu37p_CIV-fsvh2892-2-e`、16×16 PE、`HEAD_DIM=128`、10 ns 时钟、2.7 ns uncertainty。

## 源码

- `H1H2/` 从 2026-12-01 的 H2 独立工程复制，只把 H1 的 PV 调度块移入 `src/stream/split_d/split_d_controller.cpp`。`merge_h1_h2.py` 验证 H2 的原 PV 块与 B 相同后执行替换；`evidence/H1H2_vs_B.patch` 是 B 到组合版的完整算法源码差异。
- `H1H2_two/` 和 `H1H2_L17_RTL/` 为同一设计源码的独立测试副本。前者使用 `L=17 → L=16` 两笔连续请求；后者使用 `L=17` 定向跨 KV tile 重缩放。
- `H1_L17_RTL/` 与 `B_L17_RTL/` 来自各自已归档的版本，只添加不同输入模式的测试环境变量。三个定向用例的输入指纹均应为 `0x32ec1390d64ec91f`。

## 运行

工作站根目录：`/home/xiexinyu/FSA_four_20261208`。各 `run_*_remote.sh` 设置一致的设计参数，运行 CSim、CSynth、Verilog RTL CoSim；`run_regression_remote.sh` 在独立 `regression_build` 跑组合版原有 22 例 CSim。

固定 `L=16` 的四版输入指纹：`0x73c226fe031dd65`。组合版测试入口保留在 `H1H2/tests/stream/test_fsa_stream_split_d.cpp`。B、H1、H2 的同输入 RTL 报告来自此前归档实验，关键证据复制在本目录 `evidence/`。组合版结果和多 tile、连续请求结果见 `验收报告.md`。

完成 CoSim 后，用 `replay_case_remote.sh <目录名>` 在同一 XSim 快照复放，`capture_queue_diag.tcl` 记录顶层 AXI、worker 1 输出 FIFO 和各阶段控制信号。`analyze_axi_vcd.py` 与 `analyze_queue_diag.py` 只在 `ap_clk` 上升沿计数有效握手。
