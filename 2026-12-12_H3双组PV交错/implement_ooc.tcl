if {$argc != 1} {error "usage: implement_ooc.tcl <generated impl/verilog directory>"}
set rtl [file normalize [lindex $argv 0]]
set top fsa_stream_split_d
set part xcvu37p_CIV-fsvh2892-2-e
if {![file exists [file join $rtl $top.v]]} {error "The full HLS top is missing"}
set_param general.maxThreads 8
create_project -in_memory -part $part
set_property target_language Verilog [current_project]
foreach script [lsort [glob -directory $rtl *_ip.tcl]] {
    source $script
}
add_files [lsort [glob -directory $rtl *.v]]
set xdc [file normalize [file join [file dirname [info script]] ooc_100mhz.xdc]]
add_files -fileset constrs_1 $xdc
set_property top $top [current_fileset]
update_compile_order -fileset sources_1

# Capture early reports even if placement or routing fails.
synth_design -top $top -part $part -mode out_of_context
set blackboxes [get_cells -hier -filter {IS_BLACKBOX == 1}]
if {[llength $blackboxes]} {error "Unresolved black boxes: $blackboxes"}
report_utilization -file post_synth_utilization.rpt
report_clocks -file post_synth_clocks.rpt
write_checkpoint -force post_synth.dcp
puts "FSA_STAGE synth_done"
opt_design
report_utilization -file post_opt_utilization.rpt
puts "FSA_STAGE opt_done"
place_design
report_utilization -file post_place_utilization.rpt
report_utilization -slr -file post_place_slr.rpt
report_timing_summary -delay_type min_max -report_unconstrained -file post_place_timing.rpt
write_checkpoint -force post_place.dcp
puts "FSA_STAGE place_done"
route_design
report_route_status -file post_route_status.rpt
report_utilization -file post_route_utilization.rpt
report_utilization -slr -file post_route_slr.rpt
report_timing_summary -delay_type min_max -report_unconstrained -max_paths 10 -file post_route_timing.rpt
report_timing -delay_type max -max_paths 20 -file post_route_setup_paths.rpt
report_timing -delay_type min -max_paths 20 -file post_route_hold_paths.rpt
report_clocks -file post_route_clocks.rpt
report_drc -file post_route_drc.rpt
write_checkpoint -force post_route.dcp
puts "FSA_STAGE route_done"
