"""Check all directed L=17 RTL AXI output words against original B."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent / "evidence"
names = ("B_L17_RTL", "H1_L17_RTL", "H1H2_L17_RTL")
traces = {name: json.loads((root / (name + "_axi.json")).read_text(encoding="utf-8"))
          for name in names}
reference = traces[names[0]]
for name, trace in traces.items():
    assert len(trace["w"]) == 1088
    assert sum(event["last"] for event in trace["w"]) == 17
    mismatch = [i for i, (a, b) in enumerate(zip(reference["w"], trace["w"]))
                if a["data"] != b["data"]]
    assert not mismatch, f"{name}: first mismatch {mismatch[:1]}"
    assert [(x["address"], x["len"]) for x in trace["aw"]] == [
        (x["address"], x["len"]) for x in reference["aw"]]
    print(name, "ap_done", trace["ap_done"][-1], "W", len(trace["w"]),
          "bursts", len(trace["aw"]), "different_words", len(mismatch))
