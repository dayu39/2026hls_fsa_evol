"""Change only the archived testbench case in the generated C wrappers."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
causal = {"0": "false", "1": "true"}[sys.argv[2]]
for phase in ("wrapc", "wrapc_pc"):
    path = root / phase / "test_fsa_stream_split_d.cpp_pre.cpp.tb.cpp"
    original = path.read_bytes()
    old = (b'"rtl-tile", (unsigned)17, false, 20261129,\n'
           b'        1 ? InputPattern::RescaleSecondTile : InputPattern::Random')
    new = f'"rtl-tile", 33U, {causal}, 20261129,\n        InputPattern::Random'.encode()
    assert original.count(old) == 1, str(path)
    path.write_bytes(original.replace(old, new))
