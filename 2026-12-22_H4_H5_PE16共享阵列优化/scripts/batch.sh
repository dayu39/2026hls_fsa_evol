#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
mkdir -p evidence work
trap 'echo $? > evidence/batch.exit; date -Is > evidence/batch.end' EXIT
(date -Is; hostname; df -h .; free -h; source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh; vitis_hls -version; which vitis-run) > evidence/environment.txt
sha256sum -c predictions/frozen.sha256 > evidence/frozen_check.txt
sha256sum predictions/frozen.sha256 > evidence/frozen_seal.sha256
date -Is > evidence/frozen_time.txt
status=0
run_batch(){
    local pids=() tags=("$@")
    for tag in "${tags[@]}"; do
        bash scripts/run_point.sh "$tag" > "evidence/$tag-launch.log" 2>&1 &
        pids+=("$!")
    done
    for pid in "${pids[@]}"; do wait "$pid" || status=1; done
}
# Baseline must be verified before attributing the performance changes.
run_batch i5_k2_w8
python3 scripts/check_baseline.py > evidence/baseline_check.log 2>&1 || { echo 'Baseline failed; inspect before claiming improvement' >> evidence/baseline_check.log; status=1; }
# H4 first, with A/C issued before B/D.
run_batch i2_k2_w8 i2_k4_w8 i2_k3_w8 i1_k4_w8
# H5 matched comparisons, then remaining wave-width points.
run_batch i5_k2_w32 i2_k4_w32 i2_k2_w32
run_batch i5_k2_w16 i5_k2_w64 i2_k4_w16 i2_k2_w64
exit "$status"
