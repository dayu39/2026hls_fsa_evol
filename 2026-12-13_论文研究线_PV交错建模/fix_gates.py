from pathlib import Path as P
p=P('banks.py')
s=p.read_text().replace("  tests=re.findall",'''  # HLS implements the last valid bank of a 3:1 selector as !bank1 && !bank0.
  if "~(" in line:
   def last(m):
    assert k==3
    return "("+m[1]+" == 2'd2)"
   line=re.sub(r"~\\((\\w+) == 2'd([01])\\) & ~\\(\\1 == 2'd([01])\\)",last,line)
   if "~(" in line:return
  tests=re.findall''')
s=s.replace(' if len(wb)==len(expected):assert',' if len(wb)==len(expected):assert')
s=s.replace(" if k==1:proof",''' if matched:assert len(shift)==1,(tag,shift)
 if k==1:proof''')
p.write_bytes(s.encode())
p=P('score.py')
s=p.read_text().replace("elif other and not any((dn,di,dc)): detail='residual, inspect events'",'''elif other and not any((dn,di,dc)):
   z=base['workers']['0']['pv'][0]['start']
   detail=('PV start %d vs %d'%(a['start'],z) if a['start']!=z else 'residual, inspect events')''')
p.write_bytes(s.encode())
