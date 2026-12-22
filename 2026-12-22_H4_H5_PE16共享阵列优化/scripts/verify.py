"""Verify source freeze, original artifacts, and the 12-point acceptance matrix."""
import csv,hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def check_manifest(path,base):
    lines=path.read_text(encoding="utf-8-sig").splitlines()
    for line in lines:
        expected,name=line.split(maxsplit=1)
        assert digest(base/name)==expected,(path,name)
    return len(lines)
def read(p):return list(csv.DictReader((root/p).open(encoding="utf-8-sig")))
frozen=check_manifest(root/"predictions/frozen.sha256",root)
assert check_manifest(root/"evidence/frozen_seal.sha256",root)==1
print("Verified frozen input",frozen)
matrix=read("predictions/matrix.csv")
results=read("results.csv")
compare=read("comparison.csv")
bits=read("bitwise.csv")
assert len(matrix)==len(compare)==12 and len(results)==24 and len(bits)==120
assert all(x["bitwise"]=="PASS" for x in bits)
assert all(x["status"]=="measured" for x in compare)
audit=json.loads((root/"source_audit.json").read_text(encoding="utf-8"))
for p in matrix:
    tag=f'i{p["I_target"]}_k{p["K"]}_w{p["W"]}'
    assert check_manifest(root/"predictions"/(tag+"_design.sha256"),root/"src"/tag)==89
    d=root/"evidence"/tag
    attempts=[x for x in sorted(d.glob("attempt*")) if (x/"outer.exit").exists() and (x/"outer.exit").read_text().strip()=="0"]
    assert attempts,tag
    latest=attempts[-1]
    for ph in ("outer","regression","multi","synth"):
        assert (latest/(ph+".exit")).read_text().strip()=="0",(tag,ph)
    local=root/"evidence"/("local_"+tag)
    for ph in ("outer","regression","fixed","multi"):
        assert (local/(ph+".exit")).read_text().strip()=="0",(tag,ph)
    assert "[math-summary] 22/22" in (latest/"regression.log").read_text(errors="replace")
    assert "[math-summary] 22/22" in (local/"regression.log").read_text(errors="replace")
    for ph in ("regression","multi","synth"):
        txt=(latest/(ph+".log")).read_text(errors="replace")
        assert "CSim done with 0 errors" in txt and "COSIM=0 EXPORT_IP=0" in txt
        assert f'-DFSA_SPLIT_D_PE_ARRAY_II={p["I_target"]} -DFSA_PV_K={p["K"]} -DFSA_PV_W={p["W"]}' in txt
    for worker in ("0","1"):
        r,=[x for x in results if x["tag"]==tag and x["worker"]==worker]
        assert r["function"]=="PASS" and r["pv_steps"]==p["N_steps"]
        assert r["pv_calls_source"]==p["valid_PE_calls"] and r["feature_updates_source"]=="128"
        assert r["pe_instances_worker"]==r["acc_instances_worker"]=="1"
        assert r["qk_steps"]=="128" and r["feedback_span"]
        assert (root/r["schedule_file"]).exists()
    print("PASS",tag)
for engine in ("g++","Vitis"):
    for length,causal in ((16,0),(17,0),(33,0),(33,1),(32,0)):
        subset=[r for r in bits if r["engine"]==engine and int(r["L"])==length and int(r["causal"])==causal]
        assert len(subset)==12
        assert len({r["input_sha256"] for r in subset})==len({r["output_sha256"] for r in subset})==1
        assert all(int(r["words"])==length*64 and r["status_guard_reference"]=="PASS" for r in subset)
for p in (root/"history").glob("PE16_L*_comparison.json"):
    stem=p.stem.split("_")
    length=int(stem[1][1:]);causal=int(stem[2][1:])
    hist=json.loads(p.read_text(encoding="utf-8"))["direct"]
    row,=[r for r in bits if r["id"]=="H3" and r["engine"]=="Vitis" and int(r["L"])==length and int(r["causal"])==causal]
    assert row["input_fnv"]==hist["input_fnv"] and row["output_fnv"]==hist["output_fnv"]
assert len(list((root/"figures").glob("figure*")))==9
for p in root.glob("*.tgz.sha256"):
    assert digest(root/p.name.removesuffix(".sha256"))==p.read_text().split()[0],p
print("PASS: 12 designs, 24 worker reports, 120 bitwise records, frozen hashes and 9 figures")
