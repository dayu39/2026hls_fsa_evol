"""Wait for remote collection, retrieve verified raw evidence and run offline analysis."""
from pathlib import Path
import time,subprocess,hashlib,tarfile,sys,datetime
root=Path(__file__).resolve().parents[1]
alias="YOUR_SSH_ALIAS"
remote="FSA_H4_H5_20261222"
opts=["-o","BatchMode=yes","-o","ConnectTimeout=15","-o","ClearAllForwardings=yes"]
def call(args,timeout):
    return subprocess.run(args,cwd=root,timeout=timeout,capture_output=True,text=True,errors="replace")
def log(*args):
    print(datetime.datetime.now().isoformat(timespec="seconds"),*args,flush=True)
while True:
    try:
        result=call(["ssh",*opts,alias,f"cd {remote} && test -s collection_end.txt && cat evidence/batch.exit && cat evidence_remote.sha256"],45)
        if result.returncode==0:
            lines=result.stdout.strip().splitlines()
            code=lines[0]; expected=lines[1].split()[0]
            assert len(expected)==64
            log("remote batch exit",code,"archive SHA",expected)
            break
        if result.stderr:log("Remote status:",result.stderr.strip()[-400:])
    except subprocess.TimeoutExpired:
        log("SSH status timed out; will retry")
    time.sleep(60)
name="evidence_remote.tgz"
while True:
    partial=root/(name+".partial")
    try:
        r=call(["scp",*opts,f"{alias}:{remote}/{name}",str(partial)],1800)
        if r.returncode!=0:raise RuntimeError(r.stderr)
        with partial.open("rb") as f:actual=hashlib.file_digest(f,"sha256").hexdigest()
        if actual!=expected:raise RuntimeError("archive checksum mismatch")
        partial.replace(root/name)
        (root/(name+".sha256")).write_text(expected+"  "+name+"\n",encoding="utf-8")
        break
    except (subprocess.TimeoutExpired,RuntimeError,OSError) as e:
        log("Fetch failed, retry:",e)
        time.sleep(60)
log("Verified remote archive",name)
with tarfile.open(root/name) as t:t.extractall(root,filter="data")
for script in ("bitwise","dependency_model","analyze","compare","figures","verify"):
    log("Recompute",script)
    p=subprocess.run([sys.executable,str(root/"scripts"/(script+".py"))],cwd=root)
    if p.returncode:
        log("Analysis failed",script,p.returncode)
        raise SystemExit(p.returncode)
log("All analyses verified")
