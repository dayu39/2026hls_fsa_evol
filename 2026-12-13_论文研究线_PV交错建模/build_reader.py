# Keep the archived edge convention and AXI checker. Record extra raw observations.
from pathlib import Path
s=Path("analyze_h3.py").read_text().split('def parse_stage')[0]
s=s.replace('if length == 17:', 'if gap is not None:')
s=s.replace('    if QK_LOOP in leaf and name in ("ap_start", "ap_done"):','''    if QK_LOOP in leaf and re.fullmatch(r"grp_runPeArray.*_ap_(start_reg|ready|done)",name):
        return worker[1], "qk", "pe_"+name.split("_ap_")[-1]
    if QK_LOOP in leaf and name in ("ap_start", "ap_done"):''')
s=s.replace('    return (worker[1], "pv", role) if role else None','''    if re.fullmatch(r"grp_runPeArray.*_ap_done",name):
        role="pe_done"
    if name.startswith(("bank","operation_","ap_enable_reg_pp0_iter","ap_CS_fsm_pp0_stage","ap_block_pp0_stage","and_ln","ap_predicate","icmp_ln","trunc_ln","select_ln","zext_ln","urem_ln","ap_loop_init")):
        role = name
    return (worker[1], "pv", role) if role else None''')
s=s.replace('    clock, last_edge','''        phase["qk"].update(pe_handshake=[],pe_done=[])
        phase["pv"].update(pe_done=[],samples=[])
    extras={}
    clock, last_edge''')
s=s.replace('                bank = (worker, "pv", "bank_issued")','''                q=phases["qk"]
                if value((worker,"qk","pe_start_reg"))==value((worker,"qk","pe_ready"))=="1":
                    q["pe_handshake"].append(cycle)
                for kind in ("pv","qk"):
                    key=(worker,kind,"pe_done")
                    if key in ids and value(key)=="1":
                        phases[kind]["pe_done"].append(cycle)
                if len(pv["start"])>len(pv["done"]) or pv["done"][-1:]==[cycle]:
                    pv["samples"].append((cycle,{name:values.get(code,"x") for name,code in extras[worker]}))
                bank = (worker, "pv", "bank_issued")''')
s=s.replace('                    ids_to_read =','''                    for w in stages:
                        extras[w]=[(k[2],v) for k,v in ids.items() if isinstance(k,tuple) and k[:2]==(w,"pv")]
                        assert (w,"qk","pe_start_reg") in ids and (w,"qk","pe_ready") in ids
                    ids_to_read =''')
Path('reader.py').write_bytes(s.encode())
