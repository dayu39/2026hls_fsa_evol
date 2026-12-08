"""Verify all RTL test copies use the exact same combination design sources."""
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parent
variants = [root / name for name in ("H1H2", "H1H2_two", "H1H2_L17_RTL")]
files = sorted(p.relative_to(variants[0]) for folder in ("src", "include")
               for p in (variants[0] / folder).rglob("*") if p.is_file())
lines = []
for relative in files:
    hashes = [hashlib.sha256((base / relative).read_bytes()).hexdigest() for base in variants]
    assert len(set(hashes)) == 1, f"Design source differs: {relative}"
    lines.append(f"{hashes[0]}  {relative.as_posix()}")
(root / "evidence" / "design_sha256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Identical combination design sources: {len(files)} files across three variants")
