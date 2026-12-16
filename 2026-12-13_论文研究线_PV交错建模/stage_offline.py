from pathlib import Path as P
import subprocess,sys
p=P("offline.py")
p.write_bytes(p.read_bytes().replace(b'audit_v2',b'audit_final'))
p=P('details.py')
p.write_bytes(p.read_bytes().replace(b"-int(row['err_N'])*0",b''))
subprocess.run([sys.executable,'details.py'],check=True)
subprocess.run([sys.executable,'pack.py','stage'],check=True)
with open('offline_check.log','wb') as f:
 subprocess.run([sys.executable,'-u','offline.py','--extract'],cwd='offline_check',stdout=f,stderr=subprocess.STDOUT,check=True)
