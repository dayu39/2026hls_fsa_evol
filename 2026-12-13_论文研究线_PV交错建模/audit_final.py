from pathlib import Path as P
import json,sys,re,csv,hashlib
import reader as rd
import summarize_hls as h
def load(p):return json.loads(p.read_text(encoding='utf8'))
def dump(p,x):p.write_bytes((json.dumps(x,indent=2)+'\n').encode())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def hardware(tag):
 d=P('evidence')/tag
 i,k=map(int,tag[1:].split('k'))
 for j in ['regression','hls']:
  assert (d/(j+'.status')).read_text().strip()=='0'
  s=(d/(j+'.log')).read_text(errors='replace')
  assert re.search(r'PAPER_FLAGS .*?-DFSA_SPLIT_D_PE_DIM=8 .*?-DFSA_SPLIT_D_HEAD_DIM=128 .*?-DFSA_MAX_SEQUENCE_LENGTH=4096 .*?-DFSA_SPLIT_D_PE_ARRAY_II='+str(i)+' -DFSA_PV_K='+str(k)+r'\b',s)
  if j=='regression':assert '[math-summary] 22/22' in s and '[PASS] fsa_stream_split_d' in s
 for l in (d/'source.sha256').read_text().splitlines():
  a,b=l.split(maxsplit=1)
  assert sha(P('src')/f'k{k}'/b)==a,b
 hw=h.extract(P('evidence'),tag)
 rpt=(d/'sim/report/fsa_stream_split_d_cosim.rpt').read_text()
 hw['cosim']=int(re.search(r'Verilog\s*\|\s*Pass\s*\|\s*(\d+)',rpt)[1])
 assert hw['workers']['0']==hw['workers']['1'], hw['workers']
 hw['eligible']=hw['actual_pe_instances_count']==hw['actual_accumulator_instances_count']==2
 hw['CSim']='22/22'
 dump(d/'hw.json',hw)
 return hw
def slots(k):
 return [(b+j,w,j) for b in range(0,16,k) for w in range(16) for j in range(k)]
def audit(tag,l=8,c=0):
 from gates_final import check_bank
 i,k=map(int,tag[1:].split('k'))
 hw=hardware(tag)
 folder=P('evidence')/f'{tag}_L{l}_c{c}'
 if tag=='i5k3':folder=folder.with_name('gate_'+folder.name)
 assert (folder/'exit.txt').read_text().strip()=='0'
 ev,st,names=rd.read_vcd(folder/'trace.vcd')
 row,words=rd.check_axi(ev,l)
 rd.check_log(folder/'replay.log',l,c,row)
 ref=P('evidence')/f'i{i}k1_L{l}_c{c}'
 data=''.join(f'{w:016x}\n' for w in words)
 (folder/'axi_words.hex').write_bytes(data.encode())
 if k!=1:
  h1=load(ref/'events.json')
  assert row['input_fnv']==h1['input_fnv'] and row['reference_sha256']==h1['reference_sha256']
  expected=(ref/'axi_words.hex').read_text().splitlines()
  assert len(expected)==len(words)
  for pos,(x,y) in enumerate(zip(data.splitlines(),expected)):
   assert x==y,(tag,pos,pos//64,(pos%64)*2,((pos%64)//4)%k,x,y)
 if l==8:assert row['input_fnv']=='0xf54f2bd092487ff5' and row['output_fnv']=='0x1dc8cc7b7ba96496'
 row.update(bitwise=True,L=l,causal=c,target=i,K=k,workers={},signals={'/'.join(x) if isinstance(x,tuple) else x:y for x,y in names.items()})
 t=ev['start'][0]
 m=(l+7)//8
 tiles=[(q,v) for q in range(m) for v in range(q+1 if c else m)]
 valid=[(g,w,b) for g,w,b in slots(k) if g<16 and w<15]
 addresses=[8*g+w-8 for g,w,b in slots(k) if g<16 and w>=8]
 for worker,ph in st.items():
  res=row['workers'][worker]={'pv':[],'qk':[]}
  for kind,e in ph.items():
   assert len(e['start'])==len(e['done'])==len(tiles)
   for ix,(a,z) in enumerate(zip(e['start'],e['done'])):
    assert a<z
    def times(key):return [j-t for j in e[key] if a<=j<=z]
    pe=times('pe_handshake')
    r=dict(tile=tiles[ix],start=a-t,done=z-t,duration=z-a,pe=pe,pe_done=times('pe_done'),gaps=rd.histogram(pe))
    res[kind].append(r)
    if kind=='qk':
     assert len(pe)==128,(tag,worker,len(pe))
     continue
    assert len(pe)==len(valid)==240,(tag,worker,len(pe))
    addr=[e['output_address'][j] for j,v in enumerate(e['output_update']) if a<=v<=z]
    assert addr==addresses,(tag,worker,ix,addr)
    r.update(addresses=addr,writes=times('output_update'))
    samples=[(u-t,s) for u,s in e['samples'] if a<=u<=z]
    r.update(check_bank(samples,k,pe,valid,slots(k),hw['workers'][worker]['pv'],worker,tag))
    wr=[cycle for cycle,(g,wave,b) in zip(r['counter_cycles'],slots(k)) if g<16 and wave>=8]
    delta={v-u for u,v in zip(wr,r['writes'])}
    assert len(delta)==1,(tag,delta)
    r['slot_to_update']=delta.pop()
  assert all(q['done']<=p['start'] for q,p in zip(res['qk'],res['pv']))
 if tag=='i5k3':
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
 dump(folder/'events.json',row)
 v=row['workers']['0']['pv'][0]
 print(tag,l,c,'PASS',row['ap_done'],v['duration'],v['gaps'],v.get('bank_evidence'))
 return row
if __name__=='__main__':
 for x in sys.argv[1:]:
  a,*b=x.split(',')
  audit(a,*map(int,b))
