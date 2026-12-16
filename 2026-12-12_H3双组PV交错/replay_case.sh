#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
variant=$1
length=$2
causal=$3
name="${variant}_L${length}_c${causal}"
out="$root/evidence/$name"
working="$root/replay/$name"
mkdir -p "$out" "$root/replay"
exec 9>"$root/replay/$name.lock"
flock 9
if [[ -s "$out/exit.txt" ]]; then
    exit "$(cat "$out/exit.txt")"
fi
mkdir "$working"
exec > "$out/replay.log" 2>&1
record_exit() { printf '%s\n' "$?" > "$out/exit.txt"; date -Is > "$out/end.txt"; }
trap record_exit EXIT
date -Is > "$out/start.txt"
if [[ $variant == H1 && ! -s "$root/evidence/H1_l16/exit.txt" ]]; then
    archived=${H3_H1_ARCHIVE:-${HOME}/FSA_four_20261208/H1_L17_RTL}
    (cd "$archived" && sha256sum -c "$root/H1_design.sha256") > "$out/source_check.txt"
    solution="$archived/hls/fsa_stream_split_d/build/solution1"
else
    original=l16
    if [[ $variant == *_pe8 ]]; then original=l8; fi
    solution="$root/$variant/hls/fsa_stream_split_d/build/solution1"
    native="$root/evidence/${variant}_$original"
    if [[ $(cat "$native/exit.txt") != 0 ]]; then
        # An interrupted launcher can report an error after Vitis saved a valid result.
        grep -Fq 'C/RTL co-simulation finished: PASS' "$native/run.log"
        grep -Eq '\|[[:space:]]*Verilog\|[[:space:]]*Pass\|' "$solution/sim/report/fsa_stream_split_d_cosim.rpt"
        cp "$solution/sim/report/fsa_stream_split_d_cosim.rpt" "$out/native_cosim_pass.rpt"
        cp "$native/exit.txt" "$out/native_launcher_exit.txt"
    fi
fi
cp -a --reflink=auto "$solution/sim" "$working/"
sim="$working/sim"
snapshot=verilog/xsim.dir/fsa_stream_split_d
(cd "$solution/sim" && sha256sum "$snapshot/xsimk" "$snapshot/xsim.mem") > "$out/snapshot.sha256"
(cd "$sim" && sha256sum -c "$out/snapshot.sha256")
mv "$sim/tv" "$working/prior_tv"
mkdir -p "$sim/tv/cdatafile" "$sim/tv/rtldatafile"
python3 "$root/retarget_test.py" "$sim" "$length" "$causal"

cd "$sim/wrapc"
make -f cosim.tv.mk all
echo "Starting C pre checking"
./cosim.tv.exe

cd "$sim/verilog"
echo "Starting Verilog RTL replay"
/opt/Xilinx_2024.2/Vivado/2024.2/bin/xsim fsa_stream_split_d -tclbatch "$root/capture_h3.tcl"
test -s h3.vcd
cp h3.vcd "$out/trace.vcd"
test -s "$sim/tv/rtldatafile/rtl.fsa_stream_split_d.autotvout_o_gmem.dat"
test -s "$sim/tv/rtldatafile/rtl.fsa_stream_split_d.autotvout_status.dat"

cd "$sim/wrapc_pc"
make -f cosim.pc.mk all
echo "Starting C post checking"
./cosim.pc.exe
echo "RTL replay with C pre/post checks finished: PASS"
