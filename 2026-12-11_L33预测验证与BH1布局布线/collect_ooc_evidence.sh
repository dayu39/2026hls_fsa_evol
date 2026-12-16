#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mapfile -d '' reports < <(
    find ooc_B ooc_H1 -maxdepth 1 -type f \( -name '*.rpt' -o -name '*.log' -o -name '*.sha256' -o -name '*.txt' -o -name 'input_top.v' \) -print0 | sort -z
)
tar -czf ooc_reports.tar.gz "${reports[@]}" evidence/ooc_B.exit evidence/ooc_H1.exit evidence/ooc_B.start evidence/ooc_H1.start evidence/ooc_B.end evidence/ooc_H1.end
