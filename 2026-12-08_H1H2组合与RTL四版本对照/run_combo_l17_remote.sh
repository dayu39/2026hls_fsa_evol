#!/usr/bin/env bash
set -eo pipefail
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
set -u
cd /home/xiexinyu/FSA_four_20261208/H1H2_L17_RTL
export FSA_SPLIT_D_PE_DIM=16
export FSA_SPLIT_D_HEAD_DIM=128
export FSA_SPLIT_D_LONG_CSIM_TEST=0
export RUN_CSIM=1
export RUN_COSIM=1
export EXPORT_IP=0
export FSA_RTL_TIMELINE_LENGTH=17
export FSA_RTL_TIMELINE_PATTERN=1
mkdir -p evidence
date -Is > evidence/start_time.txt
vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_hls.tcl 2>&1 | tee evidence/full_run.log
date -Is > evidence/end_time.txt
