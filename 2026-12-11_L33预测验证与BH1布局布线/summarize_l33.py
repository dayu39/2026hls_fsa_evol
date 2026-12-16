"""Validate single-request L=33 RTL traces, then compare the frozen predictions."""
import hashlib
import json
from pathlib import Path
import re
import sys


TOP = "/apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d/"
CONTROL = {"ap_clk", "ap_start", "ap_done"}
AXI = {"AWVALID", "AWREADY", "AWADDR", "AWLEN", "AWSIZE", "AWBURST",
       "WVALID", "WREADY", "WDATA", "WSTRB", "WLAST", "BVALID", "BREADY", "BRESP"}
PORTS = CONTROL | {"m_axi_o_gmem_" + name for name in AXI}
OUTPUT_WORDS = 33 * 128 // 2
ROOT = Path(__file__).resolve().parent / "evidence"


def analyze(path):
    ids, values, scope = {}, {}, []
    events = {name: [] for name in ("start", "done", "aw", "w", "b")}
    pv_intervals = {}
    prev_clk, prev_start = "x", "x"
    previous_edge = None
    cycle = -1
    stamp = None

    def value(name):
        return values.get(ids[name], "x")

    def integer(name):
        return int(value(name), 2)

    def sample(time):
        nonlocal prev_clk, prev_start, previous_edge, cycle
        clk = value("ap_clk")
        if clk == "1" and prev_clk == "0":
            if previous_edge is not None:
                assert time - previous_edge == 10000, "unexpected clock interval"
            previous_edge = time
            cycle += 1
            start = value("ap_start")
            if start == "1" and prev_start != "1":
                events["start"].append(cycle)
            prev_start = start
            if value("ap_done") == "1":
                events["done"].append(cycle)
            for channel, fields in (
                ("AW", ("AWADDR", "AWLEN", "AWSIZE", "AWBURST")),
                ("W", ("WDATA", "WSTRB", "WLAST")),
                ("B", ("BRESP",)),
            ):
                prefix = "m_axi_o_gmem_"
                if value(prefix + channel + "VALID") == value(prefix + channel + "READY") == "1":
                    events[channel.lower()].append((cycle, *(integer(prefix + field) for field in fields)))
            for path, pair in pv_intervals.items():
                if value(path + "/ap_start") == "1" and pair["previous_start"] != "1":
                    pair["start"].append(cycle)
                pair["previous_start"] = value(path + "/ap_start")
                if value(path + "/ap_done") == "1" and pair["previous_done"] != "1":
                    pair["done"].append(cycle)
                pair["previous_done"] = value(path + "/ap_done")
        prev_clk = clk

    with path.open(encoding="ascii") as stream:
        header = True
        timescale = []
        for raw in stream:
            line = raw.strip()
            if header:
                if line.startswith("$timescale"):
                    timescale.append(line)
                    while "$end" not in timescale[-1]:
                        timescale.append(next(stream).strip())
                    assert re.sub(r"\s+", "", "".join(timescale)) == "$timescale1ps$end"
                elif line.startswith("$scope "):
                    scope.append(line.split()[2])
                elif line.startswith("$upscope"):
                    scope.pop()
                elif line.startswith("$var "):
                    fields = line.split()
                    full = "/" + "/".join(scope + [fields[4].split("[")[0]])
                    short = full.removeprefix(TOP)
                    if short in PORTS:
                        ids[short] = fields[3]
                    if ("/runQueryBlock_0_U0/" in full and "VITIS_LOOP_373_33" in full
                            and full.endswith(("/ap_start", "/ap_done"))):
                        ids[full] = fields[3]
                elif line.startswith("$enddefinitions"):
                    assert timescale and PORTS <= ids.keys(), PORTS - ids.keys()
                    for name in tuple(ids):
                        if name.startswith("/") and name.endswith("/ap_start"):
                            group = name.rsplit("/", 1)[0]
                            assert group + "/ap_done" in ids
                            pv_intervals[group] = dict(start=[], done=[], previous_start="x", previous_done="x")
                    header = False
                continue
            if line.startswith("#"):
                if stamp is not None:
                    sample(stamp)
                stamp = int(line[1:])
            elif line and line[0] in "01xXzZ":
                values[line[1:]] = line[0].lower()
            elif line and line[0] in "bB":
                bits, code = line.split()
                values[code] = bits[1:].lower()
        if stamp is not None:
            sample(stamp)

    assert len(events["start"]) == len(events["done"]) == 1, events["start"] + events["done"]
    start, done = events["start"][0], events["done"][0]
    assert start < done
    aw, w, b = events["aw"], events["w"], events["b"]
    assert len(w) == OUTPUT_WORDS
    assert len(aw) == len(b) == sum(last for _, _, _, last in w)
    assert all(resp == 0 and start <= when <= done for when, resp in b)
    assert start <= w[0][0] <= w[-1][0] <= b[-1][0] <= done
    assert all(start <= when <= done for when, _, _, _, _ in aw)
    addresses = []
    for when, address, awlen, size, burst in aw:
        assert size == 3 and burst == 1
        for index in range(awlen + 1):
            _, _, strobe, last = w[len(addresses)]
            assert strobe == 255 and last == (index == awlen)
            addresses.append(address + 8 * index)
    base = addresses[0]
    assert base == 0, "unexpected simulation output buffer address"
    assert addresses == list(range(base, base + OUTPUT_WORDS * 8, 8))
    words = [data for _, data, _, _ in w]
    word_bytes = b"".join(word.to_bytes(8, "little") for word in words)
    fnv = 14695981039346656037
    for byte in word_bytes:
        fnv = ((fnv ^ byte) * 1099511628211) & ((1 << 64) - 1)
    return {
        "cycles": done - start, "first_w": w[0][0] - start, "last_w": w[-1][0] - start,
        "last_b": b[-1][0] - start, "beats": len(w), "bursts": len(aw), "base_address": base,
        "output_sha256": hashlib.sha256(word_bytes).hexdigest(), "words": words,
        "axi_output_fnv": hex(fnv),
        "burst_layout": [(address - base, awlen + 1) for _, address, awlen, _, _ in aw],
        "pv_worker0": [
            {"path": name, "starts": [n - start for n in item["start"]],
             "dones": [n - start for n in item["done"]]}
            for name, item in pv_intervals.items()],
    }


