#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
tags=(i5_k2_w16 i5_k2_w64 i2_k4_w16 i2_k2_w64)
for tag in "${tags[@]}"; do
    while [ ! -s "evidence/$tag/attempt1/outer.exit" ]; do sleep 60; done
    if [ "$(cat "evidence/$tag/attempt1/outer.exit")" = 0 ]; then
        cp work/"$tag"/attempt1/hls/fsa_stream_split_d/build/solution1/.autopilot/db/*Outline*117_5.sched.adb.xml evidence/"$tag"/attempt1/schedule/
    fi
done
files=()
for tag in "${tags[@]}"; do
    for f in evidence/"$tag"/attempt1/schedule/*Outline*117_5.sched.adb.xml; do
        [ -f "$f" ] && files+=("$f")
    done
done
test "${#files[@]}" -gt 0
test ! -e parent_4.tgz
tar czf parent_4.tgz "${files[@]}"
sha256sum parent_4.tgz > parent_4.sha256
