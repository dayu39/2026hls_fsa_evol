#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
mkdir -p raw
for v in M2_SW H1_PE8 H3_PE8 M1_PE8 M2_PE8 M2_SW_PE8; do
 s="src/$v/hls/fsa_stream_split_d/build/solution1"
 out="raw/$v"
 mkdir -p "$out/syn" "$out/schedule"
 if [ -d "$s/syn/report" ]; then
   cp -a "$s/syn/report" "$out/syn/"
 fi
 if [ -d "$s/syn/verilog" ]; then
   mkdir -p "$out/syn/verilog"
   find "$s/syn/verilog" -maxdepth 1 -type f \( -name '*runQueryBlock*.v' -o -name '*runPeArray*.v' -o -name '*runQueryTile*.v' -o -name '*runAccumulatorColumns*.v' -o -name '*mux*.v' -o -name 'fsa_stream_split_d.v' \) -exec cp -t "$out/syn/verilog" {} +
 fi
 if [ -d "$s/.autopilot/db" ]; then
   find "$s/.autopilot/db" -maxdepth 1 -type f \( -iname '*h3_pv_steps*.sched.adb.xml' -o -iname '*VITIS_LOOP_373_33*.sched.adb.xml' -o -iname '*109_1_VITIS_LOOP_110_2*.sched.adb.xml' \) -exec cp -t "$out/schedule" {} +
 fi
done
tar czf evidence_remote.tgz evidence raw batch.log
sha256sum evidence_remote.tgz
