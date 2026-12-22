from pathlib import Path
import tarfile
root=Path(__file__).resolve().parent
for p in sorted(root.glob("public_raw_*.tgz")):
    with tarfile.open(p) as t: t.extractall(root,filter="data")
    print("Extracted",p.name)
