"""Recompute H3 phase and AXI events from XSim VCDs and C pre/post logs."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

TOP = "/apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d/"
AXI = {
    "AW": ("AWADDR", "AWLEN", "AWSIZE", "AWBURST"),
    "W": ("WDATA", "WSTRB", "WLAST"),
    "B": ("BRESP",),
}
PREFIX = "m_axi_o_gmem_"
TRACKED = {"ap_clk", "ap_start", "ap_done"} | {
    PREFIX + name for channel, fields in AXI.items()
    for name in (channel + "VALID", channel + "READY", *fields)
}
H3_LOOP = re.compile(r"h3_pv_steps", re.I)
H1_LOOP = "VITIS_LOOP_373_33"
QK_LOOP = "VITIS_LOOP_109_1_VITIS_LOOP_110_2"
PV_NAMES = {
    "ap_start": "start", "ap_done": "done", "output_acc_we0": "output_update",
    "output_acc_address0": "output_address",
}


def signal_key(full):
    short = full.removeprefix(TOP)
    if short in TRACKED:
        return short
    worker = re.search(r"/runQueryBlock_([01])_U0/", full)
    if not worker:
        return None
    parent, name = full.rsplit("/", 1)
    leaf = parent.rsplit("/", 1)[1]
    if QK_LOOP in leaf and re.fullmatch(r"grp_runPeArray.*_ap_(start_reg|ready|done)",name):
        return worker[1], "qk", "pe_"+name.split("_ap_")[-1]
    if QK_LOOP in leaf and name in ("ap_start", "ap_done"):
        return worker[1], "qk", PV_NAMES[name]
    if H1_LOOP not in leaf and not H3_LOOP.search(leaf):
        return None
    role = PV_NAMES.get(name)
    if re.fullmatch(r"grp_runPeArray.*_ap_start_reg", name):
        role = "pe_start"
    elif re.fullmatch(r"grp_runPeArray.*_ap_ready", name):
        role = "pe_ready"
    elif re.fullmatch(r"grp_runAccumulatorColumns.*_ap_start_reg", name):
        role = "acc_start"
    elif re.fullmatch(r"bank_fu_\d+_p1", name):
        role = "bank_select"
    elif re.fullmatch(r"bank_reg_\d+", name):
        role = "bank_issued"
    elif re.fullmatch(r"bank_reg_\d+_pp0_iter2_reg", name):
        role = "bank_return"
    if re.fullmatch(r"grp_runPeArray.*_ap_done",name):
        role="pe_done"
    if name.startswith(("bank","operation_","ap_enable_reg_pp0_iter","ap_CS_fsm_pp0_stage","ap_block_pp0_stage","and_ln","ap_predicate","icmp_ln","trunc_ln","select_ln","zext_ln","urem_ln","ap_loop_init")):
        role = name
    return (worker[1], "pv", role) if role else None


def read_vcd(path):
    ids, names, scope, values, previous = {}, {}, [], {}, {}
    transaction = {key: [] for key in ("start", "done", "aw", "w", "b")}
    stages = {worker: {phase: {"start": [], "done": []} for phase in ("pv", "qk")}
              for worker in ("0", "1")}
    for phase in stages.values():
        phase["pv"].update(pe_issue=[], pe_handshake=[], acc_issue=[],
                           output_update=[], output_address=[], bank_on_issue=[], bank_on_handshake=[])
        phase["qk"].update(pe_handshake=[],pe_done=[])
        phase["pv"].update(pe_done=[],samples=[])
    extras={}
    clock, last_edge, cycle, stamp = "x", None, -1, None

    def value(key):
        return values.get(ids[key], "x")

    def rise(key):
        current = value(key)
        raised = current == "1" and previous.get(key) != "1"
        previous[key] = current
        return raised

    def sample(time):
        nonlocal clock, last_edge, cycle
        new_clock = value("ap_clk")
        if new_clock == "1" and clock == "0":
            if last_edge is not None:
                assert time - last_edge == 10000, (time, last_edge)
            last_edge = time
            cycle += 1
            if rise("ap_start"):
                transaction["start"].append(cycle)
            if value("ap_done") == "1":
                transaction["done"].append(cycle)
            for channel, fields in AXI.items():
                if value(PREFIX + channel + "VALID") == value(PREFIX + channel + "READY") == "1":
                    transaction[channel.lower()].append(
                        (cycle, *(int(value(PREFIX + name), 2) for name in fields))
                    )
            for worker, phases in stages.items():
                for phase, events in phases.items():
                    for role in ("start", "done"):
                        if rise((worker, phase, role)):
                            events[role].append(cycle)
                pv = phases["pv"]
                q=phases["qk"]
                if value((worker,"qk","pe_start_reg"))==value((worker,"qk","pe_ready"))=="1":
                    q["pe_handshake"].append(cycle)
                for kind in ("pv","qk"):
                    key=(worker,kind,"pe_done")
                    if key in ids and value(key)=="1":
                        phases[kind]["pe_done"].append(cycle)
                if len(pv["start"])>len(pv["done"]) or pv["done"][-1:]==[cycle]:
                    pv["samples"].append((cycle,{name:values.get(code,"x") for name,code in extras[worker]}))
                bank = (worker, "pv", "bank_issued")
                returned = (worker, "pv", "bank_return")
                if rise((worker, "pv", "pe_start")):
                    pv["pe_issue"].append(cycle)
                    if bank in ids and returned in ids:
                        pv["bank_on_issue"].append((cycle, value(bank), value(returned)))
                if value((worker, "pv", "pe_start")) == value((worker, "pv", "pe_ready")) == "1":
                    pv["pe_handshake"].append(cycle)
                    if bank in ids and returned in ids:
                        pv["bank_on_handshake"].append((cycle, value(bank), value(returned)))
                if rise((worker, "pv", "acc_start")):
                    pv["acc_issue"].append(cycle)
                if value((worker, "pv", "output_update")) == "1":
                    pv["output_update"].append(cycle)
                    address = (worker, "pv", "output_address")
                    if address in ids:
                        pv["output_address"].append(int(value(address), 2))
        clock = new_clock

    with path.open(encoding="ascii") as stream:
        header = True
        timescale = ""
        for raw in stream:
            line = raw.strip()
            if header:
                if line.startswith("$timescale"):
                    timescale = line
                    while "$end" not in timescale:
                        timescale += next(stream)
                    assert re.sub(r"\s+", "", timescale) == "$timescale1ps$end"
                elif line.startswith("$scope "):
                    scope.append(line.split()[2])
                elif line.startswith("$upscope"):
                    scope.pop()
                elif line.startswith("$var "):
                    columns = line.split()
                    full = "/" + "/".join(scope + [columns[4].split("[")[0]])
                    key = signal_key(full)
                    if key is not None:
                        assert key not in ids, (key, full, names.get(key))
                        ids[key], names[key] = columns[3], full
                elif line.startswith("$enddefinitions"):
                    required = TRACKED | {
                        (worker, phase, role) for worker in stages for phase in ("pv", "qk")
                        for role in (("start", "done", "pe_start", "pe_ready", "acc_start", "output_update")
                                     if phase == "pv" else ("start", "done"))
                    }
                    assert timescale and required <= ids.keys(), required - ids.keys()
                    for w in stages:
                        extras[w]=[(k[2],v) for k,v in ids.items() if isinstance(k,tuple) and k[:2]==(w,"pv")]
                        assert (w,"qk","pe_start_reg") in ids and (w,"qk","pe_ready") in ids
                    ids_to_read = set(ids.values())
                    header = False
                continue
            if line.startswith("#"):
                if stamp is not None:
                    sample(stamp)
                stamp = int(line[1:])
            elif line and line[0] in "01xXzZ":
                code = line[1:]
                if code in ids_to_read:
                    values[code] = line[0].lower()
            elif line and line[0] in "bB":
                bits, code = line.split()
                if code in ids_to_read:
                    values[code] = bits[1:].lower()
        if stamp is not None:
            sample(stamp)
    return transaction, stages, names


def check_axi(events, length):
    assert len(events["start"]) == len(events["done"]) == 1, events
    start, done = events["start"][0], events["done"][0]
    aw, w, b = events["aw"], events["w"], events["b"]
    count = length * 64
    assert len(w) == count
    assert len(aw) == len(b) == sum(last for _, _, _, last in w)
    assert all(resp == 0 and start <= when <= done for when, resp in b)
    assert start <= w[0][0] <= w[-1][0] <= b[-1][0] <= done
    addresses = []
    offsets = []
    for when, address, awlen, size, burst in aw:
        assert start <= when <= done
        assert size == 3 and burst == 1
        offsets.append([address, awlen + 1])
        for index in range(awlen + 1):
            _, _, strobe, last = w[len(addresses)]
            assert strobe == 255 and last == (index == awlen)
            addresses.append(address + 8 * index)
    assert addresses == list(range(0, count * 8, 8)), addresses
    words = [data for _, data, _, _ in w]
    data = b"".join(word.to_bytes(8, "little") for word in words)
    fnv = 14695981039346656037
    for byte in data:
        fnv = ((fnv ^ byte) * 1099511628211) & ((1 << 64) - 1)
    return {
        "ap_done": done - start, "first_w": w[0][0] - start, "last_w": w[-1][0] - start,
        "last_b": b[-1][0] - start, "beats": len(w), "bursts": len(aw),
        "bursts_address_words": offsets, "output_fnv": hex(fnv),
        "output_sha256": hashlib.sha256(data).hexdigest(),
    }, words


def check_log(path, length, causal, row):
    log = path.read_text(encoding="utf-8", errors="replace")
    pre, post = log.split("Starting C post checking", 1)
    pattern = r"\[rtl-timeline-input\] L=(\d+) causal=(\d) seed=20261129 hash=(0x[0-9a-f]+)"
    inputs = set(re.findall(pattern, log))
    (case_length, case_mode, row["input_fnv"]), = inputs
    assert (int(case_length), int(case_mode)) == (length, causal)
    assert re.search(pattern, pre) and re.search(pattern, post)
    output = re.findall(r"\[rtl-timeline-output\] words=(\d+) hash=(0x[0-9a-f]+)", post)
    assert output == [(str(length * 64), row["output_fnv"])], output
    assert "[rtl-timeline-result] PASS" in post
    assert "RTL replay with C pre/post checks finished: PASS" in post
    reference = re.findall(r"^\[h3-reference\] query=(\d+) (.+)$", post, re.M)
    if reference:
        assert [int(query) for query, _ in reference] == list(range(length))
        for _, values in reference:
            assert len([float.fromhex(value) for value in values.split()]) == 128
        data = "".join(values + "\n" for _, values in reference).encode("ascii")
        (path.parent / "software_reference.hex").write_bytes(data)
        row["reference_sha256"] = hashlib.sha256(data).hexdigest()
    gap = re.search(r"\[rescale-probe\] omitted-alpha gap=(\S+)", post)
    if gap is not None:
        assert gap and float(gap[1]) > 0
        row["omitted_alpha_gap"] = float(gap[1])
    row["status_reference_and_16_guard_words_pass"] = True


def histogram(values):
    return dict(sorted(Counter(b - a for a, b in zip(values, values[1:])).items()))


