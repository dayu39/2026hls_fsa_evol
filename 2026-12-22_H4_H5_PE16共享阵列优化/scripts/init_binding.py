"""Track initialization module estimated resources and generated constant/registered outputs."""
from pathlib import Path
from summarize_hls import table_row
import csv,re
root=Path(__file__).resolve().parents[1]
rows=[]
for r in csv.DictReader((root/"results.csv").open(encoding="utf-8-sig")):
    w=r["worker"];d=(root/r["pv_report"]).parents[2]
    stem=f"runQueryBlock_{w}_Pipeline_24"
    rpt=d/"syn/report"/(stem+"_csynth.rpt")
    rtl=d/"syn/verilog"/("fsa_stream_split_d_"+stem+".v")
    xml=d/"schedule"/(stem+".sched.adb.xml")
    t=rtl.read_text();s=xml.read_text()
    total=table_row(rpt,"Total",6)
    expr=table_row(rpt,"Expression",6)
    regs=re.findall(r"^reg\s+\[31:0\]\s+(pv_sum_\w+_fu_\d+);",t,re.M)
    zeros=re.findall(r"^assign\s+(pv_sum_\w+_out)\s*=\s*32'd0;",t,re.M)
    holds=re.findall(r"select i1 %\w+, i32 %pv_sum_\w+_load\w*, i32 0",s)
    rows.append(dict(id=r["id"],tag=r["tag"],worker=w,init_pv_sum_LUT=int(total[3]),init_pv_sum_FF=int(total[2]),expression_LUT=int(expr[3]),constant_zero_outputs=len(zeros),registered_32bit_values=len(regs),IR_read_preserve_select_entries=len(holds),rtl=rtl.relative_to(root).as_posix(),xml=xml.relative_to(root).as_posix(),report=rpt.relative_to(root).as_posix()))
with (root/"init_binding.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for r in rows:
    if r["worker"]=="0":print(r["id"],r["init_pv_sum_LUT"],r["init_pv_sum_FF"],r["constant_zero_outputs"],r["registered_32bit_values"],r["IR_read_preserve_select_entries"])