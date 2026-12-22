from pathlib import Path as P
import re
for v in ['H1','M1','H1_PE8','M1_PE8']:
 d=P('raw') if v.endswith('PE8') else P('history/PE16/raw')
 f=next((d/v/'schedule').glob('*Block_0*373_33*.xml'))
 s=f.read_text()
 print(v)
 for m in re.finditer(r'<operation\b([^>]*)>(.*?)</operation>',s,re.S):
  if 'st_id="13"' in m[1] and re.search(r'store i32|write void',m[2]) and not re.search(r'pv_row_sum|pv_partial_sum',m[2]):
   op=re.search(r'<!\[CDATA\[\s*(.*?)\s*\]\]>',m[2],re.S)
   if op:print(op[1][:200])
