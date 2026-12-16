#!/usr/bin/env bash
set -o pipefail
root=${HOME}/H1_H2_20261201
(
  cd "$root/B"
  FSA_RTL_TIMELINE_LENGTH=17 bash ./run_timeline.sh > "$root/B_L17_run.log" 2>&1
  echo $? > "$root/B_L17.exit"
) &
(
  cd "$root/H2"
  FSA_RTL_TIMELINE_LENGTH=17 bash ./run_timeline.sh > "$root/H2_L17_run.log" 2>&1
  echo $? > "$root/H2_L17.exit"
) &
(
  cd "$root/H1"
  source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
  RUN_CSIM=1 RUN_COSIM=0 EXPORT_IP=0 FSA_SPLIT_D_PE_DIM=16 \
    FSA_SPLIT_D_HEAD_DIM=128 FSA_RTL_TIMELINE_LENGTH=16 \
    vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_hls.tcl \
    > "$root/H1_L16_csim_csynth.log" 2>&1
  echo $? > "$root/H1_L16_csim_csynth.exit"
) &
wait
