#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
source /opt/Xilinx_2024.2/Vitis/2024.2/settings64.sh
set -u
name=$1
version=${name%%_*}
mode=${name##*c}
archived="${HOME}/FSA_four_20261208/${version}_L17_RTL"
archived_solution="$archived/hls/fsa_stream_split_d/build/solution1"
working="$root/replay_$name"
mkdir "$working"
exec > "$root/evidence/${name}_archive_replay.log" 2>&1
date -Is
(cd "$archived" && sha256sum -c "$root/${version}_design.sha256") > "$root/evidence/${name}_archive_source_check.txt"
cp -a --reflink=auto "$archived_solution/sim" "$working/"
sim="$working/sim"
snapshot="verilog/xsim.dir/fsa_stream_split_d"
(cd "$archived_solution/sim" && sha256sum "$snapshot/xsimk" "$snapshot/xsim.mem") > "$root/evidence/${name}_snapshot.sha256"
(cd "$sim" && sha256sum -c "$root/evidence/${name}_snapshot.sha256")
mv "$sim/tv" "$working/prior_tv"
mkdir -p "$sim/tv/cdatafile" "$sim/tv/rtldatafile"
python3 "$root/retarget_generated_test.py" "$sim" "$mode"

cd "$sim/wrapc"
make -f cosim.tv.mk all
echo "Starting C pre checking"
./cosim.tv.exe

cd "$sim/verilog"
/opt/Xilinx_2024.2/Vivado/2024.2/bin/xsim fsa_stream_split_d -tclbatch "$root/capture_l33.tcl"
test -s "$sim/tv/rtldatafile/rtl.fsa_stream_split_d.autotvout_o_gmem.dat"
test -s "$sim/tv/rtldatafile/rtl.fsa_stream_split_d.autotvout_status.dat"

cd "$sim/wrapc_pc"
make -f cosim.pc.mk all
echo "Starting C post checking"
./cosim.pc.exe
cp "$sim/verilog/l33.vcd" "$root/evidence/${name}_archive.vcd"
echo "Archived RTL replay with C pre/post checks finished: PASS"
date -Is
