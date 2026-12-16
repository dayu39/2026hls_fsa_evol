#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
name=$1
case "$name" in B|H1) ;; *) exit 2 ;; esac
archived="${HOME}/FSA_four_20261208/${name}_L17_RTL"
out="$root/ooc_$name"
mkdir -p "$out"
exec 9>"$out/.run.lock"
flock 9
if [[ -f "$out/vivado_exit.txt" ]]; then
    exit "$(cat "$out/vivado_exit.txt")"
fi
(cd "$archived" && sha256sum -c "$root/${name}_design.sha256") > "$out/source_check.txt"
rtl="$archived/hls/fsa_stream_split_d/build/solution1/impl/verilog"
report="$archived/hls/fsa_stream_split_d/build/solution1/syn/report/fsa_stream_split_d_csynth.rpt"
cp "$report" "$out/input_csynth.rpt"
(cd "$rtl" && sha256sum *.v *_ip.tcl) > "$out/input_rtl.sha256"
cp "$rtl/fsa_stream_split_d.v" "$out/input_top.v"
cd "$out"
status=0
/opt/Xilinx_2024.2/Vivado/2024.2/bin/vivado -mode batch -source "$root/implement_ooc.tcl" -tclargs "$rtl" > vivado_stdout.log 2>&1 || status=$?
printf '%s\n' "$status" > vivado_exit.txt
exit "$status"
