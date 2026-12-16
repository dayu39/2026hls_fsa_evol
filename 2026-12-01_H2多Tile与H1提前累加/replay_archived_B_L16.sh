#!/usr/bin/env bash
set -eo pipefail
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
root=${HOME}/H1_H2_20261201
cd ${HOME}/H2_output_overlap_20261130/baseline/hls/fsa_stream_split_d/build/solution1/sim/verilog
/opt/Xilinx_2024.2/Vivado/2024.2/bin/xsim fsa_stream_split_d \
  -tclbatch "$root/capture_axi_top.tcl" > "$root/B_L16_xsim_replay.log" 2>&1
python3 "$root/analyze_axi_vcd.py" axi_top.vcd \
  "$root/B_L16_axi_events.json" > "$root/B_L16_axi_summary.txt"
