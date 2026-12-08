#!/usr/bin/env bash
set -eo pipefail
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
cd /home/xiexinyu/FSA_four_20261208/H1H2
vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_regression.tcl > evidence/regression.log 2>&1
