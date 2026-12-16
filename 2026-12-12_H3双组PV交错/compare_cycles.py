"""Combine audited waveform metrics and HLS estimates in a portable CSV."""
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent / "evidence"
PRE16 = {
    "H1": {16: 0, (33, 0): 0, (33, 1): 0},
    "direct": {16: 0, (33, 0): 0, (33, 1): 0},
    "fixed": {16: 1915, (33, 0): 17235, (33, 1): 11490},
}

FIELDS = [
    "version", "pe", "head_dim", "length", "causal", "correctness", "input_fnv", "output_fnv",
    "pv_steps_w0_w1", "pv_hls_ii_w0_w1", "pv_rtl_cycles_per_pair_w0_w1",
    "qk_hls_ii_w0_w1", "qk_rtl_cycles_per_pair_w0_w1", "pe_latency_ii", "pe_instances",
    "first_w", "last_w", "last_b", "beats", "bursts", "ap_done", "predicted_saved_cycles",
    "measured_saved_cycles", "save_prediction_error", "predicted_outcome_matches",
    "LUT", "FF", "DSP", "BRAM_18K", "hls_clock_ns", "OOC_status",
]


def joined(*numbers):
    return "/".join(str(n) for n in numbers)


def direction(number):
    return (number > 0) - (number < 0)


def durations(workers, phase):
    return "/".join(",".join(str(n) for n in sorted({row["duration"] for row in data[phase]}))
                    for data in workers.values())


def main():
    hls = json.loads((ROOT / "hls_summary.json").read_text(encoding="utf-8"))
    pe8_path = ROOT / "pe8_prediction_values.json"
    pe8 = json.loads(pe8_path.read_text(encoding="utf-8")) if pe8_path.is_file() else {}
    records = []
    for file in sorted(ROOT.glob("PE*_comparison.json")):
        pe, length, causal = map(int, re.fullmatch(r"PE(\d+)_L(\d+)_c([01])_comparison\.json", file.name).groups())
        rtl = json.loads(file.read_text(encoding="utf-8"))
        for version, row in rtl.items():
            key = version if pe == 16 else f"{version}_pe8"
            hw = hls[key]
            workers = hw["workers"].values()
            pv = [data["pv"] for data in workers]
            qk = [data["qk"] for data in workers]
            shared = hw["workers"]["0"]["shared_pe"]
            predicted = (PRE16[version].get((length, causal), PRE16[version].get(length))
                         if pe == 16 else pe8.get(version))
            measured = row.get("top_cycles_saved_vs_H1")
            ooc = ROOT / f"ooc_{key}_summary.json"
            records.append(dict(
                version=version, pe=pe, head_dim=128, length=length, causal=causal,
                correctness="bitwise and software PASS" if row.get("bitwise_equal_to_H1") else "software PASS",
                input_fnv=row["input_fnv"], output_fnv=row["output_fnv"],
                pv_steps_w0_w1=joined(*(data["steps"] for data in pv)),
                pv_hls_ii_w0_w1=joined(*(data["achieved_ii"] for data in pv)),
                pv_rtl_cycles_per_pair_w0_w1=durations(row["workers"], "pv"),
                qk_hls_ii_w0_w1=joined(*(data["achieved_ii"] for data in qk)),
                qk_rtl_cycles_per_pair_w0_w1=durations(row["workers"], "qk"),
                pe_latency_ii=joined(shared["latency"], shared["ii"]),
                pe_instances=hw["actual_pe_instances_count"],
                **{field: row[field] for field in ("first_w", "last_w", "last_b", "beats", "bursts", "ap_done")},
                predicted_saved_cycles=predicted, measured_saved_cycles=measured,
                save_prediction_error=measured-predicted if measured is not None and predicted is not None else None,
                predicted_outcome_matches=direction(measured) == direction(predicted)
                if measured is not None and predicted is not None else None,
                **{field: hw[field] for field in ("LUT", "FF", "DSP", "BRAM_18K", "hls_clock_ns")},
                OOC_status=json.loads(ooc.read_text(encoding="utf-8"))["status"] if ooc.is_file() else "unmeasured"))
    with (ROOT / "cycle_comparison.csv").open("w", newline="", encoding="utf-8-sig") as out:
        writer = csv.DictWriter(out, FIELDS)
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    main()
