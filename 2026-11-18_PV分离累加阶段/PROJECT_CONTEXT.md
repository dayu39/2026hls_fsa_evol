# PROJECT_CONTEXT

## Mission

候选 `2026-11-18_PV分离累加阶段` 是以 `FSA_HLS` 提交 `4a6fe4762f139075c4208d7729f2acf8e7957822` 为基础的独立 PV 调度实验。只改 `src/stream/split_d/split_d_controller.cpp`；保持 16×16/head128、VU37P、FP16乘/FP32累加、AXI、10ns/2.7ns 约束。

## Current State

- **Confirmed:** 源码已在 GitHub 实验分支提交 `4bc3ca3`。NM37 上从该提交克隆并独立运行 Vitis HLS 2024.2；完整证据和报告已取回本地推送工作目录，报告及证据已随提交 `22a1c61` 推送到同一 GitHub 实验分支。
- **Confirmed:** WSL g++ 加载本机 Vitis 2024.2 头文件编译成功，原 testbench 数学 22/22、`[PASS]`。
- **Confirmed:** 官方 CSim 22/22、0 errors，CSynth 退出码 0；PV 整阶段 9,600 周期，但顶层 LUT 1,828,287 超过器件总量 1,303,680，RTL `runPeArray` 实例从 2 个变成 4 个。A 不满足资源门槛。

## Current Working Set

- `src/stream/split_d/split_d_controller.cpp`：唯一相对基础提交改动的设计源码。
- `validate_local.ps1`、`validate_local_wsl.sh`：本地 C++ 检查。
- `validate_candidate.sh`：NM37 的官方 CSim/CSynth 入口。
- `README_实验说明.md`：假设、命令、门槛与风险。
- `验证报告.md`、`evidence/`：NM37 的正式结果和原始证据。

## Next Actions

1. 从同一 GitHub 实验分支或本地 `验证报告.md`、`evidence/` 查看完整验收证据。
2. 保留 A 的失败结论；若重用阶段拆分思路，先解决 PE 阵列复制与 LUT 超限。

## Validation Status

- 本地 C++ 数学：22/22，通过。
- 官方 Vitis CSim/CSynth：已执行并生成报告；功能通过，资源门槛失败。
- CoSim、IP 导出、Vivado、板测：未执行。

## Context Handoff Summary

本候选已完成 NM37 官方 HLS 验证。PV 周期改善，但 LUT 超出器件总量且 PE 阵列复制，不能继续视为合格候选。报告与原始证据已上传 GitHub，也同步在本地本候选的 `验证报告.md`、`evidence/`。
