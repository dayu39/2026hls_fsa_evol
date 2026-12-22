#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")"
mkdir -p evidence
(date -Is; hostname; df -h .; free -h; source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh; vitis_hls -version; which vitis-run) > evidence/environment.txt
pids=()
for v in H1 direct M1 M2; do
  bash run_matrix.sh "$v" > "evidence/$v-launch.log" 2>&1 &
  pids+=("$!")
done
status=0
for p in "${pids[@]}"; do wait "$p" || status=1; done
echo "$status" > evidence/batch.exit
date -Is > evidence/batch.end
exit "$status"
