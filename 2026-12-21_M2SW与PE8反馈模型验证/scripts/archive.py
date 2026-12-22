"""Build an independently verifiable ZIP from the archived experiment."""
import hashlib
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[1]
archive = root / "完整复现包.zip"
directories = ("src", "scripts", "predictions", "patches", "evidence", "raw", "history", "figures")
excluded = {"__pycache__", "objs", ".git"}
files = [p for p in root.iterdir() if p.is_file() and p.name not in
         (archive.name, archive.name + ".sha256", "SHA256SUMS", "离线复算验收.log")]
for directory in directories:
    files.extend(p for p in (root / directory).rglob("*")
                 if p.is_file() and not excluded.intersection(p.relative_to(root).parts)
                 and p.suffix not in (".exe", ".o", ".pyc"))
files = sorted(set(files), key=lambda p:p.relative_to(root).as_posix())
lines = []
for path in files:
    with path.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    lines.append(f"{sha}  {path.relative_to(root).as_posix()}")
manifest = root / "SHA256SUMS"
manifest.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as z:
    for path in (*files, manifest):
        z.write(path, path.relative_to(root).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert len(z.namelist()) == len(files)+1
    for line in lines:
        sha, rel = line.split(maxsplit=1)
        with z.open(rel) as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == sha, rel
with archive.open("rb") as stream:
    sha = hashlib.file_digest(stream, "sha256").hexdigest()
archive.with_name(archive.name + ".sha256").write_text(sha+"  "+archive.name+"\n",encoding="utf-8")
print(f"ZIP verified: {len(files)+1} entries, {archive.stat().st_size:,} bytes, SHA256 {sha}")
