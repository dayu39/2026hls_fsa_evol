"""Verify frozen inputs, original result evidence, and derived acceptance tables."""
import csv
import hashlib
import json
from pathlib import Path
from collections import Counter

root = Path(__file__).resolve().parents[1]

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def check_manifest(path, base):
    entries = path.read_text(encoding="utf-8-sig").splitlines()
    for entry in entries:
        expected, relative = entry.split(maxsplit=1)
        assert digest(base / relative) == expected, (path, relative)
    return len(entries)

def rows(name):
    with (root / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

versions = {
    "M2_SW": (16, 384, 5, 1926, 128, 1),
    "H1_PE8": (8, 256, 10, 2561, 28, 1),
    "H3_PE8": (8, 256, 5, 1286, 56, 1),
    "M1_PE8": (8, 256, 10, 2561, 32, 7),
    "M2_PE8": (8, 256, 5, 1286, 64, 7),
    "M2_SW_PE8": (8, 256, 5, 1286, 64, 1),
}
count = check_manifest(root / "predictions/prediction.sha256", root)
assert check_manifest(root / "evidence/frozen_seal.sha256", root) == 1
assert "2026-12-21T23:24:36" in (root / "evidence/frozen_time.txt").read_text()
assert "2026-12-22T00:07:42" in (root / "evidence/batch.end").read_text()
for name in ("evidence_remote", "evidence_pe8"):
    assert digest(root / (name + ".tgz")) == (root / (name + ".sha256")).read_text().split()[0]
print("Frozen input files:", count, "and both remote archives verified.")
for version in versions:
    design = root / (version + "_design.sha256")
    assert check_manifest(design, root / "src" / version) == 89
    for phase in ("outer", "directed", "regression", "synth"):
        assert (root / "evidence" / version / (phase + ".exit")).read_text().strip() == "0"
    for phase in ("outer", "directed", "regression", "random"):
        assert (root / "evidence" / ("local_" + version) / (phase + ".exit")).read_text().strip() == "0"
for name in ("batch", "local_batch"):
    assert (root / "evidence" / (name + ".exit")).read_text().strip() == "0"
results = rows("results.csv")
assert len(results) == 12
ports = rows("ports.csv")
for version, (dim, steps, ii, cycles, slots, writes) in versions.items():
    for worker in ("0", "1"):
        design, = [r for r in results if r["version"] == version and r["worker"] == worker]
        for key, expected in dict(PE_DIM=dim, pv_steps=steps, pv_achieved_ii=ii,
                                   pv_latency=cycles, pv_iteration_latency=12,
                                   qk_steps=128, qk_achieved_ii=10, qk_latency=1281,
                                   pe_latency=9, pe_ii=5, acc_latency=7, acc_ii=1,
                                   pe_instances_worker=1, acc_instances_worker=1,
                                   pv_feature_updates_source=128,
                                   pv_pe_calls_source=16*(dim+7),
                                   top_DSP=352 if dim==16 else 112,
                                   top_BRAM_18K=8, top_URAM=0).items():
            assert int(design[key]) == expected, (version, worker, key)
        assert float(design["hls_clock_ns"]) == 7.3
        assert all(design[key].endswith("PASS") for key in
                   ("local_cpp", "csim", "fixed_csim", "directed_csim", "bitwise"))
        assert (root / design["pv_report"]).is_file()
        subset = [p for p in ports if p["version"] == version and p["worker"] == worker]
        assert len(subset) == slots, (version, worker, len(subset))
        assert all(p["feedback_state_span"] == "10" and p["last_write_state"] == "13"
                   and int(p["write_operation_count"]) == writes for p in subset)
        assert all(p["register_binding"] != "unknown" for p in subset)
    print(version, "verified both workers, source manifests, and run exits")
for version, short, long in (("M1", 56, 8), ("M2", 112, 16)):
    for worker in ("0", "1"):
        subset = [p for p in ports if p["version"] == version and p["worker"] == worker]
        assert Counter(p["last_write_state"] for p in subset) == {"15": short, "27": long}
        assert all(p["rtl_mux_input"] == "7" for p in subset if p["last_write_state"] == "27")
        assert all(p["last_write_state"] == "27" for p in subset if p["raw_violation"] == "YES")
bitwise = rows("bitwise.csv")
assert len(bitwise) == 28
assert all(p["bitwise"] == "PASS" and p["status_guard_reference"] == "PASS"
           and int(p["words"]) == 64 * int(p["L"]) for p in bitwise)
for engine in ("g++", "Vitis"):
    for length in (8, 9, 16, 17):
        subset = [p for p in bitwise if p["engine"] == engine and int(p["L"]) == length]
        assert len(subset) == (5 if length < 16 else 2)
        assert len({p["input_sha256"] for p in subset}) == len({p["output_sha256"] for p in subset}) == 1
        assert all((root / p["evidence"]).is_file() for p in subset)
assert len(list((root / "figures").glob("figure*"))) == 12
print("28 bitwise rows, historical port distributions and all 12 figures verified.")
print("PASS")
