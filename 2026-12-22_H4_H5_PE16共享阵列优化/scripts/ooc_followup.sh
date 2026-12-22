#!/usr/bin/env bash
# Phase 9B only. Use the complete generated full top from the original work tree.
set -eo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
tag=$1
attempt=${2:-attempt1}
work="$root/work/$tag/$attempt"
solution="$work/hls/fsa_stream_split_d/build/solution1"
rtl="$solution/syn/verilog"
if [ -s "$solution/impl/verilog/fsa_stream_split_d.v" ]; then rtl="$solution/impl/verilog"; fi
test -s "$rtl/fsa_stream_split_d.v"
out="$root/phase9/ooc_$tag"
mkdir -p "$root/phase9"
mkdir "$out"
trap 'echo $? > "$out/outer.exit"; date -Is > "$out/end.txt"' EXIT
date -Is > "$out/start.txt"
(cd "$work" && sha256sum -c "$root/predictions/${tag}_design.sha256") > "$out/source_check.txt"
(cd "$rtl" && sha256sum ./*.v ./*_ip.tcl) > "$out/input_rtl.sha256"
cp "$solution/syn/report/fsa_stream_split_d_csynth.rpt" "$out/input_csynth.rpt"
cd "$out"
/opt/Xilinx_2024.2/Vivado/2024.2/bin/vivado -mode batch -source "$root/scripts/implement_ooc.tcl" -tclargs "$rtl" > vivado_stdout.log 2>&1
