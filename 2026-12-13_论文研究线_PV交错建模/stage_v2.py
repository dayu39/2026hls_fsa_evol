from pathlib import Path as P
s=P('predict.py').read_text().replace("  ii=lower if k>1 else b['ii']",'''  # HLS 200-875 on the shared function in A and potentially H1 of this tier.
  # Assume uniform periodic accepts for II shorter than pipeline depth.
  point=ceil(lower/i)*i if lower<f and i>1 else lower
  ii=point if k>1 else b['ii']''')
P('model_v2.py').write_bytes(s.encode())
s=P('freeze.py').read_text()
s=s.replace("for x in ('predict.py',batch+'.json'):shutil.copy(x,d)","shutil.copy('model_v2.py',d/'predict.py')\nshutil.copy(batch+'.json',d)")
s=s.replace("  for f in ('hw.json','events.json','warnings.txt'):","  for f in ('hw.json','events.json','warnings.txt','hls.log'):")
P('freeze_next.py').write_bytes(s.encode())
