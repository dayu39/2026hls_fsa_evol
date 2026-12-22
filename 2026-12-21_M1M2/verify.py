from pathlib import Path
import hashlib,csv,subprocess,sys,re,json
root=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for v in ['H1','direct','M1','M2']:
 expected={f:d for d,f in (l.split(maxsplit=1) for l in (root/(v+'_design.sha256')).read_text().splitlines())}
 actual={p.relative_to(root/v).as_posix():sha(p) for d in ['include','src'] for p in (root/v/d).rglob('*') if p.is_file()}
 assert expected==actual,(v,'design hash')
 for name in ['source_check.txt','source_check_after.txt']:
  assert len((root/'evidence'/v/name).read_text().splitlines())==len(expected)
for v in ['M1','M2']:
 assert (root/(v+'_verified.patch')).read_bytes()==(root/(v+'_vs_'+('H1' if v=='M1' else 'direct')+'.patch')).read_bytes()
assert sha(root/'evidence_remote.tgz')==(root/'evidence_remote.sha256').read_text().strip()
files=['bitwise.csv','results.csv','results.json','schedule_ops.csv','evidence/source_dependence.json']
before={f:sha(root/f) for f in files}
for name in ['bitwise','dependency_model','analyze','schedule_evidence']:
 subprocess.run([sys.executable,str(root/(name+'.py'))],cwd=root,check=True)
assert before=={f:sha(root/f) for f in files}
rows=list(csv.DictReader((root/'results.csv').open(encoding='utf-8-sig')))
assert len(rows)==8
for r in rows:
 assert r['top_DSP']=='352' and r['pe_instances_worker']=='1' and r['acc_instances_worker']=='1'
 assert r['qk_achieved_ii']=='10' and r['qk_latency']=='1281'
 assert r['pe_ii']=='5' and r['pe_latency']=='9'
 assert r['pv_steps']=='384'
 assert (r['pv_achieved_ii'],r['pv_latency'])=={'H1':('10','3841'),'direct':('5','1926'),'M1':('24','9217'),'M2':('12','4621')}[r['version']]
 assert (root/r['pv_report']).exists()
for f in [root/'实验报告.md',root/'复现.md']:
 for link in re.findall(r'\]\(([^)]+)\)',f.read_text(encoding='utf8')):
  if ':' not in link:assert (root/link).exists(),link
print('PASS: four design inventories, exact original candidate patches, remote archive digest, all five regenerated results byte-identical, report links')
