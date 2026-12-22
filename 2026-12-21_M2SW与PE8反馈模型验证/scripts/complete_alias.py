from pathlib import Path as P
from collections import defaultdict,Counter
import re,csv
root=P(__file__).resolve().parents[1]
rows=[]
for v in ['H1','M1','H1_PE8','M1_PE8']:
 d=root/'raw' if v.endswith('PE8') else root/'history/PE16/raw'
 for w in [0,1]:
  f=next((d/v/'schedule').glob(f'*Block_{w}*373_33*.xml'))
  s=f.read_text()
  mods=[]
  for m in re.finditer(r'<operation\b([^>]*)>(.*?)</operation>',s,re.S):
   attr=dict(re.findall(r'(\w+)="([^"]+)"',m[1]))
   cd=re.search(r'<!\[CDATA\[\s*(.*?)\s*\]\]>',m[2],re.S)
   if cd and 'st_id' in attr and int(attr['st_id'])>1:
    mods.append((int(attr['st_id']),cd[1],s.count('\n',0,m.start())+1))
  # Track last physical row result stores into unnamed mux_case cells,
  # then confirm the same cells are loaded and feed the accumulator mux.
  stores=defaultdict(list);reads=defaultdict(list)
  for st,op,line in mods:
   m=re.search(r'store i32 %pe_result_out_accType\w*, i32 %(mux_case_\d+)$',op)
   if m:stores[m[1]].append((st,op,line))
   m=re.search(r'%(\w+) = load i32 %(mux_case_\d+)$',op)
   if m:reads[m[2]].append((st,op,line,m[1]))
  calls=[op for _,op,_ in mods if '@runAccumulatorColumns,' in op]
  muxes=[op for _,op,_ in mods if 'sparsemux' in op]
  verified=[]
  for cell in stores:
   for st,op,line,ssa in reads[cell]:
    for mx in muxes:
     if not re.search(r'%'+re.escape(ssa)+r'\b',mx):continue
     res=re.search(r'%(\w+) = sparsemux',mx)
     if res and any(re.search(r'%'+re.escape(res[1])+r'\b',call) for call in calls):
      verified.append(cell)
      for st2,op2,l2 in stores[cell]:
       rows.append(dict(version=v,PE_DIM=8 if v.endswith('PE8') else 16,worker=w,cell=cell,read_state=st,write_state=st2,read_line=line,write_line=l2,read_op=op,write_op=op2,acc_mux=mx,source=f.relative_to(root).as_posix()))
  print(v,w,'stores',len(stores),'reads',len(reads),'confirmed',len(set(verified)))
with (root/'completed_alias.csv').open('w',newline='',encoding='utf-8-sig') as f:
 if rows:
  writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
