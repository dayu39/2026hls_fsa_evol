"""Retarget a private generated CoSim C wrapper, leaving the RTL snapshot fixed."""
from pathlib import Path
import re,sys
sim=Path(sys.argv[1]); length=int(sys.argv[2]); causal=int(sys.argv[3])
pattern="InputPattern::RescaleSecondTile" if length==17 else "InputPattern::Random"
entry=re.compile(rb'"rtl-tile",\s*\(unsigned\)16,\s*\(?0\s*!=\s*0\)?,\s*20261129,\s*0\s*\?\s*InputPattern::RescaleSecondTile\s*:\s*InputPattern::Random')
for phase in ("wrapc","wrapc_pc"):
    p=sim/phase/"test_fsa_stream_split_d.cpp_pre.cpp.tb.cpp"
    data=p.read_bytes()
    new,n=entry.subn(f'"rtl-tile", {length}U, {"true" if causal else "false"}, 20261129, {pattern}'.encode(),data)
    if n!=1:raise RuntimeError(f"Expected exactly one fixed test entry in {p}, found {n}; inspect preprocessed wrapper")
    p.write_bytes(new)
