# 共享 PE 论文研究线

## Current State
2026-12-13 完成 A、B、独立 C 与多 tile，已验证离线复算。H3 OOC 保持独立。
## Current Working Set
研究报告.md、模型说明.md、复现.md、predictions、src、evidence 和五个 raw_*.tgz。解析最终入口为 audit_final.py。原始与补抓均保留。
## Next Actions
本轮无待运行点。独立档尚未证明优于固定双组。可另行预登记新 D 的试验，另核对物理时序。
## Validation Status
16 点主流程，8 份边界回归，4 笔多 tile 重放通过。模型 4/4，固定双组和预测 II 各 3/4。独立留出三种规则同选双组。目标 II=3 四版 HLS 估算 8.013 ns，超过有效预算 7.300 ns。
## Context Handoff Summary
Ipe=2 的开发档 K4 为 4102 拍，比双组省 509 拍。C 档 K2 为 4363 拍。多 tile 仅对照 K1、2。保留首版预测，不挪作新的独立数据。
