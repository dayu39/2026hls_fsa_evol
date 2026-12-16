from pathlib import Path as P
# New analysis entry only. Keep pre-C predictor, capture and original parser intact.
p=P('gates.py').read_bytes()
assert p.count(b'grp_runPeArray|p_dout')==1
P('gates_final.py').write_bytes(p.replace(b'grp_runPeArray|p_dout',b'grp_runPeArray|p_dout|pe_result_out_accType'))
P('audit_final.py').write_bytes(P('audit_v2.py').read_bytes().replace(b'from gates import',b'from gates_final import'))
