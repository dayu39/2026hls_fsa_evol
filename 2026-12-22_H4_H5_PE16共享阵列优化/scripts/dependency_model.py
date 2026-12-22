"""Reproduce exact PV control, read/write provenance, and boundary counts."""
from pathlib import Path
import csv,json
from collections import Counter
root=Path(__file__).resolve().parents[1]
results=[]
for r in csv.DictReader((root/"predictions/matrix.csv").open(encoding="utf-8-sig")):
    k,w,n=map(int,(r["K"],r["W"],r["N_steps"]))
    partial,completed={},{}
    updates=Counter()
    wave_slots=0
    empty=0
    raw=[]
    batch=s=0
    for op in range(n):
        bank=op%k
        group=batch*k+bank
        base=group*w
        active=min(w,max(0,128-base))
        if not active: empty+=1
        ctx=s-16
        if 0<=ctx<active:
            assert completed[bank,ctx][0]==base+ctx
            raw.append(op-completed[bank,ctx][1])
            updates[base+ctx]+=1
        if active and s<16+w-1:
            wave_slots+=1
            writes={}
            for row in range(16):
                context=s-row
                if 0<=context<active:
                    feature=base+context
                    if row:
                        assert partial[bank,row][:2]==(feature,row-1)
                        raw.append(op-partial[bank,row][2])
                    if row<15: writes[bank,row+1]=(feature,row,op)
                    else: completed[bank,context]=(feature,op)
            partial.update(writes)
        if bank==k-1:
            s+=1
            if s==16+w: s=0; batch+=1
    assert len(updates)==128 and all(v==1 for v in updates.values())
    assert set(raw)=={k} and len(raw)==16*128
    assert wave_slots==int(r["valid_PE_calls"])
    assert empty==int(r["padded_groups"])*(16+w)
    results.append(dict(id=r["id"],tag=f'i{r["I_target"]}_k{k}_w{w}',steps=n,valid_PE_calls=wave_slots,updates=len(updates),RAW_distance=k,RAW_per_column=len(raw),empty_steps=empty,boundaries=[x for x in range(128) if x%w in (0,w-1)],final_feature=127))
(root/"evidence/source_dependence.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
for r in results:print(r)
