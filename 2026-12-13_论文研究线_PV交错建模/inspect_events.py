from audit import *
for path in sorted(P('evidence').glob('*_L*_c*/events.json')):
 tr=load(path);w=tr['workers']['0'];r=w['pv'][0];q=w['qk'][0]
 print(path.parent.name,'qk',q['start'],q['done'],'pv',r['start'],r['done'],'w/b/end',*[tr[a] for a in ('first_w','last_w','last_b','ap_done')],'slot',r['slot_to_handshake'],'gates',r['decoded_raw_gates'],len(r['row_writebacks']),r['bank_signals'])
