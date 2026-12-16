"""Turn parsed RTL clock events into an auditable one-tile stage table."""

from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
data = json.loads((ROOT / "timeline_events.json").read_text(encoding="utf-8"))
e = data["events_relative_to_top_start"]
hits = data["exp_hits_relative_to_top_start"]

rows = []


def add(stage: str, first: int, last: int, evidence: str) -> None:
    rows.append((stage, first, last, evidence))


for w in (0, 1):
    pe = e[f"w{w}.pe.ap_done"]
    pe_start = e[f"w{w}.pe.accepted"]
    acc = e[f"w{w}.acc.ap_done"]
    acc_start = e[f"w{w}.acc.accepted"]
    flags = hits[f"w{w}.pe.done_exp_hits"]
    pv_writes = e[f"w{w}.outline.output_acc_we0"]
    out = e[f"w{w}.worker.output_transfer"]
    assert len(pe) == len(pe_start) == 522
    assert len(acc) == len(acc_start) == 259
    assert len(pv_writes) == 128
    assert len(out) == 1024
    assert sum(n for _, n in flags) == 128
    assert [t for t, _ in flags] == pe

    exp_nonzero = [(t, n) for t, n in flags[130:138] if n]
    add(f"worker{w}: QK PE 部分和", pe[0], pe[127], "PE 完成事件 1..128；第 128 次完成后全部 score 可用")
    add(f"worker{w}: SUB_MAX 与 SCALE", pe[128], pe[129], "PE 完成事件 129..130")
    add(f"worker{w}: 有效指数权重", exp_nonzero[0][0], exp_nonzero[-1][0], "PWL PE 完成事件 131..138 且 out_exp2 命中")
    add(f"worker{w}: 全部 8 段 PWL 扫描", pe[130], pe[137], "PE 完成事件 131..138")
    add(f"worker{w}: 行和 PE 部分和", pe[138], pe[153], "PE 完成事件 139..154")
    add(f"worker{w}: running_sum 更新", acc[2], acc[2], "Accumulator 完成事件 3")
    add(f"worker{w}: PV PE 部分和", pe[154], pe[521], "PE 完成事件 155..522")
    add(f"worker{w}: PV feature 写入 output_acc", pv_writes[0], pv_writes[-1], "output_acc_we0；每 bank 128 次写入")
    add(f"worker{w}: 倒数", e[f"w{w}.rec.ap_start"][0], e[f"w{w}.rec.ap_ready"][0], "reciprocalColumns ap_start 至 ap_ready/ap_done")
    add(f"worker{w}: 最终归一化", acc[131], acc[-1], "Accumulator 完成事件 132..259")
    add(f"worker{w}: 内部结果流", out[0], out[-1], "output_write && output_full_n")

add("顶层: ap_start 到 ap_done", e["top.ap_start"][0], e["top.ap_done"][0], "顶层 ap_start/ap_done")
add("顶层: Q 读入", e["top.q_input_transfer"][0], e["top.q_input_transfer"][-1], "AXI RVALID && RREADY")
add("顶层: K/V 读入", e["top.k_input_transfer"][0], e["top.k_input_transfer"][-1], "两个 AXI 通道的 RVALID && RREADY")
add("顶层: 输出 AXI 写入", e["top.output_transfer"][0], e["top.output_transfer"][-1], "AXI WVALID && WREADY")
add("顶层: 最后写响应", e["top.m_axi_o_gmem_BVALID"][-1], e["top.m_axi_o_gmem_BVALID"][-1], "AXI BVALID")

with (ROOT / "stage_timeline.csv").open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["阶段", "首次有效/开始拍", "全部完成/最后一拍", "取值依据"])
    writer.writerows(rows)

for stage, first, last, evidence in rows:
    print(f"{stage}: {first}..{last} ({last-first} edge intervals) -- {evidence}")

out1 = e["w1.worker.output_transfer"]
gaps = [(a, b, b-a-1) for a, b in zip(out1, out1[1:]) if b-a > 1]
assert gaps == [(8380, 9399, 1018)], gaps
assert all(
    cycle not in set(e["w1.worker.output1_full_n"])
    for cycle in range(8381, 9399)
)
print("worker1 FIFO full stall:", gaps)
