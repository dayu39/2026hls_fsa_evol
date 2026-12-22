#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p evidence
for v in M1 M2; do
  (cd "$v"; sha256sum -c "../${v}_design.sha256" > "../evidence/${v}_hash.txt"; bash validate_local_wsl.sh > "../evidence/${v}_cpp.log" 2>&1)
  tail -4 "evidence/${v}_cpp.log"
done
