#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
tag=$1
[[ "$tag" =~ ^i([125])_k([234])_w(8|16|32|64)$ ]]
i=${BASH_REMATCH[1]} k=${BASH_REMATCH[2]} w=${BASH_REMATCH[3]}
out="$root/evidence/local_$tag"
mkdir "$out"
trap 'echo $? > "$out/outer.exit"; date -Is > "$out/end.txt"' EXIT
cd "$root/src/$tag"
sha256sum -c "$root/predictions/${tag}_design.sha256" > "$out/source_check.txt"
vitis_include="/mnt/d/01_Software/xilinx/Vitis/2024.2/include"
mkdir "$out/objs"
flags=(-std=c++14 -O0 -Wno-unknown-pragmas -Iinclude -isystem "$vitis_include" -pthread -DFSA_LOCAL_MATH_STUBS -DHLS_NO_XIL_FPO_LIB -DFSA_SPLIT_D_PE_DIM=16 -DFSA_SPLIT_D_HEAD_DIM=128 -DFSA_MAX_SEQUENCE_LENGTH=4096 -DFSA_SPLIT_D_DMA_AXI_QKV_DEPTH=131072 -DFSA_SPLIT_D_DMA_AXI_O_DEPTH=262144 -DFSA_SPLIT_D_PE_ARRAY_II=$i -DFSA_PV_K=$k -DFSA_PV_W=$w)
srcs=(src/stream/split_d/split_d_dma.cpp src/stream/split_d/split_d_compute.cpp src/stream/split_d/split_d_controller.cpp src/stream/split_d/fsa_stream_split_d.cpp src/stream/arithmetic.cpp src/stream/local_math_stubs.cpp src/stream/dma.cpp src/stream/accumulator.cpp src/stream/pe_raw_fma.cpp src/stream/fp32_raw_fma.cpp)
g++ --version > "$out/compiler.txt"
set -x
for src in "${srcs[@]}"; do
 g++ "${flags[@]}" -c "$src" -o "$out/objs/$(basename "$src").o"
done
for case in regression fixed multi; do
 extra=()
 if [ "$case" = fixed ]; then extra=(-DFSA_RTL_TIMELINE_ONE_TILE=1 -DFSA_RTL_TIMELINE_LENGTH=16); fi
 if [ "$case" = multi ]; then extra=(-DFSA_RTL_TIMELINE_ONE_TILE=1 -DFSA_H4H5_MULTI_CASES=1); fi
 g++ "${flags[@]}" "${extra[@]}" tests/stream/test_fsa_stream_split_d.cpp "$out"/objs/*.o -o "$out/$case.exe"
 rc=0
 "$out/$case.exe" > "$out/$case.log" 2>&1 || rc=$?
 echo "$rc" > "$out/$case.exit"
 test "$rc" = 0
done
