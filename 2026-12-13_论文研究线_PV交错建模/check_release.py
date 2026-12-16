from pathlib import Path as P
import csv,json,hashlib,sys
from audit import load,sha
import summarize_hls as h
for batch in sys.argv[1:]:
 d=P('predictions')/batch
 for line in (d/'manifest.sha256').read_text().splitlines():
  a,b=line.split('  ',1)
  public=json.loads(P('published_logs.json').read_text())
  if b in public:
   assert b.endswith(('_hls.log','_warnings.txt')) and [a,sha(P(b))]==public[b],b
  else:assert sha(P(b))==a,b
 frozen=P('evidence')/('batch_'+batch)
 assert (frozen/'seal').read_text().split()[0]==sha(d/'manifest.sha256')
 for r in load(d/'forecast.json'):
  i,k,l,c=[r[key] for key in ('target','K','L','causal')]
  tag=f'i{i}k{k}'
  p=P('evidence')/tag
  if k>1 or batch=='A':
   assert (frozen/'frozen').read_text().strip()<=(p/'start').read_text().strip()
  if not p.exists(): continue
  folder=p.with_name(('gate_' if tag=='i5k3' else '')+tag+f'_L{l}_c{c}')
  if not (folder/'events.json').exists():continue
  assert (p/'outer.status').read_text().strip()=='0'
  e=load(folder/'events.json')
  w=load(p/'hw.json')
  src=p/'syn/report'
  for j in (0,1):
   q,=src.glob(f'runQueryBlock_{j}_Pipeline_*109_1*csynth.rpt')
   a=h.instance_calls(q,'runPeArray')
   assert a==w['workers'][str(j)]['shared_pe']
   assert len(e['workers'][str(j)]['pv'])==r['P']
   for x in e['workers'][str(j)]['pv']:
    assert len(x['counter_cycles'])==r['N']
    assert len(x['empty_steps'])==r['E']
    assert len(x['slot_to_handshake'])==1
  print(batch,tag,l,c,'OK',w['actual_pe_instances_count'],e['ap_done'])
for p in P('evidence').glob('i5k?-r*-d*'):
 assert '[math-summary] 22/22' in (p/'regression.log').read_text(errors='replace')
 assert (p/'outer.status').read_text().strip()=='0'
