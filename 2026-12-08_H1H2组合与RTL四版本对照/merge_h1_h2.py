"""Apply the H1 PV scheduling block to an unchanged H2 source copy."""
from pathlib import Path

root = Path(__file__).resolve().parent
previous = root.parent / "2026-12-01_H2多Tile与H1提前累加"
relative = Path("src/stream/split_d/split_d_controller.cpp")
baseline = (previous / "B" / relative).read_bytes()
h1 = (previous / "H1" / relative).read_bytes()
h2 = (previous / "H2" / relative).read_bytes()
destination = root / "H1H2" / relative
assert destination.read_bytes() == h2, "Combination source is not a fresh H2 copy"

start = b"            constexpr int pv_wave_operations ="
end = b"                ++pv_group_operation;"

def region(source: bytes) -> bytes:
    first = source.index(start)
    last = source.index(end, first) + len(end)
    return source[first:last]

old = region(baseline)
assert region(h2) == old, "H2 unexpectedly changed the PV scheduling block"
new = region(h1)
assert old != new
assert h2.count(old) == 1
destination.write_bytes(h2.replace(old, new, 1))
print(f"H1 PV block merged into {destination}")
