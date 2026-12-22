"""Phase 9 waveform extraction for arbitrary matrix K/W; verify actual AXI words."""
from pathlib import Path
import sys,re,json,csv
from collections import Counter
from rtl_events_base import read_vcd,check_axi,histogram
out=Path(sys.argv[1])
tag=sys.argv[2]
length=int(sys.argv[3]);causal=int(sys.argv[4])
i,k,w=map(int,re.fullmatch(r"i(\d+)_k(\d+)_w(\d+)",tag).groups())
g=128//w; waves=16+w-1
transaction,stages,names=read_vcd(out/"trace.vcd")
axi,words=check_axi(transaction,length)
top_start=transaction["start"][0]
post=(out/"post.log").read_text(encoding="utf-8",errors="replace")
pre=(out/"pre.log").read_text(encoding="utf-8",errors="replace")
assert "[rtl-timeline-result] PASS" in post and "[mm-check] status=0 guard=16 PASS" in post
expected=[int(h,16) for _,h in re.findall(r"^\[mm-word\] (\d+) ([0-9a-f]+)$",post,re.M)]
assert expected==words
inputs=lambda log:re.findall(r"^\[mm-input\] (\d+) (\d+) ([0-9a-f]+)$",log,re.M)
assert inputs(pre)==inputs(post)
assert len(inputs(pre))==length*32*3
tiles=(length+15)//16
pairs=tiles*(tiles+1)//2 if causal else tiles*tiles
workers={}
for worker,phases in stages.items():
    workers[worker]={}
    for phase,events in phases.items():
        assert len(events["start"])==len(events["done"])==pairs
        rows=[]
        for start,done in zip(events["start"],events["done"]):
            row=dict(start=start-top_start,done=done-top_start,duration=done-start)
            if phase=="pv":
                accepts=[x for x in events["pe_handshake"] if start<=x<=done]
                updates=[events["output_address"][j] for j,x in enumerate(events["output_update"]) if start<=x<=done]
                assert len(accepts)==g*waves
                expected_addresses=[group*w+feature for first in range(0,g,k) for feature in range(w) for group in range(first,min(first+k,g))]
                assert updates==expected_addresses,(worker,updates,expected_addresses)
                # Actual handshake spacing, grouped by the expected legal bank/wave order.
                # Raw captured bank signals are retained for independent RTL gate inspection.
                by_bank=[]
                batch_start=0
                for first in range(0,g,k):
                    active=min(k,g-first)
                    batch=accepts[batch_start:batch_start+active*waves]
                    by_bank.extend(histogram(batch[bank::active]) for bank in range(active))
                    batch_start+=active*waves
                row.update(pe_accepts=[x-top_start for x in accepts],valid_pe_count=len(accepts),output_addresses=updates,all_accept_intervals=histogram(accepts),expected_same_bank_intervals=by_bank)
            rows.append(row)
        workers[worker][phase]=rows
result=dict(tag=tag,L=length,causal=causal,K=k,W=w,**axi,workers=workers,signal_map={str(key):v for key,v in names.items()},status_reference_guard="PASS")
(out/"events.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
(out/"axi_words.hex").write_text("".join(f"{x:016x}\n" for x in words),encoding="ascii")
print("PASS",tag,length,causal,axi["ap_done"],axi["beats"])
