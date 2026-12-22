#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")"
pids=()
for v in H1 direct M1 M2; do
  bash local_check.sh "$v" > "evidence/local_$v-launch.log" 2>&1 &
  pids+=("$!")
done
status=0
for p in "${pids[@]}"; do wait "$p" || status=1; done
echo "$status" > evidence/local_batch.exit
exit "$status"
