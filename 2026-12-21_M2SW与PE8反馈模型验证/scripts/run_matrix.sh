#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
v=$1
out="$root/evidence/$v"
mkdir "$out"
trap 'echo $? > "$out/outer.exit"; date -Is > "$out/end.txt"' EXIT
date -Is > "$out/start.txt"
cd "$root/src/$v"
sha256sum -c "$root/$v"_design.sha256 > "$out/source_check.txt"
r=16; [[ $v != *_PE8 ]] || r=8
export FSA_SPLIT_D_PE_DIM=$r FSA_SPLIT_D_HEAD_DIM=128 FSA_MAX_SEQUENCE_LENGTH=4096
export FSA_SPLIT_D_LONG_CSIM_TEST=0 FSA_RTL_TIMELINE_LENGTH=$r FSA_RTL_TIMELINE_PATTERN=0
export RUN_CSIM=1 RUN_COSIM=0 EXPORT_IP=0
unset FSA_SPLIT_D_PE_ARRAY_II
env | grep -E '^(FSA_|RUN_CSIM=|RUN_COSIM=|EXPORT_IP=)' | sort > "$out/config.txt"
run_phase(){
  local phase=$1 entry=$2 build=$3 rc=0
  test ! -e "hls/fsa_stream_split_d/$build"
  vitis-run --mode hls --tcl "hls/fsa_stream_split_d/$entry.tcl" > "$out/$phase.log" 2>&1 || rc=$?
  echo "$rc" > "$out/$phase.exit"
  test "$rc" = 0
  grep -F 'CSim done with 0 errors' "$out/$phase.log"
}
run_phase regression run_regression build_regression
grep -F '[math-summary] 22/22' "$out/regression.log"
grep -F '[PASS] fsa_stream_split_d' "$out/regression.log"
run_phase synth run_hls build
grep -F '[rtl-timeline-result] PASS' "$out/synth.log"
test -s hls/fsa_stream_split_d/build/solution1/syn/report/fsa_stream_split_d_csynth.rpt
sha256sum -c "$root/$v"_design.sha256 > "$out/source_check_after.txt"
export FSA_RTL_TIMELINE_LENGTH=$((r+1)) FSA_RTL_TIMELINE_PATTERN=1
run_phase directed run_directed build_directed
grep -F '[rtl-timeline-result] PASS' "$out/directed.log"
grep -F '[rescale-probe]' "$out/directed.log"
