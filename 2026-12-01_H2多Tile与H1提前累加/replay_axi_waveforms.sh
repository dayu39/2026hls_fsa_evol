#!/usr/bin/env bash
set -eo pipefail
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
root=${HOME}/H1_H2_20261201
for name in B H2 H1; do
  cd "$root/$name/hls/fsa_stream_split_d/build/solution1/sim/verilog"
  if [[ "$name" == H1 ]]; then
    script="$root/capture_h1_overlap.tcl"
  else
    script="$root/capture_axi_top.tcl"
  fi
  /opt/Xilinx_2024.2/Vivado/2024.2/bin/xsim fsa_stream_split_d \
    -tclbatch "$script" > "$root/${name}_xsim_replay.log" 2>&1
  python3 "$root/analyze_axi_vcd.py" axi_top.vcd \
    "$root/${name}_axi_events.json" > "$root/${name}_axi_summary.txt"
done
