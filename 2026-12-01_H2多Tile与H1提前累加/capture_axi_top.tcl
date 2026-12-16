set top /apatb_fsa_stream_split_d_top/AESL_inst_fsa_stream_split_d
open_vcd axi_top.vcd
foreach signal [list \
    $top/ap_clk $top/ap_start $top/ap_done \
    $top/m_axi_o_gmem_WVALID $top/m_axi_o_gmem_WREADY \
    $top/m_axi_o_gmem_WDATA $top/m_axi_o_gmem_WLAST \
    $top/m_axi_o_gmem_BVALID $top/m_axi_o_gmem_BREADY \
    $top/m_axi_o_gmem_AWVALID $top/m_axi_o_gmem_AWREADY \
    $top/m_axi_o_gmem_AWADDR $top/m_axi_o_gmem_AWLEN] {
    log_vcd $signal
}
foreach signal [get_objects -r *output1_write] {log_vcd $signal}
foreach signal [get_objects -r *output1_full_n] {log_vcd $signal}
foreach signal [get_objects -r *output1_read] {puts "OUTPUT1_READ_SIGNAL $signal"; log_vcd $signal}
foreach signal [get_objects -r *output1_empty_n] {puts "OUTPUT1_EMPTY_N_SIGNAL $signal"; log_vcd $signal}
run all
close_vcd
quit
