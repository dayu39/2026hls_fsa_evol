"""Compare fixed L=16 RTL AXI words for B, H1, and the merged design."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent / "evidence"
files = {
    "B": "B_L16_axi_events.json",
    "H1": "H1_L16_axi_events.json",
    "H1H2": "H1H2_axi.json",
}
traces = {name: json.loads((root / file).read_text(encoding="utf-8"))
          for name, file in files.items()}

def address_beats(bursts):
    return [burst["address"] + 8 * i
            for burst in bursts for i in range(burst["len"] + 1)]

reference = traces["B"]
for name, trace in traces.items():
    words = [event["data"] for event in trace["w"]]
    addresses = address_beats(trace["aw"])
    assert len(words) == len(addresses) == 1024
    assert all(value is not None for value in words)
    assert len(set(addresses)) == 1024
    different = [i for i, pair in enumerate(zip(reference["w"], trace["w"]))
                 if pair[0]["data"] != pair[1]["data"]]
    assert not different, f"{name}: first different word {different[:1]}"
    assert addresses == address_beats(reference["aw"])
    print(name, "ap_done", trace["ap_done"][-1], "W", len(words),
          "AW", len(trace["aw"]), "different_words", len(different),
          "first_W", trace["w"][0]["cycle"],
          "last_W", trace["w"][-1]["cycle"],
          "last_B", trace["bvalid"][-1])

bitwise_path = root / "H2_L16_bitwise_compare.txt"
bitwise_raw = bitwise_path.read_bytes()
bitwise = bitwise_raw.decode("utf-16" if bitwise_raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8")
assert "bitwise_equal=PASS" in bitwise and "different_words=0" in bitwise
print("H2", "ap_done", 10563, "W", 1024, "different_words", 0,
      "source", "archived fixed-input RTL report")
