# M2-SW 与 PE8 反馈模型

## Current State

六个点（M2_SW PE16、H1/H3/M1/M2 PE8、M2_SW PE8）均已完成本地 g++、Vitis CSim 和 CSynth。两套 PE/累加器保持不变。PE16 M2_SW II5、1926 拍，较 M2 少2695 拍。PE8 动态两点 F=10，II10/5，冻结的线性 F=16 外推失败。M2_SW PE8 II5，降低 MUX 资源。

## Working Set

D 盘 aftermid/2026-12-21_M2SW与PE8反馈模型验证；远端 NM37 ~/FSA_M2SW_PE8_20261221。上一轮 PE16 四点原报告和部分原始证据保存在 history/。预测、实验源、归档 Vitis 产物及分析脚本都保留。完整报告见 实验报告.md，模型失败详情见 模型验证报告.md。

## Validation

六点的 22/22 回归均通过，固定及重缩放用例逐位一致。工作站封存预测后再综合。原 M1/M2 PE16 的 din7 多写与 wire 绑定相关；SW 和 PE8 local store 短反馈。分析使用 HLS 调度状态与生成 RTL 静态证据。真实 RTL CoSim、物理实现与板测留待后续。

## Handoff

本轮研究范围已全部执行（含可选的 PE8 SW）。后续需要对绑定与控制进一步隔离干预，并在新配置做真正的事前预测。保留冻结的失败结果。具体下一轮建议见 实验报告.md。
