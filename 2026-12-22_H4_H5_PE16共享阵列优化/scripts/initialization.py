"""Track zero-initialization loops in the PV parent and their HLS call states."""
from pathlib import Path
from summarize_hls import loop,table_row
import csv,re,json
root=Path(__file__).resolve().parents[1]
rows=[]
for r in csv.DictReader((root/"results.csv").open(encoding="utf-8-sig")):
    worker=r["worker"];tag=r["tag"]
    d=(root/r["pv_report"]).parents[2]
    report=d/"syn/report"
    parent=d/"schedule"/f"runQueryBlock_{worker}_Outline_VITIS_LOOP_117_5.sched.adb.xml"
    calls={}
    if parent.exists():
        text=parent.read_text(encoding="utf-8",errors="replace")
        for m in re.finditer(r"<operation\b([^>]*)>(.*?)</operation>",text,re.S):
            a=dict(re.findall(r'(\w+)="([^"]+)"',m[1]))
            cd=re.search(r"<!\[CDATA\[\s*(.*?)\s*\]\]>",m[2],re.S)
            if not cd:continue
            opt=re.search(r"@runQueryBlock<"+worker+r">_Pipeline_(23|24|h3_pv_steps)\b",cd[1])
            if opt:
                calls.setdefault(opt[1],[]).append(dict(state=a.get("st_id"),lat=a.get("lat"),id=a.get("id"),stage=a.get("stage"),operation=cd[1][:160]))
    init=[]
    for label,array in [("23","pv_row_sum"),("24","pv_sum")]:
        p=report/f"runQueryBlock_{worker}_Pipeline_{label}_csynth.rpt"
        bind=d/"schedule"/f"runQueryBlock_{worker}_Pipeline_{label}.sched.adb.xml"
        text=bind.read_text(encoding="utf-8",errors="replace")
        assert f"%{array}_" in text,(tag,worker,label)
        perf=loop(p,"Loop 1")
        count=int(r["K"])*8*(16 if label=="23" else int(r["W"]))
        assert perf["steps"]==count
        init.append(dict(array=array,count=count,loop_cycles=perf["latency"],ii=perf["achieved_ii"],parent_states=" ".join(sorted({str(x["state"]) for x in calls.get(label,[])},key=lambda x:int(x) if x.isdigit() else -1)),report=p.relative_to(root).as_posix(),xml=bind.relative_to(root).as_posix()))
    pvstates=" ".join(sorted({str(x["state"]) for x in calls.get("h3_pv_steps",[])},key=lambda x:int(x) if x.isdigit() else -1))
    for x in init: rows.append(dict(id=r["id"],tag=tag,worker=worker,**x,pv_call_states=pvstates,parent_schedule=parent.relative_to(root).as_posix() if parent.exists() else "uncollected",run_static_min=r["run_static_min"],pv_cycles=r["pv_latency"]))
with (root/"initialization.csv").open("w",newline="",encoding="utf-8-sig") as f:
    wr=csv.DictWriter(f,fieldnames=rows[0].keys());wr.writeheader();wr.writerows(rows)
for r in rows:
    if r["worker"]=="0":print(r)