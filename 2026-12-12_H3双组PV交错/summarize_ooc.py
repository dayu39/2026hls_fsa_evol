"""Extract routed timing and utilization without conflating HLS estimates."""
import argparse
import json
from pathlib import Path
import re


def summarize(folder):
    exit_code = int((folder / "vivado_exit.txt").read_text())
    if exit_code:
        return {"status": f"Vivado exit {exit_code}"}
    timing = (folder / "post_route_timing.rpt").read_text(encoding="utf-8", errors="replace")
    util = (folder / "post_route_utilization.rpt").read_text(encoding="utf-8", errors="replace")
    timing = timing.split("Design Timing Summary", 1)[1]
    match = re.search(r"^\s+(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(\d+)\s+\d+\s+"
                      r"(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(\d+)\s+\d+", timing, re.M)
    assert match
    wns, tns, setup, whs, ths, hold = match.groups()
    passed = min(float(wns), float(whs)) >= 0 and int(setup) == int(hold) == 0
    assert passed == ("All user specified timing constraints are met." in timing)
    row = dict(status="100 MHz PASS" if passed else "100 MHz timing failure",
               WNS_ns=float(wns), TNS_ns=float(tns), setup_failures=int(setup),
               WHS_ns=float(whs), THS_ns=float(ths), hold_failures=int(hold))
    for label, field in (("CLB LUTs", "LUT"), ("CLB Registers", "FF"),
                         ("DSPs", "DSP"), ("Block RAM Tile", "BRAM_tiles")):
        hit = re.search(rf"^\|\s*{label}\s*\|\s*([0-9,]+)\s*\|", util, re.M)
        assert hit, label
        row[field] = int(hit[1].replace(",", ""))
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("version")
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    row = summarize(args.folder)
    result = Path(__file__).resolve().parent / "evidence" / f"ooc_{args.version}_summary.json"
    result.write_text(json.dumps(row, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(row))
