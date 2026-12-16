"""Export H1-only inputs. No K>1 logs in this program."""
from pathlib import Path as P
import json,sys
def read(p):return json.loads(p.read_text())
def get(i,l,c):
 d=P('evidence')/f'i{i}k1'
 hw=read(d/'hw.json')
 w=hw['workers']['0']
 x=read(P(str(d)+f'_L{l}_c{c}')/'events.json')
 pv=w['pv']
 qk=w['qk']
 pe=w['shared_pe']
 a,={t['duration'] for r in x['workers'].values() for t in r['pv']}
 q,={t['duration'] for r in x['workers'].values() for t in r['qk']}
 raw='pv_row_sum' in (d/'warnings.txt').read_text(errors='ignore')
 gap=min(int(g) for r in x['workers'].values() for t in r['pv'] for g in t['gaps'])
 assert gap>=pe['ii'] and x['K']==1
 f=pe['latency']+1
 bound=pv['achieved_ii']
 return dict(target=i,R=8,D=128,W=8,L=l,causal=c,ipe=pe['ii'],latency=pe['latency'],F=f,
   ii=bound,pv=a,qk=q,req=x['ap_done'],observed_pv_min_gap=gap,raw_warning=raw,
   hls_C=pv['latency']-255*bound,rtl_C=a-255*bound,qk_ii=qk['achieved_ii'],
   feedback_range=[pe['latency'],bound],basis="H1 RAW, PE latency plus one feedback register as point assumption; actual resource floor from instance report. Same QK and C, delta_other=0. If constraints duplicate probe targets 4 then 8.")
if __name__=='__main__':
 batch=sys.argv[1]
 rows=[get(*map(int,(a+',8,0').split(',')[:3])) for a in sys.argv[2:]]
 with open(batch+'.json','x') as f:json.dump(rows,f,indent=2)
 print(json.dumps(rows,indent=1))
