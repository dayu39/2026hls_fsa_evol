set top /apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d
open_vcd l33.vcd
foreach name {ap_clk ap_start ap_done m_axi_o_gmem_AWVALID m_axi_o_gmem_AWREADY m_axi_o_gmem_AWADDR m_axi_o_gmem_AWLEN m_axi_o_gmem_AWSIZE m_axi_o_gmem_AWBURST m_axi_o_gmem_WVALID m_axi_o_gmem_WREADY m_axi_o_gmem_WDATA m_axi_o_gmem_WSTRB m_axi_o_gmem_WLAST m_axi_o_gmem_BVALID m_axi_o_gmem_BREADY m_axi_o_gmem_BRESP} {
    set objects [get_objects $top/$name]
    if {[llength $objects] != 1} {error "Missing or ambiguous signal $top/$name"}
    log_vcd [lindex $objects 0]
}
foreach signal [get_objects -r ap_start] {
    if {[regexp {/runQueryBlock_0_U0/.*/grp_[^/]*VITIS_LOOP_373_33[^/]*/ap_start$} $signal]} {
        puts "PV_LOOP $signal"
        log_vcd $signal
        log_vcd [string replace $signal end-7 end ap_done]
    }
}
run all
close_vcd
quit
