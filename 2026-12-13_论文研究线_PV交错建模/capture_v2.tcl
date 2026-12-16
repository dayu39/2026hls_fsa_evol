set top /apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d
set pvScopes [dict create]
set qkScopes [dict create]
foreach start [get_objects -r ap_start] {
    if {![regexp {/runQueryBlock_([01])_U0/(.+)/ap_start$} $start -> worker local]} {continue}
    set leaf [lindex [split $local /] end]
    set scope [string range $start 0 end-9]
    if {[regexp -nocase {^grp_.*Pipeline_.*(h3_pv_steps|VITIS_LOOP_373_33)_fu_[0-9]+$} $leaf]} {
        dict lappend pvScopes $worker $scope
    }
    if {[regexp {^grp_.*Pipeline_VITIS_LOOP_109_1_VITIS_LOOP_110_2_fu_[0-9]+$} $leaf]} {
        dict lappend qkScopes $worker $scope
    }
}
proc one_signal {name} {
    set s [get_objects $name]
    if {[llength $s] != 1} {error "Missing or ambiguous signal: $name ($s)"}
    puts "CAPTURE $s"
    log_vcd [lindex $s 0]
}
proc unique_scope {scopes worker phase} {
    if {![dict exists $scopes $worker] || [llength [dict get $scopes $worker]] != 1} {
        error "Expected exactly one $phase loop for worker $worker; found $scopes"
    }
    return [lindex [dict get $scopes $worker] 0]
}
proc one_suffix {scope pattern} {
    set s [get_objects $scope/$pattern]
    if {[llength $s] != 1} {error "Missing or ambiguous signal: $scope/$pattern ($s)"}
    one_signal [lindex $s 0]
}
open_vcd h3.vcd
foreach name {ap_clk ap_start ap_done m_axi_o_gmem_AWVALID m_axi_o_gmem_AWREADY m_axi_o_gmem_AWADDR m_axi_o_gmem_AWLEN m_axi_o_gmem_AWSIZE m_axi_o_gmem_AWBURST m_axi_o_gmem_WVALID m_axi_o_gmem_WREADY m_axi_o_gmem_WDATA m_axi_o_gmem_WSTRB m_axi_o_gmem_WLAST m_axi_o_gmem_BVALID m_axi_o_gmem_BREADY m_axi_o_gmem_BRESP} {
    one_signal $top/$name
}
foreach worker {0 1} {
    set pv [unique_scope $pvScopes $worker PV]
    set qk [unique_scope $qkScopes $worker QK]
    foreach s [list $pv $qk] {
        one_signal $s/ap_start
        one_signal $s/ap_done
    }
    one_suffix $pv *grp_runPeArray*_ap_start_reg
    one_suffix $pv *grp_runPeArray*_ap_ready
    one_suffix $pv *grp_runAccumulatorColumns*_ap_start_reg
    one_signal $pv/output_acc_we0
    one_signal $pv/output_acc_address0
    foreach scope [list $qk $pv] {
        foreach pat {*grp_runPeArray*_ap_ready *grp_runPeArray*_ap_start_reg *grp_runPeArray*_p_done bank* trunc_ln378* ap_predicate_pred* ap_loop_init pv_group_operation* operation_* ap_enable_reg_pp0_iter* ap_CS_fsm_pp0_stage* ap_block_pp0_stage*_11001 and_ln*} {
            foreach signal [get_objects -quiet $scope/$pat] {
                if {$scope eq $pv && [regexp {grp_runPeArray.*_ap_(start_reg|ready)$} $signal]} {continue}
                puts "EXTRA $signal"
                log_vcd $signal
            }
        }
    }
}
run all
close_vcd
quit
