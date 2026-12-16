# Re-run the already validated XSim snapshot with only timing signals in VCD.
# The generated RTL and the deterministic C/RTL input files are unchanged.
set top /apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d
set base $top/grp_run_fu_161/grp_runController_fu_106/grp_runQueryTile_fu_142
set worker(0) $base/runQueryBlock_0_U0
set worker(1) $base/runQueryBlock_1_U0
set outline(0) $worker(0)/grp_runQueryBlock_0_Outline_VITIS_LOOP_117_5_fu_388
set outline(1) $worker(1)/grp_runQueryBlock_1_Outline_VITIS_LOOP_117_5_fu_396
set recip(0) $worker(0)/grp_reciprocalColumns_fu_465
set recip(1) $worker(1)/grp_reciprocalColumns_fu_473
set acc(0) $worker(0)/grp_runAccumulatorColumns_fu_1048
set acc(1) $worker(1)/grp_runAccumulatorColumns_fu_1091

open_vcd timeline_selected.vcd
foreach signal [list \
    $top/ap_clk $top/ap_start $top/ap_done \
    $top/m_axi_q_gmem_RVALID $top/m_axi_q_gmem_RREADY \
    $top/m_axi_k_gmem_RVALID $top/m_axi_k_gmem_RREADY \
    $top/m_axi_v_gmem_RVALID $top/m_axi_v_gmem_RREADY \
    $top/m_axi_o_gmem_WVALID $top/m_axi_o_gmem_WREADY \
    $top/m_axi_o_gmem_WLAST $top/m_axi_o_gmem_BVALID \
    $top/m_axi_o_gmem_BREADY] {
    log_vcd $signal
}

for {set w 0} {$w < 2} {incr w} {
    foreach signal [list \
        $worker($w)/ap_start $worker($w)/ap_done \
        $worker($w)/output${w}_write $worker($w)/output${w}_full_n \
        $outline($w)/ap_start $outline($w)/ap_done \
        $outline($w)/grp_runPeArray_fu_5762/ap_start \
        $outline($w)/grp_runPeArray_fu_5762/ap_ready \
        $outline($w)/grp_runPeArray_fu_5762/ap_done \
        $acc($w)/ap_start $acc($w)/ap_ready $acc($w)/ap_done \
        $outline($w)/running_sum_0_out_ap_vld \
        $outline($w)/output_acc_we0 \
        $recip($w)/ap_start $recip($w)/ap_ready $recip($w)/ap_done] {
        log_vcd $signal
    }
    for {set col 1} {$col < 8} {incr col} {
        log_vcd $outline($w)/running_sum_${col}_0_out_ap_vld
        log_vcd $outline($w)/output_acc_${col}_we0
    }
    for {set i 256} {$i < 384} {incr i} {
        log_vcd $outline($w)/grp_runPeArray_fu_5762/ap_return_$i
    }
}

run all
close_vcd
quit
