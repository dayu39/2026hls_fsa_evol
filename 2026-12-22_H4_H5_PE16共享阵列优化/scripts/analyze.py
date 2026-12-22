"""Extract final HLS schedule and estimates, preserving per-worker and failure records."""
from pathlib import Path
from collections import defaultdict
import csv, json, re
from bisect import bisect_left
from summarize_hls import table_row, instance_calls, loop
root=Path(__file__).resolve().parents[1]
matrix=list(csv.DictReader((root/"predictions/matrix.csv").open(encoding="utf-8-sig")))
bitwise=list(csv.DictReader((root/"bitwise.csv").open(encoding="utf-8-sig"))) if (root/"bitwise.csv").exists() else []
results=[]; failures=[]; ports=[]; warnings=[]; schedule=[]

def save(name,rows):
    if not rows: rows=[{"status":"none"}]
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with (root/name).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)

def pathstr(p):return p.relative_to(root).as_posix()
def get_report(reports,worker,label):
    p,=reports.glob(f"runQueryBlock_{worker}_Pipeline_{label}_csynth.rpt")
    return p
def get_attempt(tag):
    d=root/"evidence"/tag
    paths=sorted(d.glob("attempt*"),reverse=True)
    for p in paths:
        if (p/"outer.exit").exists() and (p/"outer.exit").read_text().strip()=="0":return p
    return paths[0] if paths else d/"attempt1"
def check_exit(d,phase):
    p=d/(phase+".exit")
    return p.read_text().strip() if p.exists() else "missing"

def ops_from_xml(f,info,phase):
    reads=defaultdict(set);writes=defaultdict(set);counts=defaultdict(set)
    text=f.read_text(encoding="utf-8",errors="replace")
    newlines=[x.start() for x in re.finditer(r"\n",text)]
    for m in re.finditer(r"<operation\b([^>]*)>(.*?)</operation>",text,re.S):
        attr=dict(re.findall(r'(\w+)="([^"]+)"',m[1]))
        body=re.search(r"<!\[CDATA\[\s*(.*?)\s*\]\]>",m[2],re.S)
        if not body or "st_id" not in attr:continue
        op=body[1]
        st=int(attr["st_id"])
        if st<=1 or op.startswith("newFuncRoot:"):continue
        kind=port=None
        if re.search(r"@runPeArray\b",op):kind="PE call"
        elif re.search(r"@runAccumulatorColumns\b",op):kind="acc call"
        elif re.search(r"\b(?:read|load)\b",op):
            res=re.search(r"\b(?:read|load)\b.*?%(pv_(?:row_sum|sum)\w*|pe_score_acc\w*|row_sum\w*)\s*$",op)
            if res:port=res[1];kind="read"
        elif re.search(r"\b(?:write|store)\b",op):
            res=re.search(r"\bwrite void .*?i32 %(pv_(?:row_sum|sum)\w*|pe_score_acc\w*|row_sum\w*),",op)
            if not res:res=re.search(r"\bstore\b.*?,\s*i32 %(pv_(?:row_sum|sum)\w*|pe_score_acc\w*|row_sum\w*)\s*$",op)
            if res:port=res[1];kind="write"
            elif "output_acc" in op:kind="output write"
        if not kind:continue
        counts[kind].add(st)
        if port and kind=="read":reads[port].add(st)
        if port and kind=="write":writes[port].add(st)
        schedule.append(dict(**info,phase=phase,kind=kind,state=st,op_id=attr.get("id","unknown"),port=port or "",operation=op,xml_line=bisect_left(newlines,m.start())+1,source=pathstr(f)))
    span=[]
    for port in sorted(writes):
        if port not in reads:continue
        rd,wr=sorted(reads[port]),sorted(writes[port])
        fs=max(wr)-min(rd)+1
        ports.append(dict(**info,phase=phase,port=port,read_states=" ".join(map(str,rd)),write_states=" ".join(map(str,wr)),feedback_span=fs,source=pathstr(f)))
        if port.startswith("pv_row_sum"):span.append(fs)
    return {"feedback_span":max(span) if span else None,"matched_partial_ports":len(span),"PE_call_states":" ".join(map(str,sorted(counts["PE call"]))),"acc_call_states":" ".join(map(str,sorted(counts["acc call"]))),"completed_reads":" ".join(map(str,sorted({s for p,v in reads.items() if p.startswith("pv_sum") for s in v}))),"completed_writes":" ".join(map(str,sorted({s for p,v in writes.items() if p.startswith("pv_sum") for s in v})))}

def res(p):
    return dict(zip(("BRAM_18K","DSP","FF","LUT","URAM"),map(int,table_row(p,"Total",6))))

