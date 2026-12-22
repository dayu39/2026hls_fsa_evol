#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
tag=$1
attempt=${2:-attempt1}
[[ "$tag" =~ ^i([125])_k([234])_w(8|16|32|64)$ ]]
i=${BASH_REMATCH[1]} k=${BASH_REMATCH[2]} w=${BASH_REMATCH[3]}
out="$root/evidence/$tag/$attempt"
work="$root/work/$tag/$attempt"
mkdir -p "$(dirname "$out")" "$(dirname "$work")"
mkdir "$out" "$work"
trap 'echo $? > "$out/outer.exit"; date -Is > "$out/end.txt"' EXIT
date -Is > "$out/start.txt"
cp -a "$root/src/$tag/." "$work/"
cd "$work"
sha256sum -c "$root/predictions/${tag}_design.sha256" > "$out/source_check.txt"
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
export FSA_SPLIT_D_PE_DIM=16 FSA_SPLIT_D_HEAD_DIM=128 FSA_MAX_SEQUENCE_LENGTH=4096
export FSA_SPLIT_D_PE_ARRAY_II=$i FSA_PV_K=$k FSA_PV_W=$w
export FSA_SPLIT_D_LONG_CSIM_TEST=0 FSA_RTL_TIMELINE_LENGTH=16 FSA_RTL_TIMELINE_PATTERN=0 FSA_RTL_TIMELINE_CAUSAL=0
export RUN_CSIM=1 RUN_COSIM=0 EXPORT_IP=0
env | grep -E '^(FSA_|RUN_CSIM=|RUN_COSIM=|EXPORT_IP=)' | sort > "$out/config.txt"
run_phase(){
  local phase=$1 entry=$2 build=$3 rc=0
  test ! -e "hls/fsa_stream_split_d/$build"
  printf '%s\n' "vitis-run --mode hls --tcl hls/fsa_stream_split_d/$entry.tcl" >> "$out/commands.txt"
  vitis-run --mode hls --tcl "hls/fsa_stream_split_d/$entry.tcl" > "$out/$phase.log" 2>&1 || rc=$?
  echo "$rc" > "$out/$phase.exit"
  test "$rc" = 0
  grep -Fq 'CSim done with 0 errors' "$out/$phase.log"
  grep -Fq -- "-DFSA_SPLIT_D_PE_ARRAY_II=$i -DFSA_PV_K=$k -DFSA_PV_W=$w" "$out/$phase.log"
}
run_phase regression run_regression build_regression
grep -Fq '[math-summary] 22/22' "$out/regression.log"
run_phase multi run_multi build_multi
grep -Fq '[matrix-result] PASS' "$out/multi.log"
run_phase synth run_hls build
grep -Fq '[rtl-timeline-result] PASS' "$out/synth.log"
s=hls/fsa_stream_split_d/build/solution1
test -s "$s/syn/report/fsa_stream_split_d_csynth.rpt"
mkdir -p "$out/syn/verilog" "$out/schedule"
cp -a "$s/syn/report" "$out/syn/"
find "$s/syn/verilog" -maxdepth 1 -type f \( -name '*runQueryBlock*.v' -o -name '*runPeArray*.v' -o -name '*runQueryTile*.v' -o -name '*runAccumulatorColumns*.v' -o -name '*mux*.v' -o -name 'fsa_stream_split_d.v' -o -name '*_ip.tcl' \) -exec cp -t "$out/syn/verilog" {} +
find "$s/.autopilot/db" -maxdepth 1 -type f \( -iname '*h3_pv_steps*.sched.adb.xml' -o -iname '*109_1_VITIS_LOOP_110_2*.sched.adb.xml' -o -iname '*runQueryBlock*Pipeline*.sched.adb.xml' -o -iname '*runPeArray*.sched.adb.xml' \) -exec cp -t "$out/schedule" {} +
sha256sum -c "$root/predictions/${tag}_design.sha256" > "$out/source_check_after.txt"
