#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
set -u
export FSA_SPLIT_D_PE_DIM=16 FSA_SPLIT_D_HEAD_DIM=128 FSA_MAX_SEQUENCE_LENGTH=4096
export RUN_CSIM=1 RUN_COSIM=1 EXPORT_IP=0
export FSA_RTL_TIMELINE_PATTERN=0
unset FSA_SPLIT_D_LONG_CSIM_TEST
name=$1
exec 9>"$root/evidence/${name}_rtl.lock"
flock 9
if [[ -f "$root/evidence/${name}_rtl.done" ]]; then
    exit 0
fi
date -Is >> "$root/evidence/${name}_rtl_attempts.txt"
cd "$root/$name"
sha256sum -c "$root/${name%%_*}_design.sha256" > "$root/evidence/${name}_source_check.txt"
vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_hls.tcl > "$root/evidence/${name}_hls.log" 2>&1
solution=$PWD/hls/fsa_stream_split_d/build/solution1
cp "$solution"/sim/report/*cosim.rpt "$root/evidence/${name}_cosim.rpt"
cp "$solution"/syn/report/fsa_stream_split_d_csynth.rpt "$root/evidence/${name}_csynth.rpt"
cd "$solution/sim/verilog"
/opt/Xilinx_2024.2/Vivado/2024.2/bin/xsim fsa_stream_split_d -tclbatch "$root/capture_l33.tcl" > "$root/evidence/${name}_replay.log" 2>&1
cp l33.vcd "$root/evidence/${name}.vcd"
date -Is > "$root/evidence/${name}_rtl.done"
