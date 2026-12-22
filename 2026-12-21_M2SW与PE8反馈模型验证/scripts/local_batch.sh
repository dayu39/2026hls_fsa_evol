#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
pids=()
for v in M2_SW H1_PE8 H3_PE8 M1_PE8 M2_PE8 M2_SW_PE8; do
  bash scripts/local_check.sh "$v" > "evidence/local_$v-launch.log" 2>&1 &
  pids+=("$!")
done
status=0
for p in "${pids[@]}"; do wait "$p" || status=1; done
echo "$status" > evidence/local_batch.exit
exit "$status"
