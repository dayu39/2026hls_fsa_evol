"""Compare packed inputs and outputs, across four designs within each simulator."""
from pathlib import Path
import re,hashlib,csv,json
root=Path(__file__).resolve().parents[1]
versions=['H1','direct','M1','M2']
def parse(path,length):
 s=path.read_text(encoding='utf8',errors='replace')
 assert '[rtl-timeline-result] PASS' in s and '[mm-check] status=0 guard=16 PASS' in s,path
 m=re.search(r'\[rtl-timeline-input\] L=(\d+) causal=(\d) seed=(\d+) hash=(0x[0-9a-f]+)',s)
 assert (int(m[1]),m[2],m[3])==(length,'0','20261129'),path
 out=re.findall(r'^\[mm-word\] (\d+) ([0-9a-f]+)$',s,re.M)
 inputs=re.findall(r'^\[mm-input\] (\d+) (\d+) ([0-9a-f]+)$',s,re.M)
 assert [int(w) for w,h in out]==list(range(length*64)),path
 assert [(int(i),int(w)) for i,w,h in inputs]==[(i,w) for i in range(3) for w in range(length*32)],path
 def packed(xs):return b''.join(int(x[-1],16).to_bytes(8,'little') for x in xs)
 ib,ob=packed(inputs),packed(out)
 def fnv(bs):
  h=14695981039346656037
  for b in bs:h=((h^b)*1099511628211)&0xffffffffffffffff
  return hex(h)
 assert fnv(ib)==m[4],path
 oh=re.search(r'\[rtl-timeline-output\] words=(\d+) hash=(0x[0-9a-f]+)',s)
 assert int(oh[1])==length*64 and fnv(ob)==oh[2],path
 gap=re.search(r'\[rescale-probe\] omitted-alpha gap=(\S+)',s)
 if length in (9,17):assert gap is not None and float(gap[1])>0,path
 path.with_suffix('.out.hex').write_text(''.join(f'{int(h,16):016x}\n' for _,h in out),encoding='ascii')
 path.with_suffix('.in.hex').write_text(''.join(f'{i} {w} {int(h,16):016x}\n' for i,w,h in inputs),encoding='ascii')
 return ib,ob,dict(input_fnv=m[4],output_fnv=oh[2],input_sha256=hashlib.sha256(ib).hexdigest(),output_sha256=hashlib.sha256(ob).hexdigest(),rescale_gap=gap[1] if gap else '',status_guard_reference='PASS')
def main():
 records=[]
 for engine in ['g++','Vitis']:
  for length in [8,9,16,17]:
   base=None
   for v in (['H1_PE8','H3_PE8','M1_PE8','M2_PE8','M2_SW_PE8'] if length<16 else ['M2_HIST','M2_SW']):
    d=root/'evidence'/(('local_' if engine=='g++' else '')+v)
    if v=='M2_HIST':d=root/'history/PE16/evidence'/(('local_' if engine=='g++' else '')+'M2')
    phase=('random' if engine=='g++' else 'synth') if length in (8,16) else 'directed'
    assert (d/(phase+'.exit')).read_text().strip()=='0'
    ib,ob,r=parse(d/(phase+'.log'),length)
    if base is None:base=(ib,ob)
    else:
     assert ib==base[0],(engine,v,'input')
     for i in range(length*64):
      assert ob[8*i:8*i+8]==base[1][8*i:8*i+8],(engine,v,length,'query',i//64,'feature',2*(i%64))
    records.append(dict(engine=engine,version=v,L=length,words=length*64,bitwise='PASS',**r,evidence=str((d/(phase+'.log')).relative_to(root))))
    print(engine,v,length,r['input_fnv'],r['output_fnv'],'PASS')
 with (root/'bitwise.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
 return records
if __name__=='__main__':main()