def check_log(name, causal, archived):
    suffix = "_archive_replay.log" if archived else "_hls.log"
    log = (ROOT / f"{name}{suffix}").read_text(encoding="utf-8", errors="replace")
    inputs = re.findall(r"\[rtl-timeline-input\] L=33 causal=(\d) seed=20261129 hash=(0x[0-9a-f]+)", log)
    outputs = re.findall(r"\[rtl-timeline-output\] words=(\d+) hash=(0x[0-9a-f]+)", log)
    assert inputs and {mode for mode, _ in inputs} == {str(causal)}
    assert len({value for _, value in inputs}) == 1
    assert outputs and {int(words) for words, _ in outputs} == {OUTPUT_WORDS}
    assert len({value for _, value in outputs}) == 1
    assert re.search(r"Starting C post checking", log)
    marker = ("Archived RTL replay with C pre/post checks finished: PASS" if archived
              else "C/RTL co-simulation finished: PASS")
    assert marker in log
    assert log.rindex("[rtl-timeline-result] PASS") > log.rindex("Starting C post checking")
    return inputs[-1][1], outputs[-1][1]


def main():
    archived = "--archived" in sys.argv[1:]
    results = {}
    for causal, tile_pairs, prediction in ((0, 9, 10080), (1, 6, 6720)):
        traces = {}
        for version in ("B", "H1"):
            name = f"{version}_c{causal}"
            suffix = "_archive.vcd" if archived else ".vcd"
            trace = analyze(ROOT / f"{name}{suffix}")
            trace["input_fnv"], trace["output_fnv"] = check_log(name, causal, archived)
            assert trace["axi_output_fnv"] == trace["output_fnv"]
            pv, = trace["pv_worker0"]
            assert len(pv["starts"]) == len(pv["dones"]) == tile_pairs
            assert all(start < done for start, done in zip(pv["starts"], pv["dones"]))
            pv["durations"] = [done - start for start, done in zip(pv["starts"], pv["dones"])]
            traces[version] = trace
        baseline, h1 = traces["B"], traces["H1"]
        assert baseline["input_fnv"] == h1["input_fnv"]
        assert baseline["output_fnv"] == h1["output_fnv"]
        assert baseline.pop("words") == h1.pop("words"), "output bit mismatch"
        assert baseline["burst_layout"] == h1["burst_layout"], "AXI burst layout mismatch"
        saved = baseline["cycles"] - h1["cycles"]
        results[str(causal)] = dict(tile_pairs=tile_pairs, prediction=prediction, measured=saved,
                                    error=saved - prediction, **traces)
    assert results["0"]["B"]["input_fnv"] == results["1"]["B"]["input_fnv"]
    output = json.dumps(results, indent=2)
    (ROOT / "l33_comparison.json").write_text(output + "\n", encoding="utf-8")
    for mode, row in results.items():
        print(f"causal={mode}: B={row['B']['cycles']} H1={row['H1']['cycles']} "
              f"saved={row['measured']} predicted={row['prediction']} error={row['error']}")


if __name__ == "__main__":
    main()
