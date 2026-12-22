"""Enumerate source-level accesses for one worker, one tile pair, PE16/head128.
All addresses are logical. Columns are independent and represented once.
Memory dependence distances are source iteration distances, not HLS scheduling cycles.
"""
from collections import Counter,defaultdict
from pathlib import Path
import json
def run(mapping,k,R):
 W,G=8,16
 last_write={}
 readers=defaultdict(list)
 dep=defaultdict(Counter)
 examples={}
 states={}
 steps=[]
 def read(addr,i,context,expected):
  assert states[addr]==expected,(addr,i,context,states.get(addr),expected)
  j=last_write[addr]
  dep[(addr[0],'RAW')][i-j]+=1
  examples.setdefault((addr[0],'RAW',i-j),(j,i,str(addr)))
  readers[addr].append(i)
 def write(addr,i,state):
  if addr in last_write:
   j=last_write[addr]
   dep[(addr[0],'WAW')][i-j]+=1
   examples.setdefault((addr[0],'WAW',i-j),(j,i,str(addr)))
  for j in readers.pop(addr,[]):
   dep[(addr[0],'WAR')][i-j]+=1
   examples.setdefault((addr[0],'WAR',i-j),(j,i,str(addr)))
  last_write[addr]=i
  states[addr]=state
 for op in range(G*(R+W)):
  batch,wave,bank=op//(k*(R+W)),op//k%(R+W),op%k
  g=batch*k+bank
  valid=[(row,wave-row) for row in range(R) if 0<=wave-row<W]
  if 0<=wave-R<W:
   c=wave-R
   read(('completed',bank,c),op,c,(g,c,R-1))
  reads=[]
  writes=[]
  for row,c in valid:
   if row:
    addr=('partial',bank,row if mapping=='row' else c)
    read(addr,op,c,(g,c,row-1))
    reads.append(addr)
   if row==R-1:
    addr=('completed',bank,c)
   else:
    addr=('partial',bank,row+1 if mapping=='row' else c)
   writes.append((addr,(g,c,row)))
  assert len({a for a,_ in writes})==len(writes)
  if mapping=='context':
   target=[(('partial',bank,c),(g,c,wave-c)) for c in range(W) if 0<=wave-c<R-1]
   target.extend((('completed',bank,c),(g,c,row)) for row,c in valid if row==R-1)
   assert set(target)==set(writes)
  for addr,state in writes:write(addr,op,state)
  steps.append({'step':op,'bank':bank,'group':g,'wave':wave,'PE':wave<R+W-1,'update':0<=wave-R<W})
 assert sum(s['PE'] for s in steps)==16*(R+W-1) and sum(s['update'] for s in steps)==128
 return {'mapping':mapping,'K':k,'counts':{f'{a}/{b}':dict(sorted(c.items())) for (a,b),c in dep.items()},'example':{'/'.join(map(str,x)):y for x,y in examples.items()},'steps':len(steps),'calls':16*(R+W-1),'R':R,'updates':128}
result=[run(m,k,R) for R in [8,16] for m in ['row','context'] for k in [1,2]]
Path('evidence/source_dependence.json').write_text(json.dumps(result,indent=2),encoding='utf8')
for r in result:
 print(r['mapping'],r['K'],r['counts'])
