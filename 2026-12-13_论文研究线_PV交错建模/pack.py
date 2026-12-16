from pathlib import Path as P
import shutil,sys,hashlib,zipfile
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
root=P('.')
out=P('offline_check')
files=sorted([p for p in root.iterdir() if p.is_file() and (p.suffix in {'.py','.sh','.json','.tcl','.patch','.md'} or p.name.startswith('raw_') or p.name in {'C_lock.sha256','C_locked.txt','environment.txt'})]+[p for d in ('src','predictions','evidence/history') for p in P(d).rglob('*') if p.is_file()])
if sys.argv[1]=='stage':
 out.mkdir()
 for f in files:
  p=out/f
  p.parent.mkdir(exist_ok=True,parents=True)
  shutil.copyfile(f,p)
else:
 matched=[]
 for f in [*P('.').glob('*.csv'),*P('figures').glob('*')]:
  assert sha(f)==sha(out/f),f
  matched.append(f)
 assert 'PASS offline' in P('offline_check.log').read_text(encoding='utf8')
 files+=matched+[P('offline_check.log')]
 files+=sorted(p for p in P('evidence').glob('*/*') if p.name in ['hw.json','events.json','axi_words.hex','software_reference.hex'])
 manifest=P('SHA256SUMS')
 manifest.write_bytes(''.join(sha(p)+'  '+p.as_posix()+'\n' for p in sorted(set(files))).encode())
 archive=P('FSA_PE8_PV_20261213.zip')
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
  for f in sorted(set(files+[manifest])):z.write(f,f.as_posix())
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None
  for line in manifest.read_text(encoding='utf-8').splitlines():
   checksum,name=line.split('  ',1)
   assert hashlib.sha256(z.read(name)).hexdigest()==checksum
 print(len(matched),'tables and figures reproduced byte for byte',len(files),'files',archive.stat().st_size)
 P(archive.name+'.sha256').write_bytes((sha(archive)+'  '+archive.name+'\n').encode())
 print(sha(archive))
