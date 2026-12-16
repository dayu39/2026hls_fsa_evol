#!/usr/bin/env bash
set -eo pipefail
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
name=$1
root=${HOME}/H2_tail_20261201
sim_dir="$root/${name}_two/hls/fsa_stream_split_d/build/solution1/sim/verilog"
if [[ ! -d "$sim_dir" ]]; then
  sim_dir="$root/${name}_two/hls/fsa_stream_split_d/fsa_stream_split_d_build/solution1/sim/verilog"
fi
cd "$sim_dir"
timeout 30m /opt/Xilinx_2024.2/Vivado/2024.2/bin/xsim fsa_stream_split_d \
  -tclbatch "$root/capture_queue_diag.tcl" \
  > "$root/${name}_two_replay.log" 2>&1
python3 "$root/analyze_axi_vcd.py" queue_diag.vcd \
  "$root/${name}_two_axi_events.json" > "$root/${name}_two_axi_summary.txt"
