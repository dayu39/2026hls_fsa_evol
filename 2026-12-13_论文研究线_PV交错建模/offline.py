"""Run in a clean local copy. No network, FPGA tools or external project required."""
import sys,subprocess,hashlib,json,tarfile
from pathlib import Path as P
def run(script,*args):
 subprocess.run([sys.executable,script+'.py',*args],check=True)
if '--extract' in sys.argv:
 for a in sorted(P('.').glob('raw_*.tgz')):
  print('extracting',a)
  with tarfile.open(a) as f:f.extractall(filter='data')
run('history')
for p in sorted(P('evidence').glob('batch_*')):
 assert (p/'status').read_text().strip()=='0',p
assert len(list(P('evidence').glob('i5k?-r*-d*/regression.log')))==8
for i in [5,2,10,3]:
 run('audit_final',*[f'i{i}k{k}' for k in (1,2,3,4)])
for c in (0,1):
 run('audit_final',*[f'i3k{k},17,{c}' for k in range(1,5) if P(f'evidence/i3k{k}_L17_c{c}').exists()])
run('check_release','A','B','C')
run('score','A','B','C')
run('details')
run('figures')
print('PASS offline')
