#!/usr/bin/env bash
# Phase 9A only. Invoke explicitly after the first-round report.
set -eo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
tag=$1
length=$2
causal=$3
attempt=${4:-attempt1}
test "$length" = 16 -o "$length" = 17 -o "$length" = 33 -o "$length" = 128
test "$causal" = 0 -o "$causal" = 1
[[ "$tag" =~ ^i([125])_k([234])_w(8|16|32|64)$ ]]
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
work="$root/work/$tag/$attempt"
solution="$work/hls/fsa_stream_split_d/build/solution1"
test -s "$solution/syn/report/fsa_stream_split_d_csynth.rpt"
out="$root/phase9/rtl_${tag}_L${length}_c${causal}"
mkdir -p "$root/phase9"
mkdir "$out"
trap 'echo $? > "$out/outer.exit"; date -Is > "$out/end.txt"' EXIT
date -Is > "$out/start.txt"
exec > "$out/run.log" 2>&1
(cd "$work" && sha256sum -c "$root/predictions/${tag}_design.sha256")
# Build native fixed L16 CoSim once using the already synthesized solution.
if [ ! -s "$solution/sim/report/fsa_stream_split_d_cosim.rpt" ]; then
    (cd "$work" && vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_cosim_only.tcl)
fi
grep -Eq '\|[[:space:]]*Verilog\|[[:space:]]*Pass\|' "$solution/sim/report/fsa_stream_split_d_cosim.rpt"
cp "$solution/sim/report/fsa_stream_split_d_cosim.rpt" "$out/native_fixed_cosim.rpt"
cp -a --reflink=auto "$solution/sim" "$out/sim"
sim="$out/sim"
snapshot=verilog/xsim.dir/fsa_stream_split_d
(cd "$solution/sim" && sha256sum "$snapshot/xsimk" "$snapshot/xsim.mem") > "$out/snapshot.sha256"
(cd "$sim" && sha256sum -c "$out/snapshot.sha256")
mv "$sim/tv" "$out/prior_tv"
mkdir -p "$sim/tv/cdatafile" "$sim/tv/rtldatafile"
if [ "$length" != 16 ] || [ "$causal" != 0 ]; then
    python3 "$root/scripts/rtl_prepare_case.py" "$sim" "$length" "$causal"
fi
(cd "$sim/wrapc" && make -f cosim.tv.mk all && ./cosim.tv.exe) > "$out/pre.log" 2>&1
(cd "$sim/verilog" && /opt/Xilinx_2024.2/Vivado/2024.2/bin/xsim fsa_stream_split_d -tclbatch "$root/scripts/capture_phase9.tcl")
cp "$sim/verilog/phase9.vcd" "$out/trace.vcd"
(cd "$sim/wrapc_pc" && make -f cosim.pc.mk all && ./cosim.pc.exe) > "$out/post.log" 2>&1
grep -F '[rtl-timeline-result] PASS' "$out/post.log"
python3 "$root/scripts/rtl_events.py" "$out" "$tag" "$length" "$causal"
