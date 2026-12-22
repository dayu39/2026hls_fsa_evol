from pathlib import Path
import hashlib,datetime,csv,subprocess
root=Path(__file__).resolve().parents[1]
# Rerun matrix in a separate directory, ensuring original predictions were retained.
import importlib.util
p=root/"predictions/matrix.csv"
before=list(csv.DictReader(p.open(encoding="utf-8-sig")))
assert len(before)==12
subprocess.run(["python",str(root/"predictions/matrix.py")],check=True)
after=list(csv.DictReader(p.open(encoding="utf-8-sig")))
assert before==after
files=[]
for d in ("src","scripts","predictions","patches","taskbook"):
    files.extend(f for f in (root/d).rglob("*") if f.is_file() and f.name not in ("frozen.sha256","frozen_time.txt") and "__pycache__" not in f.parts)
files.append(root/"source_audit.json")
with (root/"predictions/frozen.sha256").open("w",encoding="utf-8",newline="\n") as out:
    for f in sorted(files):
        out.write(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(root).as_posix()}\n")
(root/"predictions/frozen_time.txt").write_text(datetime.datetime.now().astimezone().isoformat()+"\n",encoding="utf-8")
print("Frozen",len(files),"files at", (root/"predictions/frozen_time.txt").read_text())
