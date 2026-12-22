"""Compare actual packed input and output words, per test and per simulator."""
from pathlib import Path
import csv, re, hashlib
root=Path(__file__).resolve().parents[1]
matrix=list(csv.DictReader((root/"predictions/matrix.csv").open(encoding="utf-8-sig")))
cases=[(16,0),(17,0),(33,0),(33,1),(32,0)]

def parse(s,length,causal,path):
    assert "[rtl-timeline-result] PASS" in s and "[mm-check] status=0 guard=16 PASS" in s, path
    m=re.search(r"\[rtl-timeline-input\] L=(\d+) causal=(\d) seed=(\d+) hash=(0x[0-9a-f]+)",s)
    assert m and (int(m[1]),int(m[2]),m[3])==(length,causal,"20261129"),path
    outputs=re.findall(r"^\[mm-word\] (\d+) ([0-9a-f]+)$",s,re.M)
    inputs=re.findall(r"^\[mm-input\] (\d+) (\d+) ([0-9a-f]+)$",s,re.M)
    assert [int(x[0]) for x in outputs]==list(range(length*64)),path
    assert [(int(i),int(w)) for i,w,h in inputs]==[(i,w) for i in range(3) for w in range(length*32)],path
    def packed(xs):return b"".join(int(x[-1],16).to_bytes(8,"little") for x in xs)
    ib,ob=packed(inputs),packed(outputs)
    def fnv(bs):
        h=14695981039346656037
        for b in bs:h=((h^b)*1099511628211)&0xffffffffffffffff
        return hex(h)
    assert fnv(ib)==m[4],path
    oh=re.search(r"\[rtl-timeline-output\] words=(\d+) hash=(0x[0-9a-f]+)",s)
    assert oh and int(oh[1])==length*64 and fnv(ob)==oh[2],path
    gap=re.search(r"\[rescale-probe\] omitted-alpha gap=(\S+)",s)
    if length==17:assert gap and float(gap[1])>0,path
    return ib,ob,dict(input_fnv=m[4],output_fnv=oh[2],input_sha256=hashlib.sha256(ib).hexdigest(),output_sha256=hashlib.sha256(ob).hexdigest(),rescale_gap=gap[1] if gap else "",status_guard_reference="PASS")

def attempt(tag):
    d=root/"evidence"/tag
    for p in sorted(d.glob("attempt*"),reverse=True):
        if (p/"outer.exit").exists() and (p/"outer.exit").read_text().strip()=="0":return p
    return d/"attempt1"

def get_case(d, engine,length,causal):
    phase=("fixed" if engine=="g++" else "synth") if length==16 else "multi"
    p=d/(phase+".log")
    assert (d/(phase+".exit")).read_text().strip()=="0",p
    log=p.read_text(encoding="utf-8",errors="replace")
    if length!=16:
        parts=re.split(r"(?=^\[matrix-case\] L=\d+ causal=\d)",log,flags=re.M)
        log,=[part for part in parts if part.startswith(f"[matrix-case] L={length} causal={causal}\n")]
    return p,parse(log,length,causal,p)

rows=[]
for engine in ("g++","Vitis"):
    for length,causal in cases:
        base=None
        for config in matrix:
            tag=f'i{config["I_target"]}_k{config["K"]}_w{config["W"]}'
            d=root/"evidence"/("local_"+tag) if engine=="g++" else attempt(tag)
            common=dict(engine=engine,id=config["id"],tag=tag,L=length,causal=causal,words=length*64)
            try:
                p,(ib,ob,info)=get_case(d,engine,length,causal)
                if config["id"]=="H3": base=ib,ob
                assert base is not None,"H3 reference missing"
                assert ib==base[0],"input differs"
                first=next((x for x in range(length*64) if ob[8*x:8*x+8]!=base[1][8*x:8*x+8]),None)
                assert first is None,f"first output mismatch word {first}, query {first//64}, feature {2*(first%64)}"
                rows.append(dict(**common,bitwise="PASS",**info,evidence=p.relative_to(root).as_posix(),error=""))
            except Exception as e:
                rows.append(dict(**common,bitwise="FAIL_OR_MISSING",error=str(e)))
    # H3 causal/noncausal inputs must be identical, so all passing points match.
    r=[x for x in rows if x["engine"]==engine and x["L"]==33 and x["id"]=="H3" and x["bitwise"]=="PASS"]
    if len(r)==2:assert r[0]["input_sha256"]==r[1]["input_sha256"]
keys=list(dict.fromkeys(k for r in rows for k in r))
with (root/"bitwise.csv").open("w",encoding="utf-8-sig",newline="") as f:
    writer=csv.DictWriter(f,fieldnames=keys);writer.writeheader();writer.writerows(rows)
print("bitwise",sum(r["bitwise"]=="PASS" for r in rows),"/",len(rows))
