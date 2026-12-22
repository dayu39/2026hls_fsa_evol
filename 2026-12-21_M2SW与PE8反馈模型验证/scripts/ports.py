"""Port/state cross-check of final HLS scheduling, warnings and generated RTL."""
from pathlib import Path
from collections import defaultdict,Counter
import re,csv,json
root=Path(__file__).resolve().parents[1]
new=['M2_SW','H1_PE8','H3_PE8','M1_PE8','M2_PE8','M2_SW_PE8']
hist=['H1','direct','M1','M2']
ports=[];allops=[];summ=[];writes=[];muxrows=[];warnings_out=[]
def save(name,data):
 with (root/name).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def one(v,worker,historical):
 base=root/'history/PE16' if historical else root
 R=16 if historical or not v.endswith('_PE8') else 8
 K=1 if v.startswith(('H1','M1')) else 2
 raw=base/'raw'/v
 log=base/'evidence'/v/'synth.log'
 f,=[x for x in (raw/'schedule').glob(f'*Block_{worker}_Pipeline*.xml') if '373_33' in x.name or 'h3_pv_steps' in x.name]
 stem=f.name.removesuffix('.sched.adb.xml')
 rtl=raw/'syn/verilog'/('fsa_stream_split_d_'+stem+'.v')
 rt=rtl.read_text(errors='replace')
 text=f.read_text(errors='replace')
 reads=defaultdict(set); wr=defaultdict(list)
 sw_context={}
 if v.startswith('M2_SW'):
  for m in re.finditer(r'VITIS_LOOP_\d+_\d+(?:\.(\d+))?:\d+ %(\w+) = sparsemux .*?, i\d+ (\d+), i32 %pe_result_out_accType',text):
   context=int(m[1] or 0)
   if context==int(m[3]) and 0<=context<8:sw_context[m[2]]=context
 state_groups=defaultdict(set);count_groups=Counter()
 pin=defaultdict(set);muxwidth=defaultdict(set)
 warn=defaultdict(list);constraint=[]
 for n,line in enumerate(log.read_text(errors='replace').splitlines(),1):
  if '200-880' in line and stem in line or '200-875' in line and 'controller.cpp:' in line or '214-51' in line and re.search(r'pv_partial_sum|pv_row_sum|pv_sum',line) or '200-1470' in line and re.search(r'373_33|h3_pv_steps|runPeArray',line):
   warnings_out.append(dict(version=v,PE_DIM=R,worker=worker if stem in line else 'unknown',log=log.relative_to(root).as_posix(),line=n,message=line))
  if stem in line and '200-880' in line:
   m=re.search(r'II = (\d+), distance = (\d+), offset = (-?\d+)',line)
   if m:
    name=re.search(r"'((?:pv_row_sum|pv_partial_sum|pv_sum)\w*?)_write_ln\d+",line)
    if name:
     warn[name[1]].append((int(m[1]),int(m[2]),int(m[3]),n))
     constraint.append(line)
 # Record each real sparse mux instance and its actual connections.
 for m in re.finditer(r'(fsa_stream_split_d_\w*mux\w*)\s*#\((.*?)\)\s*(\w+)\s*\((.*?)\);',rt,re.S):
  mod,params,inst,conn=m.groups()
  ins=re.findall(r'\.din(\d+)\(([^)]+)\)',conn)
  cases=dict(re.findall(r'\.CASE(\d+)\(\s*([^\s)]+)',params))
  sel=re.search(r'\.sel\(([^)]+)\)',conn)
  for n,port in ins:
   name=re.fullmatch(r'((?:pv_partial_sum|pv_row_sum)(?:_\d+)?)(?:_i|_fu_\d+)',port)
   if name:
    pin[name[1]].add(int(n));muxwidth[name[1]].add(len(ins))
    muxrows.append(dict(version=v,PE_DIM=R,worker=worker,instance=inst,module=mod,din=n,port=name[1],num_inputs=len(ins),selector=sel[1] if sel else 'unknown',case=cases.get(n,'unknown'),source=rtl.relative_to(root).as_posix(),line=rt.count('\n',0,m.start())+1))
 # Handle both internal registers and outlined function ports.
 for m in re.finditer(r'<operation\b([^>]*)>(.*?)</operation>',text,re.S):
  attr=dict(re.findall(r'(\w+)="([^"]+)"',m[1]))
  cd=re.search(r'<!\[CDATA\[\s*(.*?)\s*\]\]>',m[2],re.S)
  if 'st_id' not in attr or not cd:continue
  op=cd[1];st=int(attr['st_id'])
  if st==1 or op.startswith('newFuncRoot:'):continue
  port=None;kind=None
  if re.search(r'@runPeArray\b',op):kind='PE call'
  elif re.search(r'@runAccumulatorColumns\b',op):kind='acc call'
  elif re.search(r'\b(?:read|load)\b',op):
   mm=re.search(r'\b(?:read|load)\b.*?%(pv_(?:partial_sum|row_sum|sum)\w*)\s*$',op)
   if mm:kind='partial read' if not mm[1].startswith('pv_sum') else 'completed read';port=mm[1]
  elif re.search(r'\b(?:write|store)\b',op):
   mm=re.search(r'\bwrite void .*?i32 %(pv_(?:partial_sum|row_sum|sum)\w*),',op)
   if not mm:mm=re.search(r'\bstore\b.*?,\s*i32 %(pv_(?:partial_sum|row_sum|sum)\w*)\s*$',op)
   if mm:kind='partial write' if not mm[1].startswith('pv_sum') else 'completed write';port=mm[1]
   elif 'output_acc' in op:kind='output write'
  if not kind:continue
  state_groups[kind].add(st)
  count_groups[(kind,st,attr.get('stage',''),attr.get('lat',''))]+=1
  if port and kind=='partial read':reads[port].add(st)
  if port and kind=='partial write':
   bank=set(re.findall(r'<literal name="bank" val="([01])"',m[2]))
   case=re.search(r'\.case\.([0-7])(?:\d*)?:',op)
   src_line=re.search(r'(?:write|store)_ln(\d+)',op)
   line=text.count('\n',0,m.start())+1
   cond=re.findall(r'<literal name="([^"]+)" val="([^"]+)"',m[2])
   value=(re.search(r'\bstore i32 %(\w+),',op) or re.search(r'\bwrite void .*?, i32 %\w+, i32 %(\w+)\s*$',op))
   logical=sw_context.get(value[1],'unknown') if value else 'unknown'
   rec=dict(source_mux_context=logical,state=st,op_id=attr.get('id','unknown'),bank=next(iter(bank)) if len(bank)==1 else 'unknown',case=case[1] if case else 'unknown',source_line=src_line[1] if src_line else 'unknown',xml_line=line,operation=op,conditions='; '.join(a+'='+b for a,b in cond))
   wr[port].append(rec)
   writes.append(dict(version=v,PE_DIM=R,worker=worker,port=port,**rec))
 for k,n in sorted(count_groups.items()):
  allops.append(dict(version=v,PE_DIM=R,worker=worker,kind=k[0],state=k[1],stage=k[2],lat=k[3],entries=n,source=f.relative_to(root).as_posix()))
 assert wr and reads,(v,worker,wr.keys(),reads.keys())
 parents={f:f.read_text(errors='replace') for f in (raw/'syn/verilog').glob(f'*runQueryBlock_{worker}_*.v') if f!=rtl}
 for p,ops in sorted(wr.items()):
  ss=[x['state'] for x in ops];rs=sorted(reads[p])
  pins=sorted(pin[p]);banks={x['bank'] for x in ops}
  cases={x['case'] for x in ops}
  context=next(iter(cases)) if len(cases)==1 and next(iter(cases))!='unknown' and pins==[int(next(iter(cases)))] else 'unknown'
  # The case suffix must agree with the actual mux input before assigning a logical context.
  sw={x['source_mux_context'] for x in ops}
  if v.startswith('M2_SW'):
   context=next(iter(sw)) if len(sw)==1 and isinstance(next(iter(sw)),int) and pins==[next(iter(sw))] else 'unknown'
  source_lines=sorted({x['source_line'] for x in ops})
  regs=[]
  for parent,s in parents.items():
   for sig in re.findall(r'\.'+re.escape(p)+r'_i\((\w+)\)',s):
    if re.search(r'\breg\s*(?:\[[^]]+\])?\s*'+re.escape(sig)+r'\s*;',s):regs.append(parent.name+':'+sig)
  # Internal register declarations have HLS-generated numeric suffixes.
  if not regs:
   regs=[rtl.name+':'+x for x in re.findall(r'\breg\s*\[[^]]+\]\s*('+re.escape(p)+r'_fu_\d+)\s*;',rt)]
  reject=warn[p]
  ports.append(dict(version=v,PE_DIM=R,worker=worker,bank_if_identifiable=0 if K==1 else next(iter(banks)) if len(banks)==1 else 'unknown',port=p,
   logical_context_if_identifiable=context,rtl_mux_input=' '.join(map(str,pins)) if pins else 'unknown',rtl_mux_width=' '.join(map(str,sorted(muxwidth[p]))) if muxwidth[p] else 'unknown',
   read_state=' '.join(map(str,rs)) if rs else 'unknown',first_write_state=min(ss),last_write_state=max(ss),write_operation_count=len({x['op_id'] for x in ops}),unique_write_state_count=len(set(ss)),write_states=' '.join(map(str,sorted(ss))),
   feedback_state_span=max(ss)-min(rs)+1 if rs else 'unknown',raw_violation='YES' if reject and re.search(r'_\d+$',p) else 'generic array warning' if reject else 'no named warning',rejected_II=' '.join(map(str,sorted({x[0] for x in reject}))),distance=' '.join(map(str,sorted({x[1] for x in reject}))),offset=' '.join(map(str,sorted({x[2] for x in reject}))),warning_lines=' '.join(str(x[3]) for x in reject),
   source_file='src/stream/split_d/split_d_controller.cpp',source_line=' '.join(source_lines),
   register_binding=' | '.join(sorted(set(regs))) if regs else 'unknown',
   rtl_output_assignments=len(re.findall(r'\b'+re.escape(p)+r'_o\s*=',rt)),
   schedule_file=f.relative_to(root).as_posix(),rtl_file=rtl.relative_to(root).as_posix()))
 rows=[p for p in ports if p['version']==v and p['worker']==worker and p['PE_DIM']==R]
 fspan=max((p['feedback_state_span'] for p in rows if isinstance(p['feedback_state_span'],int)),default=None)
 print(v,R,worker,'ports',len(rows),'write range',min(x['first_write_state'] for x in rows),max(x['last_write_state'] for x in rows),'span',fspan,Counter((x['rtl_mux_input'],x['last_write_state']) for x in rows))
 summ.append(dict(version=v,PE_DIM=R,worker=worker,port_count=len(rows),ports_with_read=sum(x['read_state']!='unknown' for x in rows),ports_with_register_binding=sum(x['register_binding']!='unknown' for x in rows),write_min=min(x['first_write_state'] for x in rows),write_max=max(x['last_write_state'] for x in rows),F_span=fspan,declared_slots=K*(R if v.startswith(('H1','H3','direct')) else 8)*(R//2),states={k:sorted(s) for k,s in state_groups.items()},distribution={str(k):n for k,n in Counter((x['rtl_mux_input'],x['last_write_state']) for x in rows).items()}))
for v in hist+new:
 for worker in [0,1]:
  if v in new and not (root/'raw'/v).exists():continue
  one(v,worker,v in hist)
save('ports.csv',ports);save('schedule_ops.csv',allops);save('write_ops.csv',writes);save('mux_connections.csv',muxrows);save('dependency_warnings.csv',warnings_out)
(root/'port_summary.json').write_text(json.dumps(summ,indent=2),encoding='utf-8')
