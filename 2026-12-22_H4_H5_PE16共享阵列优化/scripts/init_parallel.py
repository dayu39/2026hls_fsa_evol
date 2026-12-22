from pathlib import Path
from collections import defaultdict
import re,csv
root=Path(__file__).resolve().parents[1]
rows=[]
for p in csv.DictReader((root/"results.csv").open(encoding="utf-8-sig")):
    worker=p["worker"];d=(root/p["pv_report"]).parents[2]; parent=d/"schedule"/f"runQueryBlock_{worker}_Outline_VITIS_LOOP_117_5.sched.adb.xml"
    if not parent.exists():continue
    text=parent.read_text()
    calls=defaultdict(set)
    for m in re.finditer(r"<operation\b([^>]*)>(.*?)</operation>",text,re.S):
        a=dict(re.findall(r'(\w+)="([^"]+)"',m[1]))
        cd=re.search(r"<!\[CDATA\[\s*(.*?)\s*\]\]>",m[2],re.S)
        if not cd or a.get("st_id") not in ("2","3"):continue
        q=re.search(r"\bcall\b.*?@([^,\s]+)",cd[1])
        if q:
            module=q[1].replace(f"<{worker}>",f"_{worker}")
            calls[module].add(a["st_id"])
    rpt=d/"syn/report"/f"runQueryBlock_{worker}_Outline_VITIS_LOOP_117_5_csynth.rpt"
    instance={}
    for line in rpt.read_text().splitlines():
        c=[x.strip() for x in line.split("|")[1:-1]]
        if len(c)==9 and c[2].isdigit():instance[c[1]]=int(c[2])
    for mod,sts in sorted(calls.items()):
        if mod not in instance:continue
        rows.append(dict(id=p["id"],tag=p["tag"],worker=worker,module=mod,states=" ".join(sorted(sts)),module_latency=instance[mod],parent_report=rpt.relative_to(root).as_posix(),schedule=parent.relative_to(root).as_posix()))
with (root/"init_parallel_calls.csv").open("w",newline="",encoding="utf-8-sig") as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for p in ["H4-C","H5-E","H5-F"]:
    print(p,[(r["module"],r["module_latency"]) for r in rows if r["id"]==p and r["worker"]=="0"])