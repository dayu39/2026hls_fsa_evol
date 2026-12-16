set SCRIPT_DIR [file dirname [file normalize [info script]]]
open_project [file join $SCRIPT_DIR build]
open_solution solution1
cosim_design -rtl verilog -trace_level all -enable_dataflow_profiling
exit
