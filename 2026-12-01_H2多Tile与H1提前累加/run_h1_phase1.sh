#!/usr/bin/env bash
set -eo pipefail
root=${HOME}/H1_H2_20261201
cd "$root/H1"
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
export RUN_CSIM=1 RUN_COSIM=0 EXPORT_IP=0
export FSA_SPLIT_D_PE_DIM=16 FSA_SPLIT_D_HEAD_DIM=128
export FSA_RTL_TIMELINE_LENGTH=16
vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_hls.tcl
