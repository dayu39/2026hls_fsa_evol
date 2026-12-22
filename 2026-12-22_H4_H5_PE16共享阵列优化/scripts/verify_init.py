from pathlib import Path
import csv,json
root=Path(__file__).resolve().parents[1]
def read(name):return list(csv.DictReader((root/name).open(encoding="utf-8-sig")))
init=read("initialization.csv")
assert len(init)==48 and all(x["parent_states"]=="2 3" and x["ii"]=="1" and x["parent_schedule"]!="uncollected" for x in init)
assert all((root/x["parent_schedule"]).exists() and int(x["loop_cycles"])==int(x["count"]) for x in init)
binding=read("init_binding.csv")
assert len(binding)==24
for worker in ("0","1"):
    e,=[x for x in binding if x["id"]=="H5-E" and x["worker"]==worker]
    g,=[x for x in binding if x["id"]=="H5-G" and x["worker"]==worker]
    assert int(e["constant_zero_outputs"])==1024 and int(e["registered_32bit_values"])==0
    assert int(g["constant_zero_outputs"])==144 and int(g["registered_32bit_values"])==855
    assert int(e["init_pv_sum_LUT"])==64 and int(g["init_pv_sum_LUT"])==28542
m=read("init_model.csv")
assert len(m)==12 and all(x["error"]=="0" for x in m)
pred=[x for x in read("prediction_errors.csv") if x["prediction_status"]=="conditional_prediction"]
assert len(pred)==10 and all(x["absolute_error"]=="0" and x["delta_II"]=="0" and x["delta_F"]=="0" for x in pred)
s=json.loads((root/"selection.json").read_text())
assert s["static_fastest_eligible"]=="H5-D" and s["PV_fastest"]=="H5-E"
assert (root/"实验报告.md").is_file()
print("PASS: 48 initialization records, 24 binding rows, 12 explanatory model points, 10 frozen predictions.")