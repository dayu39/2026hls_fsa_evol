"""Extract clock-edge events from the selected XSim VCD; no RTL modification."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VCD = ROOT / "timeline_selected.vcd"
OUT = ROOT / "timeline_events.json"


def label_for(path: str) -> str | None:
    top = "/apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d/"
    if not path.startswith(top):
        return None
    rest = path[len(top) :]
    if "/" not in rest:
        return "top." + rest
    for w in (0, 1):
        anchor = f"/runQueryBlock_{w}_U0/"
        if anchor not in rest:
            continue
        sub = rest.split(anchor, 1)[1]
        if "/grp_runPeArray_fu_5762/" in sub:
            name = sub.rsplit("/", 1)[1]
            if name.startswith("ap_return_"):
                return f"w{w}.pe.expflag_" + name.removeprefix("ap_return_")
            return f"w{w}.pe." + name
        if sub.startswith("grp_reciprocalColumns_fu_"):
            return f"w{w}.rec." + sub.rsplit("/", 1)[1]
        if sub.startswith("grp_runAccumulatorColumns_fu_"):
            return f"w{w}.acc." + sub.rsplit("/", 1)[1]
        if sub.startswith("grp_runQueryBlock_"):
            return f"w{w}.outline." + sub.rsplit("/", 1)[1]
        if "/" not in sub:
            return f"w{w}.worker." + sub
    return None


paths: dict[str, str] = {}
ids: dict[str, str] = {}
values: dict[str, str] = {}
scope: list[str] = []
events: dict[str, list[int]] = defaultdict(list)
exp_hits: dict[str, list[list[int]]] = defaultdict(list)
last_clock = "x"
time_ps = 0
first_edge_ps = None
edges = 0


def value(label: str) -> str:
    id_code = ids.get(label)
    return values.get(id_code, "x") if id_code else "x"


def sample(t: int) -> None:
    global last_clock, first_edge_ps, edges
    clk = value("top.ap_clk")
    if clk == "1" and last_clock == "0":
        if first_edge_ps is None:
            first_edge_ps = t
        edge = (t - first_edge_ps) // 10000  # 10 ns clock, 1 ps VCD unit
        edges += 1
        for label in ids:
            if label == "top.ap_clk" or ".expflag_" in label:
                continue
            if value(label) == "1":
                events[label].append(edge)
        if value("top.m_axi_o_gmem_WVALID") == "1" and value("top.m_axi_o_gmem_WREADY") == "1":
            events["top.output_transfer"].append(edge)
        for port in ("q", "k", "v"):
            if value(f"top.m_axi_{port}_gmem_RVALID") == "1" and value(f"top.m_axi_{port}_gmem_RREADY") == "1":
                events[f"top.{port}_input_transfer"].append(edge)
        for w in (0, 1):
            if value(f"w{w}.pe.ap_start") == "1" and value(f"w{w}.pe.ap_ready") == "1":
                events[f"w{w}.pe.accepted"].append(edge)
            if value(f"w{w}.acc.ap_start") == "1" and value(f"w{w}.acc.ap_ready") == "1":
                events[f"w{w}.acc.accepted"].append(edge)
            if value(f"w{w}.rec.ap_start") == "1" and value(f"w{w}.rec.ap_ready") == "1":
                events[f"w{w}.rec.accepted"].append(edge)
            if value(f"w{w}.worker.output{w}_write") == "1" and value(f"w{w}.worker.output{w}_full_n") == "1":
                events[f"w{w}.worker.output_transfer"].append(edge)
            if value(f"w{w}.pe.ap_done") == "1":
                hits = sum(value(f"w{w}.pe.expflag_{i}") == "1" for i in range(256, 384))
                exp_hits[f"w{w}.pe.done_exp_hits"].append([edge, hits])
    last_clock = clk


in_header = True
with VCD.open("r", encoding="ascii", errors="replace") as f:
    for raw in f:
        line = raw.strip()
        if in_header:
            if line.startswith("$scope "):
                scope.append(line.split()[2])
            elif line.startswith("$upscope"):
                scope.pop()
            elif line.startswith("$var "):
                parts = line.split()
                path = "/" + "/".join(scope + [parts[4]])
                label = label_for(path)
                if label:
                    paths[label] = path
                    ids[label] = parts[3]
            elif line.startswith("$enddefinitions"):
                in_header = False
            continue
        if not line or line.startswith("$"):
            continue
        if line.startswith("#"):
            sample(time_ps)
            time_ps = int(line[1:])
        elif line[0] in "01xXzZ":
            values[line[1:]] = line[0].lower()
        elif line[0] in "bB":
            bits, id_code = line.split()
            values[id_code] = bits[1:].lower()
sample(time_ps)

origin = events["top.ap_start"][0]
data = {
    "vcd_timescale_ps": 1,
    "clock_period_ps": 10000,
    "first_rising_edge_ps": first_edge_ps,
    "sampled_rising_edges": edges,
    "origin_top_ap_start_edge": origin,
    "paths": paths,
    "events_relative_to_top_start": {
        label: [edge - origin for edge in edge_list]
        for label, edge_list in sorted(events.items())
    },
    "exp_hits_relative_to_top_start": {
        label: [[edge - origin, hits] for edge, hits in samples]
        for label, samples in sorted(exp_hits.items())
    },
}
OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")

for label, edge_list in sorted(data["events_relative_to_top_start"].items()):
    if edge_list:
        print(f"{label}: count={len(edge_list)} first={edge_list[0]} last={edge_list[-1]}")
for label, samples in sorted(data["exp_hits_relative_to_top_start"].items()):
    print(f"{label}: count={len(samples)} first={samples[:3]} last={samples[-3:]}")
