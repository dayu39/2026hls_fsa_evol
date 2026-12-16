#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
version=$1
case "$version" in direct|fixed) ;; *) exit 2 ;; esac
python3 - "$root" "$version" <<'PY'
import json
from pathlib import Path
import sys

root, version = Path(sys.argv[1]), sys.argv[2]
for length, causal in ((16, 0), (17, 0), (33, 0), (33, 1)):
    rows = json.loads((root / "evidence" / f"PE16_L{length}_c{causal}_comparison.json").read_text())
    row = rows[version]
    assert row["bitwise_equal_to_H1"] and row["top_cycles_saved_vs_H1"] > 0
PY
out="$root/ooc_$version"
solution="$root/$version/hls/fsa_stream_split_d/build/solution1"
rtl="$solution/impl/verilog"
test -s "$rtl/fsa_stream_split_d.v"
mkdir "$out"
exec > "$out/vivado_stdout.log" 2>&1
record_exit() {
    printf '%s\n' "$?" > "$out/vivado_exit.txt"
    date -Is > "$out/end.txt"
}
trap record_exit EXIT
date -Is > "$out/start.txt"
(cd "$root/$version" && sha256sum -c "$root/${version}_design.sha256") > "$out/source_check.txt"
(cd "$rtl" && sha256sum ./*.v ./*_ip.tcl) > "$out/input_rtl.sha256"
cp "$solution/syn/report/fsa_stream_split_d_csynth.rpt" "$out/input_csynth.rpt"
cd "$out"
/opt/Xilinx_2024.2/Vivado/2024.2/bin/vivado -mode batch \
    -source "$root/implement_ooc.tcl" -tclargs "$rtl"
