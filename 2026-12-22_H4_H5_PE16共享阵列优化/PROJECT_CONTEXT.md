# H4/H5 PE16 共享阵列研究

## Current State
H3 基线完整重跑精确复现历史 1926 PV、1281 QK、两 PE、相同资源。H4-A/B/C/D 五点（含 H3）均通过完整 CSynth 和 25组远端逐字对照，本地12点60组逐字通过。H4 的 PV II/周期分别4/1540、2/872、2/774、1/392；A/B/C 冻结预测精确命中，D 时钟估计7.429ns 超7.3预算。H4阶段报告已写。H5-B/E/F W32 首批三点回归与批量 CSim 通过，综合运行中；其余4点在同一后台批次后续自动启动。

## Current Working Set
D:/workspace/hls/aftermid/2026-12-22_H4_H5_PE16共享阵列优化；远端 ~/FSA_H4_H5_20261222。预测清单 1580文件封存时间 2026-12-22 12:55:53 +08:00。H3/H4 中间证据已下载并校验。远端 batch.sh 及 collect_on_done.sh 后台运行；本地 scripts/receive.py 定时等待并自动下载全量证据、复算。

## Next Actions
继续等待 H5 全部7点。核对所有退出码与归档，复算 results/comparison/prediction_errors/bitwise，分析 H5 的 W 对 II/反馈及资源影响，生成最终报告与完整 ZIP、解压复算。若失败按新 attempt 保留日志并排查。

## Validation Status
H3/H4 全部收齐。H5 首批在综合，其余未启动。RTL/OOC 明确未执行。14:22 网络短时中断、14:31 恢复，工作站作业持续运行。连接诊断保存在 evidence/connection_diagnosis.md。

## Context Handoff Summary
K3 尾批48空槽，K4 与K3相同 II 但少98拍（96步数、2固定项）。H4-A 真实 RAW 拒绝II2，200-875 拒绝II3；QK/行和目标5因共享函数不兼容达成6。H4-D 的 PV critical path 是 PE 返回调用7.042ns+partial store0.387ns，需要继续实测前时序评估。后续 H5 冻结预测保留原版。