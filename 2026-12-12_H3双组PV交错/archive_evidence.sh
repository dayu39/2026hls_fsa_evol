#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
cd "$root"
mkdir -p raw
for version in H1 direct fixed H1_pe8 direct_pe8 fixed_pe8; do
    if [[ $version == H1 ]]; then
        project=${HOME}/FSA_four_20261208/H1_L17_RTL
    else
        project="$root/$version"
    fi
    solution="$project/hls/fsa_stream_split_d/build/solution1"
    [[ -d "$solution" ]] || continue
    out="$root/raw/$version"
    mkdir -p "$out"
    for folder in syn/report sim/report; do
        if [[ -d "$solution/$folder" ]]; then
            mkdir -p "$out/$folder"
            cp -a "$solution/$folder/." "$out/$folder/"
        fi
    done
    if [[ -d "$solution/syn/verilog" ]]; then
        mkdir -p "$out/syn/verilog"
        find "$solution/syn/verilog" -maxdepth 1 -name '*.v' \
            \( -iname '*runQueryBlock*' -o -iname '*runPeArray*' -o -iname '*runQueryTile*' \
               -o -name 'fsa_stream_split_d.v' \) \
            -exec cp -a -t "$out/syn/verilog" {} +
    fi
    if [[ -d "$solution/.autopilot/db" ]]; then
        mkdir -p "$out/schedule"
        find "$solution/.autopilot/db" -maxdepth 1 \
            \( -iname '*h3_pv_steps*.sched.adb.xml' -o -iname '*VITIS_LOOP_373_33*.sched.adb.xml' \) \
            -exec cp -a -t "$out/schedule" {} +
    fi
done
for version in direct fixed; do
    if [[ -d ooc_$version ]]; then
        mkdir -p "raw/ooc_$version"
        find "ooc_$version" -maxdepth 1 -type f \
            \( -name '*.rpt' -o -name '*.txt' -o -name '*.sha256' -o -name 'vivado_stdout.log' \) \
            -exec cp -a -t "raw/ooc_$version" {} +
    fi
done
tar -czf h3_evidence.tar.gz evidence raw
sha256sum h3_evidence.tar.gz
