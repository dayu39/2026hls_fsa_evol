#!/usr/bin/env bash
# Deploy updates by renaming a separate file so active Bash readers retain their script.
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
name=$1
phase=$2
cd "$root/$name"
export FSA_SPLIT_D_PE_DIM=16 FSA_SPLIT_D_HEAD_DIM=128 FSA_MAX_SEQUENCE_LENGTH=4096
export FSA_SPLIT_D_LONG_CSIM_TEST=0 FSA_RTL_TIMELINE_LENGTH=16 FSA_RTL_TIMELINE_PATTERN=0
export RUN_CSIM=1 EXPORT_IP=0
if [[ $name == *_pe8 ]]; then
    export FSA_SPLIT_D_PE_DIM=8 FSA_RTL_TIMELINE_LENGTH=8
fi
case "$phase" in
    regression) export RUN_COSIM=0; entry=run_regression.tcl ;;
    l8|l16) export RUN_COSIM=1; entry=run_hls.tcl ;;
    *) exit 2 ;;
esac
out="$root/evidence/${name}_$phase"
mkdir -p "$out"
exec > "$out/run.log" 2>&1
record_exit() { printf '%s\n' "$?" > "$out/exit.txt"; date -Is > "$out/end.txt"; }
trap record_exit EXIT
date -Is > "$out/start.txt"
sha256sum -c "$root/${name%_pe8}_design.sha256" > "$out/source_check.txt"
vitis-run --mode hls --tcl "hls/fsa_stream_split_d/$entry"
