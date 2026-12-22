from pathlib import Path
import hashlib
root=Path(__file__).resolve().parent
for line in (root/"PUBLIC_SHA256SUMS").read_text(encoding="utf-8").splitlines():
    h,p=line.split("  ",1)
    with (root/p).open("rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==h,p
print("Public release checksums PASS")
