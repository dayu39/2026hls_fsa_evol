set top /apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d
set q $top/grp_run_fu_161/grp_runController_fu_106/grp_runQueryTile_fu_142
open_vcd queue_diag.vcd
foreach pattern [list \
    $top/ap_clk $top/ap_start $top/ap_ready $top/ap_done \
    $top/m_axi_o_gmem_AWVALID $top/m_axi_o_gmem_AWREADY \
    $top/m_axi_o_gmem_AWADDR $top/m_axi_o_gmem_AWLEN \
    $top/m_axi_o_gmem_WVALID $top/m_axi_o_gmem_WREADY \
    $top/m_axi_o_gmem_WDATA $top/m_axi_o_gmem_WLAST \
    $top/m_axi_o_gmem_BVALID $top/m_axi_o_gmem_BREADY \
    $q/ap_start $q/ap_done $q/ap_rst \
    $q/output1_num_data_valid $q/output1_full_n $q/output1_empty_n \
    $q/output1_dout $q/runQueryBlock_1_U0/output1_din \
    $q/runQueryBlock_1_U0/ap_start $q/runQueryBlock_1_U0/ap_done \
    $q/packQueryTile_U0/ap_start $q/packQueryTile_U0/ap_done \
    $q/gatherQueryTile_U0/ap_start $q/gatherQueryTile_U0/ap_done \
    $q/runQueryBlock_1_U0/output1_write \
    $q/packQueryTile_U0/output1_read \
    $q/gatherQueryTile_U0/output1_read \
    $q/output1_U/reset $q/output1_U/if_num_data_valid] {
    foreach signal [get_objects $pattern] {
        puts "QUEUE_SIGNAL $signal"
        log_vcd $signal
    }
}
foreach pattern [list \
    *grp_runAccumulatorColumns_fu_4016_ap_start_reg \
    *grp_runPeArray_fu_4050_ap_start_reg \
    *output_acc_we0 *output_acc_1_we0] {
    foreach signal [get_objects -r $pattern] {
        if {[string match *VITIS_LOOP_373_33* $signal]} {
            puts "PV_SIGNAL $signal"
            log_vcd $signal
        }
    }
}
run all
close_vcd
quit
