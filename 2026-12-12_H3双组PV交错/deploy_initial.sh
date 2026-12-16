#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p evidence
sha256sum -c prediction.sha256
date -Is > evidence/prediction_timestamp.txt
for variant in H1 direct fixed; do
    nohup bash run_initial.sh "$variant" regression > "evidence/${variant}_regression_launcher.log" 2>&1 < /dev/null &
done
for variant in direct fixed; do
    nohup bash run_initial.sh "$variant" l16 > "evidence/${variant}_l16_launcher.log" 2>&1 < /dev/null &
done
