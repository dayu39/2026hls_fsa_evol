"""Produce a readable B-to-combination source diff."""
import difflib
from pathlib import Path

root = Path(__file__).resolve().parent
base = root.parent / "2026-12-01_H2多Tile与H1提前累加" / "B"
relative = Path("src/stream/split_d/split_d_controller.cpp")
left = (base / relative).read_text(encoding="utf-8").splitlines(keepends=True)
right = (root / "H1H2" / relative).read_text(encoding="utf-8").splitlines(keepends=True)
patch = difflib.unified_diff(left, right, fromfile="B/" + relative.as_posix(),
                             tofile="H1H2/" + relative.as_posix())
(root / "evidence" / "H1H2_vs_B.patch").write_text("".join(patch), encoding="utf-8")
