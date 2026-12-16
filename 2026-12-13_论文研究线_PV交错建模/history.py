from pathlib import Path as P
import hashlib,sys,csv,json,shutil
D=P(__file__).resolve().parent
H=D.parent/'2026-12-12_H3双组PV交错'
out=D/'evidence/history'
out.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if H.exists():
 for v in ['H1','direct','fixed']:
  manifest=H/(v+'_design.sha256')
  items=manifest.read_text().splitlines()
  assert len(items)==89
  for line in items:
   h,f=line.split(maxsplit=1)
   assert h==sha(H/v/f),f
  print(v,89,sha(manifest))
  shutil.copy(manifest,out)
 for p in [*H.glob('*.patch'),*H.glob('预测*.md'),H/'evidence/cycle_comparison.csv',H/'evidence/hls_summary.json',*H.glob('evidence/PE*_comparison.json')]:
  shutil.copy(p,out)
 for pat in ['2026-11-18_PV静*/*逐key*/runQueryBlock_0_Pipeline*.rpt','2026-11-18_PV五*/evidence/pv_worker0_csynth.rpt','2026-11-19_PV*/*邻行*/evidence/runQueryBlock_0_Pipeline*365*.rpt','2026-12-01_H2多*/evidence/*_PV_loop_csynth.rpt','2026-12-01_H2多*/evidence/H1_regression.log','2026-12-11_L33*/L33*.md']:
  for p in D.parent.glob(pat):shutil.copy(p,out)
data=list(csv.DictReader((out/'cycle_comparison.csv').open(encoding='utf-8-sig')))
assert len(data)==15
for r,l,c,a,b in [(8,8,0,6725,5450),(16,16,0,10502,8587),(16,17,0,31698,24038),(16,33,0,65837,48602),(16,33,1,48107,36617)]:
 rec=json.loads((out/f'PE{r}_L{l}_c{c}_comparison.json').read_text())
 m=(l+r-1)//r
 pairs=m*(m+1)//2 if c else m*m
 assert len({e['output_sha256'] for e in rec.values()})==1
 for v in ['H1','direct','fixed']:
  row,=[x for x in data if (x['version'],x['pe'],x['length'],x['causal'])==(v,str(r),str(l),str(c))]
  tr=rec[v]
  assert tr['ap_done']==int(row['ap_done'])==(a if v=='H1' else b)
  for w in tr['workers'].values():
   assert len(w['pv'])==len(w['qk'])==pairs
   assert all(x['duration']==1281 for x in w['qk'])
   for x in w['pv']:
    ii=10 if v=='H1' else 5
    assert x['duration']==(16*(r+8)-1)*ii+12
    assert len(x['pe_handshakes'])==16*(r+7) and len(x['output_writes'])==128
 assert a-b==pairs*(16*(r+8)-1)*5
 print(r,l,c,pairs,a,b,(a-b)//pairs)
print('PASS history')
