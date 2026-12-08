set SCRIPT_DIR [file dirname [file normalize [info script]]]
set ROOT [file normalize [file join $SCRIPT_DIR "../.."]]
set PE_DIM 16
set HEAD_DIM 128
set MAX_SEQUENCE_LENGTH 4096
set QKV_DEPTH [expr {$MAX_SEQUENCE_LENGTH*$HEAD_DIM/4}]
set O_DEPTH [expr {$MAX_SEQUENCE_LENGTH*$HEAD_DIM/2}]
set CFLAGS "-std=c++14 -I[file join $ROOT include] -DFSA_SPLIT_D_PE_DIM=$PE_DIM -DFSA_SPLIT_D_HEAD_DIM=$HEAD_DIM -DFSA_MAX_SEQUENCE_LENGTH=$MAX_SEQUENCE_LENGTH -DFSA_SPLIT_D_DMA_AXI_QKV_DEPTH=$QKV_DEPTH -DFSA_SPLIT_D_DMA_AXI_O_DEPTH=$O_DEPTH"
open_project -reset [file join $SCRIPT_DIR regression_build]
set_top fsa_stream_split_d
foreach SOURCE {
    split_d/fsa_stream_split_d.cpp
    split_d/split_d_controller.cpp
    split_d/split_d_compute.cpp
    split_d/split_d_dma.cpp
    arithmetic.cpp
    fp32_raw_fma.cpp
    pe_raw_fma.cpp
    dma.cpp
    accumulator.cpp
} {
    add_files [file join $ROOT "src/stream/$SOURCE"] -cflags $CFLAGS
}
add_files -tb [file join $ROOT "tests/stream/test_fsa_stream_split_d.cpp"] -cflags $CFLAGS
open_solution -reset solution1 -flow_target vivado
set_part {xcvu37p_CIV-fsvh2892-2-e}
create_clock -period 10 -name default
set_clock_uncertainty 2.7
csim_design
exit
