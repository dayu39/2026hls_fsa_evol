"""Post-hoc explanatory model of HLS static run minimum, separate from frozen PV predictions."""
from pathlib import Path
import csv
root=Path(__file__).resolve().parents[1]
results=[r for r in csv.DictReader((root/"results.csv").open(encoding="utf-8-sig")) if r["worker"]=="0"]
calls=list(csv.DictReader((root/"init_parallel_calls.csv").open(encoding="utf-8-sig")))
calibrations={5:"H3",2:"H4-A",1:"H4-D"}
base={}
for i,name in calibrations.items():
    row,=[r for r in results if r["id"]==name]
    base[i]=int(row["run_static_min"])-int(row["pv_latency"])
rows=[]
for r in results:
    i=int(r["I_target"])
    group=[x for x in calls if x["tag"]==r["tag"] and x["worker"]=="0"]
    if not group:continue
    kv,=[int(x["module_latency"]) for x in group if "VITIS_LOOP_144_6_VITIS_LOOP_145_7" in x["module"]]
    latency=max(int(x["module_latency"]) for x in group)
    extra=latency-kv
    observed=int(r["run_static_min"])
    pred=base[i]+int(r["pv_latency"])+extra
    rows.append(dict(id=r["id"],I_target=i,K=r["K"],W=r["W"],base_calibration=calibrations[i],base_without_PV=base[i],kv_load_module_latency=kv,parallel_state_max=latency,extra_init=extra,PV=int(r["pv_latency"]),explained_run_min=pred,actual_run_min=observed,error=observed-pred,classification="posthoc explanation using measured HLS values"))
with (root/"init_model.csv").open("w",newline="",encoding="utf-8-sig") as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for r in rows:print(r["id"],r["extra_init"],r["explained_run_min"],r["actual_run_min"],r["error"])