from pathlib import Path
from collections import Counter
import re,csv
base=Path('.')
rows=[]
for v in ['H1','direct','M1','M2']:
 for w in [0,1]:
  f,=[p for p in (base/'raw'/v/'schedule').glob(f'*Block_{w}_Pipeline*.xml') if '373_33' in p.name or 'h3_pv_steps' in p.name]
  text=f.read_text(errors='replace')
  counts=Counter()
  selected=[]
  # The tool emits XML-like text with unescaped template argument brackets.
  for m in re.finditer(r'<operation\b([^>]*)>(.*?)</operation>',text,re.S):
   attrs,body=m.groups()
   fields=dict(re.findall(r'(\w+)="([^"]+)"',attrs))
   match=re.search(r'<!\[CDATA\[\s*(.*?)\s*\]\]>',body,re.S)
   if not match:continue
   op=match[1]
   if re.search(r'@runPeArray\b',op):kind='PE call'
   elif re.search(r'@runAccumulatorColumns\b',op):kind='acc call'
   elif re.search(r'pv_partial_sum|pv_row_sum',op):
    if re.search(r'\b(?:write|store)\b',op):kind='partial write'
    elif re.search(r'\b(?:read|load)\b',op):kind='partial read'
    else:continue
   else:continue
   if 'st_id' not in fields:continue
   key=(kind,fields['st_id'],fields.get('stage',''),fields.get('lat',''))
   counts[key]+=1
   if kind in ('PE call','partial write','partial read'):
    selected.append(f'{kind} state={fields["st_id"]} stage={fields.get("stage")} latency={fields.get("lat")} line={text.count(chr(10),0,m.start())+1} '+op[:240])
  for (kind,st,stage,lat),n in sorted(counts.items()):
   rows.append(dict(version=v,worker=w,kind=kind,state=st,stage=stage,operation_latency=lat,entries=n,source=f.as_posix()))
  (base/'evidence'/v/f'worker{w}_schedule_ops.txt').write_text('\n'.join(selected)+'\n',encoding='utf8')
  print(v,w,counts)
with open('schedule_ops.csv','w',newline='',encoding='utf-8-sig') as f:
 writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
