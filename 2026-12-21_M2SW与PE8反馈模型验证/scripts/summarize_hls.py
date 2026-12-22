"""Extract loop, estimated utilization and actual shared-array instance counts."""
import argparse
import json
from pathlib import Path
import re

TOP = "fsa_stream_split_d"
NUM = re.compile(r"\d+")
PV_LABELS = ("VITIS_LOOP_373_33", "h3_pv_steps")
QK_LABEL = "VITIS_LOOP_109_1_VITIS_LOOP_110_2"


def table_row(report, name, count=None):
    text = report.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().split("|")[1:-1]]
        if not cells or cells[0] != name:
            continue
        if count is None or len(cells) == count:
            return cells[1:]
    raise ValueError(f"Missing row {name} in {report}")


def instance_calls(report, module):
    for line in report.read_text(encoding="utf-8", errors="replace").splitlines():
        cells = [cell.strip() for cell in line.strip().split("|")[1:-1]]
        if len(cells) == 9 and cells[1] == module and NUM.fullmatch(cells[2]):
            return {"latency": int(cells[2]), "ii": int(cells[6])}
    raise ValueError(f"Missing instance {module} in {report}")


def loop(report, label):
    lo, hi, iteration, ii, requested, steps, _ = table_row(report, "- " + label, 8)
    assert lo == hi
    return dict(steps=int(steps), latency=int(lo), iteration_latency=int(iteration),
                achieved_ii=int(ii), target_ii=int(requested))


def actual_instances(rtl, module):
    matches = {}
    expr = re.compile(rf"^\s*{TOP}_{module}\s+(\w+)\s*\(", re.M)
    for file in rtl.glob(f"{TOP}_runQueryBlock_*.v"):
        found = expr.findall(file.read_text(encoding="utf-8", errors="replace"))
        if found:
            matches[file.name] = found
    assert matches
    return matches


def extract(root, version):
    folder = root / version / "syn"
    report = folder / "report"
    top = report / f"{TOP}_csynth.rpt"
    assert "xcvu37p_CIV-fsvh2892-2-e" in top.read_text(encoding="utf-8")
    clock = table_row(top, "ap_clk", 4)
    assert clock[0] == "10.00 ns" and clock[2] == "2.70 ns", clock
    bram, dsp, ff, lut, uram = (int(s) for s in table_row(top, "Total", 6))
    row = dict(hls_clock_ns=float(clock[1].split()[0]), LUT=lut, FF=ff, DSP=dsp, BRAM_18K=bram, URAM=uram)
    row["workers"] = {}
    for worker in (0, 1):
        prefix = f"runQueryBlock_{worker}_Pipeline_"
        pv, = [p for p in report.glob(f"{prefix}*_csynth.rpt") if any(label in p.name for label in PV_LABELS)]
        pv_label, = [label for label in PV_LABELS if label in pv.name]
        qk, = report.glob(f"{prefix}*{QK_LABEL}*_csynth.rpt")
        pv_subtotal = table_row(pv, "Total", 6)
        row["workers"][str(worker)] = dict(pv=loop(pv, pv_label), qk=loop(qk, QK_LABEL),
                                          shared_pe=instance_calls(pv, "runPeArray"),
                                          accumulator=instance_calls(pv, "runAccumulatorColumns"),
                                          pv_control_FF=int(pv_subtotal[2]), pv_control_LUT=int(pv_subtotal[3]),
                                          pv_multiplexer_LUT=int(table_row(pv, "Multiplexer", 6)[3]))
    row["actual_pe_instances"] = actual_instances(folder / "verilog", "runPeArray")
    row["actual_accumulator_instances"] = actual_instances(folder / "verilog", "runAccumulatorColumns")
    for name in ("actual_pe_instances", "actual_accumulator_instances"):
        row[name + "_count"] = sum(len(places) for places in row[name].values())
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("versions", nargs="*")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent / "raw")
    args = parser.parse_args()
    results = {v: extract(args.root, v) for v in args.versions}
    output = args.root.parent / "evidence" / "hls_summary.json"
    output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
