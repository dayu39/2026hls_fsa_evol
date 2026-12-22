"""Archive the actual evidence and immutable input set; verify every ZIP entry."""
from pathlib import Path
import hashlib,zipfile
root=Path(__file__).resolve().parents[1]
out=root/"完整复现包.zip"
roots=("src","scripts","predictions","patches","taskbook","history","evidence","figures")
excluded={"__pycache__","objs",".git"}
files=[p for p in root.iterdir() if p.is_file() and p.name not in
       (out.name,out.name+".sha256","SHA256SUMS","离线复算验收.log")]
for name in roots:
    files.extend(p for p in (root/name).rglob("*") if p.is_file()
                 and not excluded.intersection(p.relative_to(root).parts)
                 and p.suffix not in (".exe",".o",".pyc"))
files=sorted(set(files),key=lambda p:p.relative_to(root).as_posix())
lines=[]
for p in files:
    with p.open("rb") as stream:sha=hashlib.file_digest(stream,"sha256").hexdigest()
    lines.append(f"{sha}  {p.relative_to(root).as_posix()}")
manifest=root/"SHA256SUMS"
manifest.write_bytes(("\n".join(lines)+"\n").encode("utf-8"))
with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for p in (*files,manifest):z.write(p,p.relative_to(root).as_posix())
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    assert len(z.namelist())==len(files)+1
    for row in lines:
        expected,name=row.split(maxsplit=1)
        with z.open(name) as stream:assert hashlib.file_digest(stream,"sha256").hexdigest()==expected,name
with out.open("rb") as stream:sha=hashlib.file_digest(stream,"sha256").hexdigest()
out.with_name(out.name+".sha256").write_text(sha+"  "+out.name+"\n",encoding="utf-8")
print(f"ZIP verified: {len(files)+1} entries, {out.stat().st_size:,} bytes, SHA256 {sha}")
