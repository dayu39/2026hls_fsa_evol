#!/usr/bin/env bash
set -eo pipefail
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
set -u
name=$1
root=/home/xiexinyu/FSA_four_20261208
cd "$root/$name/hls/fsa_stream_split_d/build/solution1/sim/verilog"
timeout 45m /opt/Xilinx_2024.2/Vivado/2024.2/bin/xsim fsa_stream_split_d \
  -tclbatch "$root/capture_queue_diag.tcl" > "$root/${name}_replay.log" 2>&1
python3 "$root/analyze_axi_vcd.py" queue_diag.vcd "$root/${name}_axi.json" \
  > "$root/${name}_axi_summary.txt"
