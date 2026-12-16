set top /apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d
open_vcd h2_top.vcd
foreach signal [list \
    $top/ap_clk $top/ap_start $top/ap_done \
    $top/m_axi_o_gmem_WVALID $top/m_axi_o_gmem_WREADY \
    $top/m_axi_o_gmem_WLAST $top/m_axi_o_gmem_BVALID \
    $top/m_axi_o_gmem_BREADY] {
    log_vcd $signal
}
foreach signal [get_objects -r *output1_write] {
    puts "H2_WORKER1_WRITE $signal"
    log_vcd $signal
}
foreach signal [get_objects -r *output1_full_n] {
    puts "H2_WORKER1_FULL_N $signal"
    log_vcd $signal
}
run all
close_vcd
quit
