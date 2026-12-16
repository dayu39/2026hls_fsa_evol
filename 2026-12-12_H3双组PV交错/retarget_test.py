"""Retarget just the test case in a private C wrapper copy; keep compiled RTL fixed."""
from pathlib import Path
import re
import sys

sim = Path(sys.argv[1])
length = int(sys.argv[2])
causal = {"0": "false", "1": "true"}[sys.argv[3]]
pattern = ("InputPattern::RescaleSecondTile" if length == 17 else "InputPattern::Random")
entry = re.compile(rb'"rtl-tile", \(unsigned\)(?:8|16|17), false, 20261129,\s+[01] \? InputPattern::RescaleSecondTile : InputPattern::Random')
reference = re.compile(rb"(const std::vector<std::vector<double>> expected\s*=\s*reference\(q, k, v, causal\);)")
print_reference = b"""
        for (unsigned row = 0; row < expected.size(); ++row) {
            std::cout << "[h3-reference] query=" << row << std::hexfloat;
            for (const double value : expected[row]) {
                std::cout << ' ' << value;
            }
            std::cout << std::defaultfloat << '\\n';
        }
"""
for phase in ("wrapc", "wrapc_pc"):
    path = sim / phase / "test_fsa_stream_split_d.cpp_pre.cpp.tb.cpp"
    old = path.read_bytes()
    new = f'"rtl-tile", {length}U, {causal}, 20261129,\n        {pattern}'.encode()
    updated, count = entry.subn(new, old)
    assert count == 1, str(path)
    updated, count = reference.subn(lambda match: match[0] + print_reference, updated)
    assert count == 1, str(path)
    path.write_bytes(updated)
