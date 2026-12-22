"""Read-only cross-check of Vitis schedule, generated Verilog and II warnings."""
import csv, sys, re
from pathlib import Path
from collections import Counter, defaultdict
root = Path(sys.argv[1]) if len(sys.argv)>1 else Path("D:/workspace/hls/aftermid/2026-12-21_M1M2")
out = Path(__file__).resolve().parent
rows = []
for v, banks in [('M1',1),('M2',2)]:
    tag = 'VITIS_LOOP_373_33' if banks==1 else 'h3_pv_steps'
    log = (root/'evidence'/v/'synth.log').read_text(errors='replace').splitlines()
    for w in (0,1):
        stem = f'runQueryBlock_{w}_Pipeline_{tag}'
        base = root/'raw'/v
        xml = (base/'schedule'/(stem+'.sched.adb.xml')).read_text(errors='replace')
        rtl = (base/'syn'/'verilog'/('fsa_stream_split_d_'+stem+'.v')).read_text(errors='replace')
        pins, states, reads, warnings = [defaultdict(list) for _ in range(4)]
        for pin,port in re.findall(r'\.din(\d+)\((pv_partial_sum\w*?)_i\)',rtl):
            pins[port].append(int(pin))
        for m in re.finditer(r'<operation\b([^>]*)>(.*?)</operation>',xml,re.S):
            st = re.search(r'st_id="(\d+)"', m[1])
            if not st: continue
            wr = re.search(r'\bwrite void .*?i32 %(pv_partial_sum\w*), i32 %pe_result',m[2])
            rd = re.search(r'%(pv_partial_sum\w*)_read\s*=\s*read i32',m[2])
            if wr: states[wr[1]].append(int(st[1]))
            if rd: reads[rd[1]].append(int(st[1]))
        for n,line in enumerate(log,1):
            if stem not in line or '200-880' not in line: continue
            h = re.search(r'II = (\d+), distance = (\d+).*?\x27(pv_partial_sum_\d+)_write_ln\d+.*?\x27\3_read',line)
            if h: warnings[h[3]].append(f'II={h[1]} d={h[2]} line={n}')
        assert set(states)==set(pins)==set(reads) and len(states)==64*banks
        assert warnings and set(warnings)<=set(states)
        for port,ss in states.items():
            assert len(set(pins[port]))==1 and len(ss)==15 and len(reads[port])==1
            rows.append(dict(version=v,worker=w,port=port,rtl_mux_din=pins[port][0],read_state=reads[port][0],
                last_write_state=max(ss),write_states=' '.join(map(str,sorted(ss))),
                named_RAW_rejections=' | '.join(warnings.get(port, []))))
        print(v,w,Counter((pins[p][0],max(ss)) for p,ss in states.items()),dict(warnings))
with (out/'ports.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

