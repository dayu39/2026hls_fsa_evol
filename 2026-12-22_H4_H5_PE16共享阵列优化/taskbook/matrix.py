"""Generate a PE16 planning table. Only H3 is historical. No synthesis is run."""
from pathlib import Path
import csv
from math import ceil
cases = [
    ('H3',5,2,8), ('H4-A',2,2,8), ('H4-B',2,3,8), ('H4-C',2,4,8),
    ('H4-D',1,4,8), ('H5-A',5,2,16), ('H5-B',5,2,32), ('H5-C',5,2,64),
    ('H5-D',2,4,16), ('H5-E',2,4,32), ('H5-F',2,2,32), ('H5-G',2,2,64)
]
R,D = 16,128
def count(k,w):
    assert D%w==0
    g=D//w
    assert k<=g
    slots=ceil(g/k)*k
    steps=slots*(R+w)
    issues=g*(R+w-1)
    # Check all actual wave coordinates, including padded banks and cleanup.
    counts=[0]*D
    calls=updates=ops=0
    for step in range(steps):
        bank=step%k
        local=step//k
        batch,s=divmod(local,R+w)
        base=(batch*k+bank)*w
        if base>=D:continue
        if R<=s<R+w:
            updates+=1
        if s<R+w-1:
            calls+=1
            for r in range(R):
                c=s-r
                if 0<=c<w:
                    assert counts[base+c]==r
                    counts[base+c]+=1
                    ops+=1
    assert counts==[R]*D and (calls,updates,ops)==(issues,D,R*D)
    return g,slots,steps,issues
rows=[]
for tag,i,k,w in cases:
    g,slots,n,a=count(k,w)
    # Assumptions: same PE behavior as the PE8 reference when i=2.
    f={5:10,2:6}.get(i)
    lb=max(i,ceil(f/k)) if f else None
    ii={(5,2):5,(2,2):4,(2,3):2,(2,4):2}.get((i,k))
    c={(5,2):11,(2,2):8,(2,3):10,(2,4):8}.get((i,k))
    rows.append(dict(id=tag,PE_DIM=R,HEAD_DIM=D,I_target=i,K=k,W=w,G=g,padded_groups=slots-g,
        N_steps=n,valid_PE_calls=a,feature_updates=D,active_row_fraction=round(D/a,6),
        useful_row_fraction_per_control_step=round(D/n,6),F_assumed=f,II_lower_if_assumptions_hold=lb,
        II_hypothesis=ii,C_hypothesis_HLS=c,PV_cycles_hypothesis_HLS=(n-1)*ii+c if ii else None,
        status='historical' if tag=='H3' else ('exploratory' if i==1 else 'conditional_prediction')))
with Path(__file__).with_name('matrix.csv').open('w',encoding='utf-8-sig',newline='') as outf:
    writer=csv.DictWriter(outf,fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
