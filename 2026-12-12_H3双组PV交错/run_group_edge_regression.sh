#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
version=$1
pe=$2
head=$3
name="${version}_pe${pe}_head${head}_regression"
out="$root/evidence/$name"
trial="$root/regressions/$name"
mkdir -p "$root/regressions" "$out"
mkdir "$trial"
exec > "$out/run.log" 2>&1
record_exit() { printf '%s\n' "$?" > "$out/exit.txt"; }
trap record_exit EXIT
(cd "$root/$version" && tar --exclude=build --exclude=build_regression --exclude=.git -cf - .) |
    tar -xf - -C "$trial"
cd "$trial"
sha256sum -c "$root/${version}_design.sha256" > "$out/source_check.txt"
export FSA_SPLIT_D_PE_DIM="$pe" FSA_SPLIT_D_HEAD_DIM="$head" FSA_MAX_SEQUENCE_LENGTH=4096
export RUN_CSIM=1 RUN_COSIM=0 EXPORT_IP=0 FSA_SPLIT_D_LONG_CSIM_TEST=0
vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_regression.tcl
