#!/usr/bin/env bash
set -eo pipefail
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
name=${1:-H2}
cd "${HOME}/H1_H2_20261201/$name/hls/fsa_stream_split_d/build/solution1/sim/verilog"
/opt/Xilinx_2024.2/Vivado/2024.2/bin/xsim fsa_stream_split_d \
  -tclbatch ${HOME}/H2_tail_20261201/capture_queue_diag.tcl \
  > "${HOME}/H2_tail_20261201/${name}_queue_diag_replay.log" 2>&1
