source /home/fpga_user/H1_H2_20261201/capture_axi_top_signals.tcl
foreach pattern [list \
    *grp_runAccumulatorColumns_fu_4016_ap_start_reg \
    *grp_runPeArray_fu_4050_ap_start_reg \
    *output_acc_we0 \
    *output_acc_1_we0] {
    foreach signal [get_objects -r $pattern] {
        if {[string match *VITIS_LOOP_373_33* $signal]} {
            puts "H1_OVERLAP_SIGNAL $signal"
            log_vcd $signal
        }
    }
}
run all
close_vcd
quit
