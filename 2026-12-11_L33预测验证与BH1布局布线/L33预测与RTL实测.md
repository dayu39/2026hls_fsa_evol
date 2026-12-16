# L=33 预测与 RTL 实测

非 causal 和 causal 两组实测都与预登记的周期预测完全一致。在这两个单笔用例里，H1 每缩短一对 query/KV tile 的 PV 调度 1,120 拍，顶层请求就提前 1,120 拍完成。

| 模式 | query/KV tile 对数 | B（拍） | H1（拍） | 预测节省（拍） | 实测节省（拍） | 预测误差（拍） | 相对 B 的周期降幅 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 非 causal | 9 | 75,917 | 65,837 | 10,080 | **10,080** | 0 | 13.28% |
| causal | 6 | 54,827 | 48,107 | 6,720 | **6,720** | 0 | 12.26% |

## 波形与正确性

所有事件从顶层首次采样 `ap_start` 起算，`ap_done` 停止计时。W 和 B 只数 VALID 与 READY 同时为高的时钟上升沿。

| 用例 | 首次 W | 最后 W | 最后 B | `ap_done` | W beat / burst | 对应模式的 B/H1 输出 |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| B 非 causal | 24,558 | 75,846 | 75,912 | 75,917 | 2,112 / 33 | 逐位一致 |
| H1 非 causal | 21,198 | 65,766 | 65,832 | 65,837 | 2,112 / 33 | 逐位一致 |
| B causal | 10,498 | 54,756 | 54,822 | 54,827 | 2,112 / 33 | 逐位一致 |
| H1 causal | 9,378 | 48,036 | 48,102 | 48,107 | 2,112 / 33 | 逐位一致 |

- 四笔都只执行一次顶层调用。输入为 PE16/head128、种子 20261129，打包后的 Q/K/V 共用 FNV-1a 指纹 `0x5e11fa4b5240dd42`。非 causal 输出指纹为 `0x577f4ad5e09445aa`，causal 为 `0xb7d96501828023e6`。C 前检查、RTL 回写后的 C 后检查、数值参考及输出后 16 word 保护区均通过。
- AXI 波形包含 33 个连续的 64-beat INCR burst，字节使能全开，地址覆盖 `0x0000–0x41ff`。四笔的所有 B 响应都是 OKAY，末次响应距各自 `ap_done` 都是 5 拍。各模式 B/H1 的 WDATA 逐字比较通过，AXI 写数据的指纹与对应 C 后检查一致。
- worker 0 的内部 PV 循环握手跨度在 B 每对均为 4,962 拍，在 H1 每对均为 3,842 拍，分别观测到 9 次和 6 次。起止信号取自生成 RTL 的 PV 子模块，逐次事件列在对照 JSON。此计时口径包含模块握手，历史 HLS 循环报告的 4,961 和 3,841 拍另计，两种口径算出的差均为 1,120 拍。[波形提取 JSON](evidence/l33_comparison.json)

这次测试覆盖了参与计算的 tile 对数随 causal 改变，以及 `L=33` 末块只剩一行的情形。它支持在这个阵列、精度和写回路径下按 tile 对数预测 H1 的周期收益。预测尚未覆盖变更 PE 配置、AXI 背压或流水重叠后的系统行为。

## 归档与复现

预测在工作站时间 2026-12-11 01:52:37 +08:00 留存，随后才启动实验。[预测登记](预测登记.md) · [登记文件校验](evidence/preregistered.sha256)

B 的 89 个设计文件直接与原 `B_4bc3ca3/` ZIP 核对。H1 与 B 的设计差异仅位于 `split_d_controller.cpp`。为缩短等待，本报告采用 2026-12-08 已生成的 B、H1 XSim 快照。对每个用例复制快照和配套的 C 前后检查程序，校验快照文件，清空复制版的旧向量目录，只重新构建测试用例的 C 对象并运行四笔独立仿真。快照用的 RTL 对应两版已核对的设计源码。初始从头生成的四项 HLS 作业在得到完整复跑证据后停下。[设计差异](H1_vs_B.patch) · [B 非 causal 原始日志](evidence/B_c0_archive_replay.log) · [H1 非 causal 原始日志](evidence/H1_c0_archive_replay.log) · [B causal 原始日志](evidence/B_c1_archive_replay.log) · [H1 causal 原始日志](evidence/H1_c1_archive_replay.log)

在工作站的实验目录 `/home/fpga_user/FSA_l33_ooc_20261211` 中，可在没有对应 `replay_*` 目录的副本中执行下列命令：

```bash
mkdir -p evidence
for case in B_c0 H1_c0 B_c1 H1_c1; do
    bash replay_archived_rtl.sh "$case"
done
python3 summarize_l33.py --archived
```

本地证据已包含所有 `*_archive.vcd` 和前后检查日志。在此实验文件夹运行 `python summarize_l33.py --archived` 即可从波形重算表格和逐字对照。
