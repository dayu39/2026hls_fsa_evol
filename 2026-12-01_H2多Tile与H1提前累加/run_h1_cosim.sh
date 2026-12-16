#!/usr/bin/env bash
set -eo pipefail
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
cd ${HOME}/H1_H2_20261201/H1
vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_cosim_only.tcl
