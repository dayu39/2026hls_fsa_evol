#!/bin/bash
set -eo pipefail
root=$PWD
i=$1
k=$2
tag=i$1k$2
r=8
d=128
if [ $# -gt 2 ]; then r=$3; d=$4; tag=$tag-r$r-d$d; fi
out=$root/evidence/$tag
mkdir "$out"
trap 'echo $? > "$out/outer.status"; date -Is > "$out/end"' EXIT
date -Is > "$out/start"
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
export FSA_SPLIT_D_PE_ARRAY_II=$i FSA_PV_K=$k FSA_SPLIT_D_PE_DIM=$r FSA_SPLIT_D_HEAD_DIM=$d FSA_MAX_SEQUENCE_LENGTH=4096
export RUN_CSIM=1 RUN_COSIM=0 EXPORT_IP=0 FSA_SPLIT_D_LONG_CSIM_TEST=0 FSA_RTL_TIMELINE_LENGTH=8 FSA_RTL_TIMELINE_PATTERN=0
mkdir "work/$tag"
cp -a src/k$k/. "work/$tag/"
cd "work/$tag"
find . -type f -print0 | sort -z | xargs -0 sha256sum > "$out/source.sha256"
run_tool(){
  local rc=0
  vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_$1.tcl > "$out/$1.log" 2>&1 || rc=$?
  echo "$rc" > "$out/$1.status"
  test $rc = 0
  grep -F 'PAPER_FLAGS' "$out/$1.log" | grep -F -- "-DFSA_SPLIT_D_PE_ARRAY_II=$i -DFSA_PV_K=$k"
}
run_tool regression
grep -F '[math-summary] 22/22' "$out/regression.log"
if [ "$d" != 128 ]; then exit 0; fi
export RUN_COSIM=1
run_tool hls
s=hls/fsa_stream_split_d/build/solution1
mkdir -p "$out/syn" "$out/sim"
cp -a "$s/syn/report" "$s/syn/verilog" "$out/syn/"
cp -a "$s/sim/report" "$out/sim/"
grep -E '200-880|II Violation|Final II|Unable to enforce|WARNING:.*timing' "$out/hls.log" > "$out/warnings.txt" || true
cd "$root"
python3 -c 'import summarize_hls as h,json,sys; print(json.dumps(h.extract(h.Path("evidence"),sys.argv[1]),indent=2))' "$tag" > "$out/hw.json"
bash replay_case.sh "$tag" 8 0
