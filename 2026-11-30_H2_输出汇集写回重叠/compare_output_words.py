"""Compare every 64-bit output word from two fixed-input CSim dump logs."""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

pattern = re.compile(r"^\[h2-output-word\] (\d+) 0x([0-9a-fA-F]+)$")


def words(path: Path) -> list[int]:
    parsed: list[tuple[int, int]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = pattern.match(line)
        if match:
            parsed.append((int(match.group(1)), int(match.group(2), 16)))
    if [index for index, _ in parsed] != list(range(len(parsed))):
        raise SystemExit(f"Missing or reordered output index in {path}")
    return [value for _, value in parsed]


a = words(Path(sys.argv[1]))
b = words(Path(sys.argv[2]))
if len(a) != 1024 or len(b) != 1024:
    raise SystemExit(f"Expected 1024 words: baseline={len(a)}, candidate={len(b)}")
different = [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
digest = hashlib.sha256(b"".join(value.to_bytes(8, "little") for value in a)).hexdigest()
print(f"baseline_words={len(a)} candidate_words={len(b)}")
print(f"different_words={len(different)}")
print(f"baseline_output_sha256={digest}")
if different:
    print(f"first_difference={different[0]}")
    raise SystemExit(1)
print("bitwise_equal=PASS")
