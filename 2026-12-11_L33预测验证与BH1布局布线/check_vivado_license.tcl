set target xcvu37p_CIV-fsvh2892-2-e
create_project -in_memory -part $target
set probe [file normalize license_probe.v]
set handle [open $probe w]
puts $handle {module license_probe(input wire a, output wire y); assign y = a; endmodule}
close $handle
read_verilog $probe
synth_design -top license_probe -part $target -mode out_of_context
puts "FSA_TARGET_LICENSE_AVAILABLE"
