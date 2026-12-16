#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p evidence
run() {
    local task=$1
    shift
    date -Is > "evidence/${task}.start"
    "$@"
    local code=$?
    printf '%s\n' "$code" > "evidence/${task}.exit"
    date -Is > "evidence/${task}.end"
    return "$code"
}
if [[ $1 == rtl ]]; then
    for causal in 0 1; do
        run "${2}_c$causal" bash run_rtl.sh "${2}_c$causal"
    done
elif [[ $1 == ooc ]]; then
    for version in B H1; do
        run "ooc_$version" bash run_ooc.sh "$version"
    done
else
    exit 2
fi
