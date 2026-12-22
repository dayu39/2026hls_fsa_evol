#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
status=0
run_batch(){
  local pids=()
  for tag in "$@"; do
    bash scripts/local_point.sh "$tag" > "evidence/local_$tag-launch.log" 2>&1 &
    pids+=("$!")
  done
  for pid in "${pids[@]}"; do wait "$pid" || status=1; done
}
run_batch i5_k2_w8 i2_k2_w8 i2_k4_w8 i2_k3_w8
run_batch i1_k4_w8 i5_k2_w32 i2_k4_w32 i2_k2_w32
run_batch i5_k2_w16 i5_k2_w64 i2_k4_w16 i2_k2_w64
echo "$status" > evidence/local_batch.exit
exit "$status"
