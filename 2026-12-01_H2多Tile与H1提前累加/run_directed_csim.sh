#!/usr/bin/env bash
set -eo pipefail
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
root=${HOME}/H1_H2_20261201
for name in B_directed H1_directed; do
  cd "$root/$name"
  FSA_SPLIT_D_PE_DIM=16 FSA_SPLIT_D_HEAD_DIM=128 \
    vitis-run --mode hls --tcl hls/fsa_stream_split_d/run_directed.tcl \
    > "$root/${name}.log" 2>&1
done
