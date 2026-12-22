# M1/M2 部分和映射对照

## Current State
2026-12-21 四格主实验完成。本地与远端两套环境均通过完整测试、定向逐位对照，四版综合完成。
## Current Working Set
D:/workspace/hls/aftermid/2026-12-21_M1M2，远端 ~/FSA_M1M2_20261221。报告、结果 CSV、源码、日志、生成 RTL、调度 XML 均在本目录。独立于 H3 参考工程。
## Next Actions
本轮已完成；后续建议在独立实验测试动态 context 的每槽统一提交与 PE8 外推。
## Validation Status
H1/direct/M1/M2 的 PV II=10/5/24/12，PV=3841/1926/9217/4621。两路一致。共享 PE 9/5，两实例。原 CSim 四版 22/22，L16/L17 同环境逐字通过。
## Context Handoff Summary
调度 XML 显示固定行写状态 13，动态 context 13–27，对应反馈 10/24；M1/M2 具相同的半数 II 下降比例，但动态双组无法饱和 PE。无新 RTL/布局布线/IP/上板。
