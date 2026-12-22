# PROJECT_CONTEXT

## Mission

候选 `2026-11-18_PV五组交错调度` 是以 `FSA_HLS` 提交 `4a6fe4762f139075c4208d7729f2acf8e7957822` 为基础的独立 PV 调度实验。只改 `src/stream/split_d/split_d_controller.cpp`；保持 16×16/head128、VU37P、FP16乘/FP32累加、AXI、10ns/2.7ns 约束。

## Current State

- **Confirmed:** 源码、报告和证据已推送到 dayu39/2026hls_fsa_evol 的 `experiments/pv-three-candidates-20261118`，最新提交 `22a1c61`。NM37 从原实验提交 `4bc3ca3` 克隆并独立运行 Vitis HLS 2024.2。
- **Confirmed:** WSL g++ 加载本机 Vitis 2024.2 头文件编译成功，原 testbench 数学 22/22、`[PASS]`。
- **Confirmed:** 官方 CSim 22/22、0 errors，CSynth 退出码 0；PV 两个 worker 均 II16、9,965 周期；顶层 LUT 1,180,595、DSP 360、估算时钟 7.300 ns，RTL `runPeArray` 实例 2 个。与 B 相比周期更长、资源更多。
- **To verify:** RTL CoSim、Vivado 实现、物理时序及板级运行；本轮不优先选择 C。

## Current Working Set

- `src/stream/split_d/split_d_controller.cpp`：唯一相对基础提交改动的设计源码。
- `validate_local.ps1`、`validate_local_wsl.sh`：本地 C++ 检查。
- `validate_candidate.sh`：NM37 的官方 CSim/CSynth 入口。
- `README_实验说明.md`：假设、命令、门槛与风险。
- `验证报告.md`、`evidence/`：NM37 的正式结果和原始证据。

## Next Actions

1. 从同一 GitHub 实验分支或本地 `验证报告.md`、`evidence/` 查看完整验收证据。
2. 优先对 B 做后续 RTL 与物理验证；若继续研究 C，重点分析动态 lane 选择器和工具发现的距离 1 反馈。

## Validation Status

- 本地 C++ 数学：22/22，通过。
- 官方 Vitis CSim/CSynth：已执行并生成报告；功能通过，HLS 周期低于原始 baseline，但慢于 B 且面积高于 B。
- CoSim、IP 导出、Vivado、板测：未执行。

## Context Handoff Summary

本候选已完成 NM37 官方 HLS 验证。PV latency 9,965 周期、II16、顶层 LUT 1,180,595；两个 worker 的完整报告和运行日志在本地与 GitHub 的 `验证报告.md`、`evidence/`。下一阶段优先验证 B，C 保留供分析 lane 路由代价。
