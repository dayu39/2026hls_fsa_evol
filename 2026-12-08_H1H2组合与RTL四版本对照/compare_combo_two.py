"""Compare B, H2, and merged RTL on L=17 followed by L=16."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent / "evidence"
files = {
    "B": "B_two_axi_events.json",
    "H2": "H2_two_axi_events.json",
    "H1H2": "H1H2_two_axi.json",
}
traces = {name: json.loads((root / file).read_text(encoding="utf-8"))
          for name, file in files.items()}
expected = (1088, 1024)

def for_request(trace, index, key):
    first, last = trace["ap_start"][index], trace["ap_done"][index]
    return [event for event in trace[key] if first <= event["cycle"] <= last]

for name, trace in traces.items():
    assert len(trace["ap_start"]) == len(trace["ap_done"]) == 2
    for index in (0, 1):
        words = for_request(trace, index, "w")
        bursts = for_request(trace, index, "aw")
        reference_words = for_request(traces["B"], index, "w")
        reference_bursts = for_request(traces["B"], index, "aw")
        assert len(words) == expected[index]
        assert [x["data"] for x in words] == [x["data"] for x in reference_words]
        assert [(x["address"], x["len"]) for x in bursts] == [
            (x["address"], x["len"]) for x in reference_bursts]
        print(name, "request", index + 1, "start", trace["ap_start"][index],
              "done", trace["ap_done"][index], "beats", len(words),
              "bursts", len(bursts), "different_words", 0)
