# Capture the actual elaborated hierarchy, without assuming K or W.
set top /apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d
open_vcd phase9.vcd
proc require_signal {path} {
    set objects [get_objects $path]
    if {[llength $objects] != 1} {error "Missing or ambiguous signal $path"}
    log_vcd [lindex $objects 0]
    puts "CAPTURE $path"
}
foreach name {ap_clk ap_start ap_done m_axi_o_gmem_AWVALID m_axi_o_gmem_AWREADY m_axi_o_gmem_AWADDR m_axi_o_gmem_AWLEN m_axi_o_gmem_AWSIZE m_axi_o_gmem_AWBURST m_axi_o_gmem_WVALID m_axi_o_gmem_WREADY m_axi_o_gmem_WDATA m_axi_o_gmem_WSTRB m_axi_o_gmem_WLAST m_axi_o_gmem_BVALID m_axi_o_gmem_BREADY m_axi_o_gmem_BRESP} {
    require_signal $top/$name
}
set found [dict create]
foreach start [get_objects -r ap_start] {
    if {![regexp {/runQueryBlock_([01])_U0/(.+)/ap_start$} $start -> worker local]} {continue}
    set leaf [lindex [split $local /] end]
    if {[regexp {h3_pv_steps} $leaf]} {set phase pv
    } elseif {[regexp {VITIS_LOOP_109_1_VITIS_LOOP_110_2} $leaf]} {set phase qk
    } else {continue}
    set scope [string range $start 0 end-9]
    dict lappend found "$worker,$phase" $scope
}
foreach worker {0 1} {
    foreach phase {pv qk} {
        set scopes [dict get $found "$worker,$phase"]
        if {[llength $scopes]!=1} {error "Ambiguous worker $worker $phase scopes"}
        set scope [lindex $scopes 0]
        foreach n {ap_start ap_done} {require_signal $scope/$n}
        foreach pattern {*grp_runPeArray*_ap_start_reg *grp_runPeArray*_ap_ready} {
            set objects [get_objects $scope/$pattern]
            if {[llength $objects]!=1} {error "Missing PE handshake $scope/$pattern"}
            log_vcd [lindex $objects 0]
        }
        if {$phase eq "pv"} {
            foreach n {output_acc_we0 output_acc_address0} {require_signal $scope/$n}
            foreach pattern {bank_fu_* bank_reg_* *pv_group_operation* *grp_runAccumulatorColumns*_ap_start_reg} {
                foreach obj [get_objects $scope/$pattern] {log_vcd $obj}
            }
        }
    }
}
run all
close_vcd
quit
