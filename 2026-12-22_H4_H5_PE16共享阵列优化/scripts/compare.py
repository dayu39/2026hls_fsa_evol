"""Compare measurements with frozen predictions; preserve unmatched points."""
from pathlib import Path
import csv,json,math
root=Path(__file__).resolve().parents[1]
def read(p):return list(csv.DictReader((root/p).open(encoding="utf-8-sig")))
def save(name,rows):
    keys=list(dict.fromkeys(k for x in rows for k in x))
    with (root/name).open("w",encoding="utf-8-sig",newline="") as f:
        out=csv.DictWriter(f,fieldnames=keys);out.writeheader();out.writerows(rows)
matrix=read("predictions/matrix.csv")
all_rows=read("results.csv")
results={r["id"]:r for r in all_rows if r["worker"]=="0" and "id" in r}
matches={"H4-A":"H3","H4-B":"H4-A","H4-C":"H4-A","H4-D":"H4-C","H5-A":"H3","H5-B":"H3","H5-C":"H3","H5-D":"H4-C","H5-E":"H4-C","H5-F":"H5-B","H5-G":"H5-F"}
base=results.get("H3")
out=[];errors=[]
for m in matrix:
    mid=m["id"]
    r=results.get(mid)
    common=dict(id=mid,I_target=int(m["I_target"]),K=int(m["K"]),W=int(m["W"]),N_pred=int(m["N_steps"]),A_source=int(m["valid_PE_calls"]),pred_II=m["II_hypothesis"],pred_PV=m["PV_cycles_hypothesis_HLS"],pred_F=m["F_assumed"],pred_C=m["C_hypothesis_HLS"],prediction_status=m["status"])
    if not r:
        out.append(dict(**common,status="missing or failed"));errors.append(dict(**common,status="missing or failed"));continue
    worker1,=[x for x in all_rows if x.get("id")==mid and x["worker"]=="1"]
    key_fields=["pv_steps","pv_achieved_ii","pv_latency","qk_latency","pe_latency","pe_ii","feedback_span","pv_C","pv_LUT","pv_FF","pv_MUX_LUT"]
    same=all(r[x]==worker1[x] for x in key_fields)
    intkeys=("pv_steps","pv_latency","pv_achieved_ii","qk_latency","qk_achieved_ii","rowsum_latency","rowsum_achieved_ii","exp_latency","exp_achieved_ii","pe_latency","pe_ii","acc_latency","acc_ii","pv_C","qk_plus_pv","run_static_min","pv_LUT","pv_FF","pv_MUX_LUT","pe_LUT","pe_FF","pe_DSP","top_LUT","top_FF","top_DSP","top_BRAM_18K","top_URAM")
    v={key:int(r[key]) for key in intkeys}
    f=int(r["feedback_span"]) if r["feedback_span"] else None
    eligible=r["function"]=="PASS" and r["resource_risk"]=="within device estimate" and r["timing_risk"]!="over" and all(x["pe_instances_worker"]=="1" and x["acc_instances_worker"]=="1" for x in (r,worker1))
    row=dict(**common,status="measured",**v,feedback_span=f,timing_risk=r["timing_risk"],resource_risk=r["resource_risk"],clock_ns=float(r["clock_ns"]),function=r["function"],workers_match=same,eligible=eligible,matched_baseline=matches.get(mid,""),RTL_request_cycles="",OOC_status="unmeasured")
    for target,ref in (("H3",base),("matched",results.get(matches.get(mid)))):
        if ref:
            for key in ("pv_latency","qk_latency","qk_plus_pv","run_static_min","top_LUT","top_FF","top_DSP"):
                old=int(ref[key]);new=v[key]
                row[f"{target}_{key}_delta"]=new-old
                row[f"{target}_{key}_reduction_pct"]=100*(old-new)/old if old else None
            row[f"{target}_phase_speedup"]=int(ref["qk_plus_pv"])/v["qk_plus_pv"]
    out.append(row)
    err=dict(**common,status="measured",actual_N=v["pv_steps"],actual_II=v["pv_achieved_ii"],actual_F=f,actual_C=v["pv_C"],actual_PV=v["pv_latency"])
    if m["II_hypothesis"]:
        pn,pi,pc,pt,pf=map(int,(m["N_steps"],m["II_hypothesis"],m["C_hypothesis_HLS"],m["PV_cycles_hypothesis_HLS"],m["F_assumed"]))
        n,i,c,t=v["pv_steps"],v["pv_achieved_ii"],v["pv_C"],v["pv_latency"]
        dn=(n-pn)*pi;di=(n-1)*(i-pi);dc=c-pc
        assert dn+di+dc==t-pt
        err.update(delta_N_component=dn,delta_II_component=di,delta_C_component=dc,delta_F=f-pf if f is not None else None,delta_II=i-pi,delta_PV=t-pt,absolute_error=abs(t-pt),relative_error_pct=100*abs(t-pt)/t)
    errors.append(err)
eligible=[x for x in out if x.get("eligible")]
for x in eligible:
    keys=("qk_plus_pv","top_LUT","top_FF","top_DSP")
    x["pareto_phase_area"]=not any(all(y[k]<=x[k] for k in keys) and any(y[k]<x[k] for k in keys) for y in eligible)
    static_keys=("run_static_min","top_LUT","top_FF","top_DSP")
    x["pareto_static_area"]=not any(all(y[k]<=x[k] for k in static_keys) and any(y[k]<x[k] for k in static_keys) for y in eligible)
save("comparison.csv",out);save("prediction_errors.csv",errors)
measured_points=[x for x in out if x.get("status")=="measured"]
summary={"static_fastest_all":min(measured_points,key=lambda x:x["run_static_min"])["id"] if measured_points else None,"static_fastest_eligible":min(eligible,key=lambda x:x["run_static_min"])["id"] if eligible else None,"pareto_static":[x["id"] for x in eligible if x["pareto_static_area"]],"fastest_PV_all":min(measured_points,key=lambda x:x["pv_latency"])["id"] if measured_points else None,"fastest_phase_all":min(measured_points,key=lambda x:x["qk_plus_pv"])["id"] if measured_points else None,"measured":len(results),"eligible":[x["id"] for x in eligible],"PV_fastest":min(eligible,key=lambda x:x["pv_latency"])["id"] if eligible else None,"phase_fastest":min(eligible,key=lambda x:x["qk_plus_pv"])["id"] if eligible else None,"pareto":[x["id"] for x in eligible if x["pareto_phase_area"]]}
(root/"selection.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
print(summary)
