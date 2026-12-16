from pathlib import Path as P
import sys,json,hashlib,datetime,subprocess,shutil
batch=sys.argv[1]
d=P('predictions')/batch
d.mkdir(parents=True)
shutil.copy('model_v2.py',d/'predict.py')
shutil.copy(batch+'.json',d)
if batch=='A':
 for x in ('PE8_L8_c0_comparison.json','hls_summary.json'):
  orig=json.load(open('evidence/history/'+x))
  (d/x).write_text(json.dumps({k:v for k,v in orig.items() if k in ['H1_pe8','H1']},indent=2))
else:
 for b in json.load(open(batch+'.json')):
  name='i%sk1'%b['target']
  for f in ('hw.json','events.json','warnings.txt','hls.log'):
   p=P('evidence')/(name if f!='events.json' else name+'_L%d_c%d'%(b['L'],b['causal']))/f
   shutil.copy(p,d/(p.parent.name+'_'+f))
out=subprocess.check_output([sys.executable,d/'predict.py',d/(batch+'.json')])
(d/'forecast.json').write_bytes(out)
(d/'time.txt').write_text(datetime.datetime.now().astimezone().isoformat()+'\n')
files=sorted([p for p in P('src').rglob('*') if p.is_file()]+[p for p in P('.').glob('*') if p.suffix in ('.sh','.tcl','.py')]+list(d.glob('*')))
(d/'manifest.sha256').write_bytes(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.as_posix()+'\n' for p in files).encode())
for r in json.loads(out):print(*(r[x] for x in ('target','L','causal','K','ii','pv','req','model')))
