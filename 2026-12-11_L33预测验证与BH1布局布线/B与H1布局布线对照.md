# B 与 H1 完整核布局布线对照

**B 和 H1 均完成布线，并满足本次核级 OOC 的 100 MHz 时序约束。** 运行使用 Vivado 2024.2 Build 5239630，目标为 NM37 上的 VU37P `xcvu37p_CIV-fsvh2892-2-e`、16×16 PE、head128 和 10.000 ns `ap_clk`。测量对象是归档 HLS RTL 的完整 `fsa_stream_split_d` 顶层，包含 Q/K/V/O 的 AXI4 master、AXI4-Lite 控制和计算逻辑。两版复用同一个 Tcl 和 XDC。[OOC 流程](https://docs.amd.com/r/2024.2-English/ug901-vivado-synthesis/Setting-a-Bottom-Up-Out-of-Context-Flow)

| 布线后指标 | B | H1 | H1 相对 B |
| --- | ---: | ---: | ---: |
| 已路由 / 需路由网络数 | 597,887 / 597,887 | 595,239 / 595,239 | −2,648 |
| 路由错误 | 0 | 0 | 0 |
| Setup WNS（ns） | **+0.508** | **+0.340** | −0.168 |
| Setup TNS（ns） / 失败端点 | 0.000 / 0 | 0.000 / 0 | 0 / 0 |
| Hold WHS（ns） | **+0.019** | **+0.019** | 0.000 |
| Hold THS（ns） / 失败端点 | 0.000 / 0 | 0.000 / 0 | 0 / 0 |
| CLB LUT | 407,802（31.28%） | 402,097（30.84%） | **−5,705（−1.40%）** |
| FF（CLB Registers） | 196,331（7.53%） | 196,014（7.52%） | −317 |
| DSP | 352（3.90%） | 352（3.90%） | 0 |
| BRAM Tile | 7（0.35%） | 7（0.35%） | 0 |
| 本次 OOC 100 MHz | **通过** | **通过** | 两版共用 10 ns |

BRAM Tile 按 Vivado 的 36 Kb 物理块口径计数，两版各有 7 个 RAMB36/FIFO、0 个 RAMB18。WNS 和 WHS 取最终 `report_timing_summary`，与路由器日志中的中间估算分开记录。[B 时序](布线证据/ooc_B/post_route_timing.rpt) · [H1 时序](布线证据/ooc_H1/post_route_timing.rpt) · [B 利用率](布线证据/ooc_B/post_route_utilization.rpt) · [H1 利用率](布线证据/ooc_H1/post_route_utilization.rpt)

## 各 SLR 资源

| 版本 | SLR | CLB LUT | FF | DSP | BRAM Tile |
| --- | --- | ---: | ---: | ---: | ---: |
| B | SLR0 | 199,974（45.48%） | 94,696（10.77%） | 176（6.11%） | 0 |
| B | SLR1 | 203,987（47.22%） | 97,195（11.25%） | 176（5.73%） | 0 |
| B | SLR2 | 3,841（0.89%） | 4,440（0.51%） | 0 | 7（1.04%） |
| H1 | SLR0 | 197,667（44.96%） | 94,567（10.75%） | 176（6.11%） | 0 |
| H1 | SLR1 | 200,591（46.43%） | 97,007（11.23%） | 176（5.73%） | 0 |
| H1 | SLR2 | 3,839（0.89%） | 4,440（0.51%） | 0 | 7（1.04%） |

两版的计算资源主要分布于 SLR0、SLR1。SLR0↔SLR1 的跨区连接数为 B 343、H1 339，SLR1↔SLR2 为 B 866、H1 857。B 的布局阶段报告过局部拥塞，两版最终路由报告均为完全布线，DRC 摘要仅列警告和建议。[B SLR](布线证据/ooc_B/post_route_slr.rpt) · [H1 SLR](布线证据/ooc_H1/post_route_slr.rpt) · [B 路由状态](布线证据/ooc_B/post_route_status.rpt) · [H1 路由状态](布线证据/ooc_H1/post_route_status.rpt) · [B DRC](布线证据/ooc_B/post_route_drc.rpt) · [H1 DRC](布线证据/ooc_H1/post_route_drc.rpt)

## 时序余量

两条最差 setup 路径都在 worker 1。B 从调度状态寄存器到累加器内的 PWL 斜率寄存器，数据路径延迟 9.473 ns，其中布线 7.500 ns。H1 的最差路径位于 PE 阵列内，从异或结果寄存器到尾数寄存器，数据路径延迟 9.642 ns，其中布线 7.900 ns。H1 在同一 100 MHz 目标下节省了 LUT 和请求周期，setup 余量比 B 少 0.168 ns。[B setup 路径](布线证据/ooc_B/post_route_setup_paths.rpt) · [H1 setup 路径](布线证据/ooc_H1/post_route_setup_paths.rpt) · [B hold 路径](布线证据/ooc_B/post_route_hold_paths.rpt) · [H1 hold 路径](布线证据/ooc_H1/post_route_hold_paths.rpt)

两版报告均有 0 个无时钟寄存器和 0 个未约束内部端点。OOC 的 `ap_clk` 使用相同的 10 ns XDC，外部 I/O 延迟及板级时钟源位置未指定，Vivado 记录了 `HD.CLK_SRC` 缺失警告。100 MHz 结论适用于本轮 OOC 内部时序。板级时钟布线与 AXI 外部接口时序留到系统集成。[B 时钟](布线证据/ooc_B/post_route_clocks.rpt) · [H1 时钟](布线证据/ooc_H1/post_route_clocks.rpt)

## 复现及归档

首次运行的默认环境未检出适用的 Vivado 许可证，报 `Common 17-345`。显式使用工作站安装目录内已有的许可证后，两版运行均返回 0。原始成功日志、检查点和报告留在工作站 `/home/fpga_user/FSA_l33_ooc_20261211/ooc_B` 与 `ooc_H1`。最终报告已下载至本地 `布线证据/`，最初的失败日志另保存在本地 `ooc_B/` 和 `ooc_H1/`。[B 日志](布线证据/ooc_B/vivado_stdout.log) · [H1 日志](布线证据/ooc_H1/vivado_stdout.log)

在工作站的实验目录副本中执行以下命令可重复同一流程：

```bash
XILINXD_LICENSE_FILE=/path/to/vivado.lic bash run_batch.sh ooc
bash collect_ooc_evidence.sh
```

本轮的周期与预测结果另见 [L=33 预测与 RTL 实测](L33预测与RTL实测.md)。
