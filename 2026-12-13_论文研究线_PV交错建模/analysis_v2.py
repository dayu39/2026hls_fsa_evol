from pathlib import Path as P
s=P('banks.py').read_text()
s=s.replace(" def decode(line):",''' # Some pipelines share a combinational enable under the outer stage 0 guard.
 conditions=dict(re.findall(r"^\\s*(ap_condition_\\d+) = (.*?);", "\\n".join(lines),re.M))
 def decode(line):
  m=re.search(r"1'b1 == (ap_condition_\\d+)",line)
  if m:
   assert any("ap_CS_fsm_pp0_stage0" in lines[x-3] and "ap_loop_init" in lines[x-2] for x,y in enumerate(lines) if y.strip()==line)
   line=conditions[m[1]]+" & (1'b0 == ap_block_pp0_stage0_11001) & (1'b1 == ap_CS_fsm_pp0_stage0) & (ap_loop_init == 1'b0)"''')
s=s.replace(" if matched:assert",''' if k>1:
  assert matched and len(wb)==len(expected),(worker,tag,matched,len(decoded),len(wb),len(expected))
 if matched:assert''')
P('gates.py').write_bytes(s.encode())
s=P('audit.py').read_text().replace('from banks import','from gates import')
s=s.replace("  assert row['input_fnv']", "  assert row['input_fnv']")
s=s.replace("  assert all(q['done']",'''    wr=[cycle for cycle,(g,wave,b) in zip(r['counter_cycles'],slots(k)) if g<16 and wave>=8]
    delta={v-u for u,v in zip(wr,r['writes'])}
    assert len(delta)==1,(tag,delta)
    r['slot_to_update']=delta.pop()
  assert all(q['done']''')
s=s.replace(" dump(folder/'events.json',row)",''' if tag=='i5k3':
  first=folder.with_name('i5k3_L8_c0')
  assert (first/'snapshot.sha256').read_bytes()==(folder/'snapshot.sha256').read_bytes()
  ev0,st0,_=rd.read_vcd(first/'trace.vcd')
  assert ev0==ev
  for j in ('0','1'):
   for kind in ('qk','pv'):
    for k0 in ('start','done','pe_handshake'):
     assert st0[j][kind][k0]==st[j][kind][k0]
 if l==17:
  assert (folder/'snapshot.sha256').read_bytes()==(folder.with_name(tag+'_L8_c0')/'snapshot.sha256').read_bytes()
 dump(folder/'events.json',row)''')
P('audit_v2.py').write_bytes(s.encode())
