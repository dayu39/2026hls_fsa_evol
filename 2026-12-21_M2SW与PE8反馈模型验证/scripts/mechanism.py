"""Locate switch defaults, dynamic write operations, and register bindings from archive."""
from pathlib import Path
from collections import Counter
import re,csv,json
root=Path(__file__).resolve().parents[1]
ports=list(csv.DictReader((root/'ports.csv').open(encoding='utf-8-sig')))
write=list(csv.DictReader((root/'write_ops.csv').open(encoding='utf-8-sig')))
records=[]
for (v,r,w) in sorted({(p['version'],p['PE_DIM'],p['worker']) for p in ports}):
 xs=[p for p in ports if (p['version'],p['PE_DIM'],p['worker'])==(v,r,w)]
 ws=[p for p in write if (p['version'],p['PE_DIM'],p['worker'])==(v,r,w)]
 f=root/xs[0]['schedule_file']
 rtl=root/xs[0]['rtl_file']
 switches=[]
 for n,line in enumerate(f.read_text(errors='replace').splitlines(),1):
  m=re.search(r'%switch_ln(\d+) = switch i\d+ [^,]+, void %([^,\s]+)(.*)',line)
  if m and m[1] in {x['source_line'] for x in ws}:
   # Recognize only write-path blocks whose destination labels carry case suffixes.
   default=re.search(r'\.case\.([0-7])(?:\d*)?(?=$|[^\d])',m[2])
   if not default:continue
   cases=re.findall(r'i\d+ (-?\d+), void %([^,\s]+)',m[3])
   targets=[re.search(r'\.case\.([0-7])(?:\d*)?(?=$|[^\d])',x[1]) for x in cases]
   if len(cases)!=7 or not all(targets):continue
   switches.append(dict(line=n,source_line=m[1],default_case=default[1],explicit_cases=[x[1] for x in targets],text=line.strip()))
 selected=[x for x in xs if x['rtl_mux_input']=='7']
 store=Counter('wire write' if 'write void' in p['operation'] else 'local store' if 'store ' in p['operation'] else 'other' for p in ws)
 counts=Counter((p['rtl_mux_input'],p['write_operation_count'],p['unique_write_state_count'],p['last_write_state']) for p in xs)
 info=dict(version=v,PE_DIM=int(r),worker=int(w),ports=len(xs),operation_types=dict(store),port_distribution={str(k):n for k,n in counts.items()},register_bound=sum(x['register_binding']!='unknown' for x in xs),default_case_counts=dict(Counter(s['default_case'] for s in switches)),
 switch_examples=switches[:3],named_violations=[dict(port=x['port'],mux=x['rtl_mux_input'],context=x['logical_context_if_identifiable'],states=x['write_states'],rejected=x['rejected_II']) for x in xs if x['raw_violation']=='YES'])
 if selected:
  p=next((x for x in selected if x['raw_violation']=='YES'),selected[0])
  info['example_port']=p
  port=p['port']
  # first and final scheduled write, including exact guard expressions
  candidates=[x for x in ws if x['port']==port]
  info['example_first_last_writes']=[min(candidates,key=lambda x:int(x['state'])),max(candidates,key=lambda x:int(x['state']))]
  rt=rtl.read_text(errors='replace')
  # Extract port output assignment for outline or local reg with exact matched name.
  lines=rt.splitlines()
  reg_re=re.compile(r'\b'+re.escape(port)+r'_(?:o|fu_\d+)\s*(?:<=|=)')
  hits=[(i+1,lines[max(0,i-1)][:500],line[:500]) for i,line in enumerate(lines) if reg_re.search(line)]
  info['RTL_write_examples']=hits
 records.append(info)
 print(v,r,w,dict(store),'default cases',info['default_case_counts'],'regs',info['register_bound'])
(root/'mechanism.json').write_text(json.dumps(records,indent=2),encoding='utf8')