for m in matrix:
    tag=f'i{m["I_target"]}_k{m["K"]}_w{m["W"]}'
    d=get_attempt(tag)
    report=d/"syn/report"
    local=root/"evidence"/("local_"+tag)
    status={phase:check_exit(d,phase) for phase in ("outer","regression","multi","synth")}
    local_status=check_exit(local,"outer")
    b=[r for r in bitwise if r["tag"]==tag]
    func="PASS" if len(b)==10 and all(r["bitwise"]=="PASS" for r in b) and local_status=="0" and all(status[x]=="0" for x in ("regression","multi","synth")) else "FAIL_OR_PENDING"
    for phase,val in status.items():
        if val!="0":failures.append(dict(id=m["id"],tag=tag,attempt=d.name,phase=phase,exit=val,evidence=pathstr(d)))
    if local_status!="0":failures.append(dict(id=m["id"],tag=tag,attempt="local",phase="local",exit=local_status,evidence=pathstr(local)))
    if status["synth"]!="0" or not (report/"fsa_stream_split_d_csynth.rpt").exists():continue
    top=report/"fsa_stream_split_d_csynth.rpt"
    clock=table_row(top,"ap_clk",4)
    assert clock[0]=="10.00 ns" and clock[2]=="2.70 ns"
    tr=res(top); available=dict(zip(tr,map(int,table_row(top,"Available",6))))
    slr=dict(zip(tr,map(int,table_row(top,"Available SLR",6))))
    run_min=None
    for line in top.read_text(encoding="utf-8").splitlines():
        cells=[x.strip() for x in line.strip().split("|")[1:-1]]
        if len(cells)==9 and cells[1]=="run" and cells[2].isdigit():run_min=int(cells[2]);break
    assert run_min is not None
    pe_res=res(report/"runPeArray_csynth.rpt")
    # Preserve warning context and actual rejected II without assigning an unsupported cause.
    log=d/"synth.log"
    for ln,line in enumerate(log.read_text(errors="replace").splitlines(),1):
        if re.search(r"200-(880|875|885|1470|871|1016)|214-51|Final II|timing violation|resource constraint|Unable to schedule|carried dependence",line,re.I):
            worker=re.search(r"runQueryBlock_([01])",line)
            warnings.append(dict(id=m["id"],tag=tag,worker=worker[1] if worker else "unknown",log=pathstr(log),line=ln,message=line))
    instance_json=[]
    for worker in (0,1):
        info=dict(id=m["id"],tag=tag,worker=worker)
        pv=get_report(report,worker,"h3_pv_steps")
        qk=get_report(report,worker,"VITIS_LOOP_109_1_VITIS_LOOP_110_2")
        p=loop(pv,"h3_pv_steps");q=loop(qk,"VITIS_LOOP_109_1_VITIS_LOOP_110_2")
        pe=instance_calls(pv,"runPeArray");acc=instance_calls(pv,"runAccumulatorColumns")
        assert instance_calls(qk,"runPeArray")==pe
        assert p["steps"]==int(m["N_steps"]) and q["steps"]==128
        instances={}
        for kind in ("runPeArray","runAccumulatorColumns"):
            pattern=re.compile(r"^\s*(fsa_stream_split_d_"+kind+r"(?:_\d+)?)\s+(\w+)\s*\(",re.M)
            hits=[(f.name,*match.groups()) for f in (d/"syn/verilog").glob(f"*runQueryBlock_{worker}_*.v") for match in pattern.finditer(f.read_text(errors="replace"))]
            instances[kind]=hits
        pc,ac=map(len,instances.values())
        instance_json.append(dict(worker=worker,**instances))
        pvxml=d/"schedule"/(pv.name.replace("_csynth.rpt",".sched.adb.xml"))
        sched=ops_from_xml(pvxml,info,"PV")
        row_sum=get_report(report,worker,"VITIS_LOOP_162_1")
        exp=get_report(report,worker,"VITIS_LOOP_300_25")
        rs=loop(row_sum,"VITIS_LOOP_162_1");ex=loop(exp,"VITIS_LOOP_300_25")
        for other in (qk,row_sum,exp):
            f=d/"schedule"/other.name.replace("_csynth.rpt",".sched.adb.xml")
            if f.exists():ops_from_xml(f,info,other.name.split("_Pipeline_")[1].replace("_csynth.rpt",""))
        row=dict(**info,I_target=int(m["I_target"]),K=int(m["K"]),W=int(m["W"]),function=func,csim_regression=status["regression"],csim_multi=status["multi"],csynth=status["synth"],local_exit=local_status,
                 **{"pv_"+key:value for key,value in p.items()},**{"qk_"+key:value for key,value in q.items()},
                 **{"rowsum_"+key:value for key,value in rs.items()},**{"exp_"+key:value for key,value in ex.items()},
                 **sched,pe_latency=pe["latency"],pe_ii=pe["ii"],acc_latency=acc["latency"],acc_ii=acc["ii"],
                 pv_calls_source=int(m["valid_PE_calls"]),feature_updates_source=128,
                 pv_C=p["latency"]-(p["steps"]-1)*p["achieved_ii"],qk_plus_pv=q["latency"]+p["latency"],
                 pv_declared_partial_slots=int(m["K"])*16*8,pv_declared_completed_slots=int(m["K"])*int(m["W"])*8,
                 **{"pv_"+key:value for key,value in res(pv).items()},pv_MUX_LUT=int(table_row(pv,"Multiplexer",6)[3]),
                 **{"pe_"+key:value for key,value in pe_res.items()},**{"top_"+key:value for key,value in tr.items()},
                 **{"available_"+key:value for key,value in available.items()},top_LUT_single_SLR_budget=slr["LUT"],
                 pe_instances_worker=pc,acc_instances_worker=ac,run_static_min=run_min,clock_ns=float(clock[1].split()[0]),
                 timing_risk="over" if float(clock[1].split()[0])>7.3 else "zero margin" if float(clock[1].split()[0])==7.3 else "under",
                 resource_risk="device capacity exceeded" if any(tr[key]>available[key] for key in tr) else "within device estimate",
                 pv_report=pathstr(pv),qk_report=pathstr(qk),rowsum_report=pathstr(row_sum),exp_report=pathstr(exp),top_report=pathstr(top),schedule_file=pathstr(pvxml))
        results.append(row)
        print(tag,worker,"PE",pe,"PV",p,"QK",q,"feedback",sched["feedback_span"],"top",tr)
    (d/"instances.json").write_text(json.dumps(instance_json,indent=2),encoding="utf-8")
save("results.csv",results);save("failures.csv",failures);save("ports.csv",ports);save("schedule_ops.csv",schedule);save("dependency_warnings.csv",warnings)
(root/"results.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
