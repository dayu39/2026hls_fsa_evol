#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
cd "$root"
python3 analyze_h3.py 8 0 H1 --pe 8
ready=()
for version in direct fixed; do
    out="evidence/${version}_pe8_l8"
    until [[ -s "$out/exit.txt" ]]; do sleep 20; done
    if [[ $(cat "$out/exit.txt") == 0 ]]; then
        if bash replay_case.sh "${version}_pe8" 8 0 &&
                python3 analyze_h3.py 8 0 H1 "$version" --pe 8 > "evidence/${version}_pe8_audit.log"; then
            ready+=("$version")
            continue
        fi
    fi
    echo "PE8 case failed: $version"
done
python3 analyze_h3.py 8 0 H1 "${ready[@]}" --pe 8
((${#ready[@]} == 2))
