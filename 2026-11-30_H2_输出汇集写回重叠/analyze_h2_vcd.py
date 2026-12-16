"""Read selected XSim VCD and report handshakes on rising clock edges."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

vcd = Path(sys.argv[1])
out = Path(sys.argv[2])
top = "/apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d/"
names = {
    "ap_clk", "ap_start", "ap_done", "m_axi_o_gmem_WVALID",
    "m_axi_o_gmem_WREADY", "m_axi_o_gmem_WLAST",
    "m_axi_o_gmem_BVALID", "m_axi_o_gmem_BREADY",
}
scope: list[str] = []
ids: dict[str, str] = {}
values: dict[str, str] = {}
events: dict[str, list[int]] = defaultdict(list)
header = True
time_ps = 0
first_edge_ps = None
last_clk = "x"


def value(name: str) -> str:
    return values.get(ids.get(name, ""), "x")


def sample(t: int) -> None:
    global first_edge_ps, last_clk
    clk = value("ap_clk")
    if clk == "1" and last_clk == "0":
        if first_edge_ps is None:
            first_edge_ps = t
        edge = (t - first_edge_ps) // 10000
        for name in ("ap_start", "ap_done", "m_axi_o_gmem_BVALID"):
            if value(name) == "1":
                events[name].append(edge)
        if value("m_axi_o_gmem_WVALID") == "1" and value("m_axi_o_gmem_WREADY") == "1":
            events["axi_write_beat"].append(edge)
            if value("m_axi_o_gmem_WLAST") == "1":
                events["axi_burst_last"].append(edge)
        elif value("m_axi_o_gmem_WVALID") == "1" and value("m_axi_o_gmem_WREADY") == "0":
            events["axi_write_backpressure"].append(edge)
        if value("worker1_write") == "1" and value("worker1_full_n") == "1":
            events["worker1_output_accepted"].append(edge)
    last_clk = clk


with vcd.open("r", encoding="ascii", errors="replace") as file:
    for line in file:
        line = line.strip()
        if header:
            if line.startswith("$scope "):
                scope.append(line.split()[2])
            elif line.startswith("$upscope"):
                scope.pop()
            elif line.startswith("$var "):
                fields = line.split()
                path = "/" + "/".join(scope + [fields[4]])
                if path.startswith(top) and path[len(top):] in names:
                    ids[path[len(top):]] = fields[3]
                if "/runQueryBlock_1_U0/output1_write" in path and path.endswith("/output1_write"):
                    ids["worker1_write"] = fields[3]
                if "/runQueryBlock_1_U0/output1_full_n" in path and path.endswith("/output1_full_n"):
                    ids["worker1_full_n"] = fields[3]
            elif line.startswith("$enddefinitions"):
                header = False
            continue
        if not line or line.startswith("$"):
            continue
        if line.startswith("#"):
            sample(time_ps)
            time_ps = int(line[1:])
        elif line[0] in "01xXzZ":
            values[line[1:]] = line[0].lower()
        elif line[0] in "bB":
            bits, code = line.split()
            values[code] = bits[1:].lower()
sample(time_ps)

required = names | {"worker1_write", "worker1_full_n"}
missing = sorted(required - ids.keys())
if missing:
    raise SystemExit(f"Missing VCD signals: {missing}")
origin = events["ap_start"][0]
result = {
    "input_vcd": str(vcd),
    "origin_ap_start_edge": origin,
    "events": {name: [cycle - origin for cycle in cycles] for name, cycles in sorted(events.items())},
}
out.write_text(json.dumps(result, indent=2), encoding="utf-8")
for name, cycles in result["events"].items():
    print(f"{name}: count={len(cycles)} first={cycles[0]} last={cycles[-1]}")
