"""Generate audit-ready tables for the final H4/H5 research report."""
from pathlib import Path
import csv,json
root=Path(__file__).resolve().parents[1]
def read(f):return list(csv.DictReader((root/f).open(encoding="utf-8-sig")))
def table(headers,rows):
    return "\n".join(["|"+"|".join(headers)+"|","|"+"|".join("---" for _ in headers)+"|",*["|"+"|".join(map(str,row))+"|" for row in rows]])+"\n"
r={x["id"]:x for x in read("results.csv") if x["worker"]=="0"}
assert len(r)==12
order=[x["id"] for x in read("predictions/matrix.csv")]
pred={x["id"]:x for x in read("prediction_errors.csv")}
init={x["id"]:x for x in read("init_model.csv")}
selection=json.loads((root/"selection.json").read_text())
assert all(x["function"]=="PASS" for x in r.values())
out={}
out["performance"]=table(["版本","I/K/W","PE latency/II","F_span","PV N/A","PV II","PV iteration latency","PV 拍数","QK II/拍数","行和 II/拍数","指数 II/拍数","run 静态 min"],[
    [m,f'{x["I_target"]}/{x["K"]}/{x["W"]}',f'{x["pe_latency"]}/{x["pe_ii"]}',x["feedback_span"],f'{x["pv_steps"]}/{x["pv_calls_source"]}',x["pv_achieved_ii"],x["pv_iteration_latency"],x["pv_latency"],f'{x["qk_achieved_ii"]}/{x["qk_latency"]}',f'{x["rowsum_achieved_ii"]}/{x["rowsum_latency"]}',f'{x["exp_achieved_ii"]}/{x["exp_latency"]}',x["run_static_min"]] for m in order for x in [r[m]]])
out["local_resources"]=table(["版本","PV LUT","PV FF","PV MUX LUT","PV DSP/BRAM","PE LUT","PE FF","PE DSP","部分和/完成数组声明槽位"],[
    [m,x["pv_LUT"],x["pv_FF"],x["pv_MUX_LUT"],f'{x["pv_DSP"]}/{x["pv_BRAM_18K"]}',x["pe_LUT"],x["pe_FF"],x["pe_DSP"],f'{x["pv_declared_partial_slots"]}/{x["pv_declared_completed_slots"]}'] for m in order for x in [r[m]]])
out["top_resources"]=table(["版本","LUT","FF","DSP","BRAM18K","URAM","估算时钟(ns)","有效预算风险","QK+PV"],[
    [m,x["top_LUT"],x["top_FF"],x["top_DSP"],x["top_BRAM_18K"],x["top_URAM"],x["clock_ns"],x["timing_risk"],x["qk_plus_pv"]] for m in order for x in [r[m]]])
out["prediction"]=table(["版本","预测/实际F","预测/实际II","预测/实际C","预测/实际周期","误差步数","误差II","误差C","绝对误差"],[
    [m,f'{x["pred_F"] or "未预测"}/{x["actual_F"]}',f'{x["pred_II"] or "未预测"}/{x["actual_II"]}',f'{x["pred_C"] or "未预测"}/{x["actual_C"]}',f'{x["pred_PV"] or "未预测"}/{x["actual_PV"]}',x.get("delta_N_component",""),x.get("delta_II_component",""),x.get("delta_C_component",""),x.get("absolute_error","")] for m in order for x in [pred[m]]])
out["initialization"]=table(["版本","K/V 装载模块 latency","同状态最大调用","露出清零开销","PV","事后解释 run min","实际 run min","残差"],[
    [m,x["kv_load_module_latency"],x["parallel_state_max"],x["extra_init"],x["PV"],x["explained_run_min"],x["actual_run_min"],x["error"]] for m in order for x in [init[m]]])
(root/"report_tables.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("Generated final report table data")