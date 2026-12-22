#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
mkdir -p evidence
(date -Is; hostname; df -h .; free -h; source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh; vitis_hls -version; which vitis-run) > evidence/environment.txt
sha256sum -c predictions/prediction.sha256 > evidence/frozen_check.txt
sha256sum predictions/prediction.sha256 > evidence/frozen_seal.sha256
date -Is > evidence/frozen_time.txt
pids=()
for v in M2_SW H1_PE8 H3_PE8 M1_PE8 M2_PE8 M2_SW_PE8; do
  bash scripts/run_matrix.sh "$v" > "evidence/$v-launch.log" 2>&1 &
  pids+=("$!")
done
status=0
for p in "${pids[@]}"; do wait "$p" || status=1; done
echo "$status" > evidence/batch.exit
date -Is > evidence/batch.end
exit "$status"
