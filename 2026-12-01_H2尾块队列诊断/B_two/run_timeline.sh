#!/usr/bin/env bash
set -eo pipefail

cd "$(dirname "$0")"
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
set -u
export RUN_CSIM=1
export RUN_COSIM=1
export EXPORT_IP=0
export FSA_SPLIT_D_PE_DIM=16
export FSA_SPLIT_D_HEAD_DIM=128
export FSA_SPLIT_D_LONG_CSIM_TEST=0

mkdir -p evidence
date -Is | tee evidence/start_time.txt
timeout 180m vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_hls.tcl \
    2>&1 | tee evidence/vitis_timeline.log
date -Is | tee evidence/end_time.txt
