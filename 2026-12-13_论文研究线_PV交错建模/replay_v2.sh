#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
variant=$1
length=$2
causal=$3
name="${PREFIX:-}${variant}_L${length}_c${causal}"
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
solution="$root/work/$variant/hls/fsa_stream_split_d/build/solution1"
test "$(cat "$root/evidence/$variant/hls.status")" = 0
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
/opt/Xilinx_2024.2/Vivado/2024.2/bin/xsim fsa_stream_split_d -tclbatch "$root/capture_v2.tcl"
test -s h3.vcd
cp h3.vcd "$out/trace.vcd"
test -s "$sim/tv/rtldatafile/rtl.fsa_stream_split_d.autotvout_o_gmem.dat"
test -s "$sim/tv/rtldatafile/rtl.fsa_stream_split_d.autotvout_status.dat"

cd "$sim/wrapc_pc"
make -f cosim.pc.mk all
echo "Starting C post checking"
./cosim.pc.exe
echo "RTL replay with C pre/post checks finished: PASS"
