from pathlib import Path
from summarize_hls import extract
p=Path(__file__).resolve().parents[1]/"evidence"/"i5_k2_w8"
r=extract(p,"attempt1")
print(r)
assert r["actual_pe_instances_count"]==2 and r["actual_accumulator_instances_count"]==2
for w in ("0","1"):
    d=r["workers"][w]
    assert d["pv"]["steps"]==384 and d["pv"]["achieved_ii"]==5 and d["pv"]["latency"]==1926
    assert d["qk"]["achieved_ii"]==10 and d["qk"]["latency"]==1281
    assert d["shared_pe"]=={"latency":9,"ii":5}
print("H3 repeat matches historical PV/QK and PE scheduling.")
