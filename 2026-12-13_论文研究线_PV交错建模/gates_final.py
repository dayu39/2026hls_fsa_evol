"""Check slot counters and return-bank predicates separately from PE handshakes."""
from pathlib import Path
from collections import Counter
import re
def bit(s):
 return int(s,2) if re.fullmatch('[01]+',s) else None
def hist(xs):return dict(sorted(Counter(xs).items()))
def check_bank(samples,k,pe,valid,plan,pv,worker,tag):
 n=pv['steps']
 assert n==len(plan)
 names=samples[0][1]
 reg=[x for x in names if re.fullmatch(r'operation_fu_\d+',x)]
 assert len(reg)==1,reg
 op=reg[0]
 # Value observed on the cycle before the loop counter advances.
 changes=[(t,bit(s[op]),s) for (t,s),(_,v) in zip(samples,samples[1:]) if s[op]!=v[op] and bit(s[op]) is not None and bit(v[op])==bit(s[op])+1]
 assert [v for t,v,s in changes]==list(range(n)),(op,len(changes),changes[0][1],changes[-1][1])
 enabled=[(t,j) for t,j,s in changes if plan[j][0]<16 and plan[j][1]<15]
 shift=hist([y-x for (x,j),y in zip(enabled,pe)])
 observed=[(u,[bit(s[u]) for t,j,s in changes]) for u in names if re.fullmatch('bank_fu_[0-9]+(?:_p[0-9]+)?',u)]
 matched=[u for u,bits in observed if bits==[j%k for t,j,s in changes]]
 # Find the pipeline register in the actual pv_row_sum write enable logic.
 f,=list((Path('evidence')/tag/'syn/verilog').glob(f'*Block_{worker}_Pipeline_*'+('373_33' if k==1 else 'h3_pv_steps')+'.v'))
 lines=f.read_text().splitlines()
 gates=list(dict.fromkeys(lines[x-1].strip() for x,v in enumerate(lines) if re.search(r'pv_row_sum\w* <= .*?(?:grp_runPeArray|p_dout|pe_result_out_accType)',v)))
 # Some pipelines share a combinational enable under the outer stage 0 guard.
 conditions=dict(re.findall(r"^\s*(ap_condition_\d+) = (.*?);", "\n".join(lines),re.M))
 def decode(line):
  m=re.search(r"1'b1 == (ap_condition_\d+)",line)
  if m:
   assert any("ap_CS_fsm_pp0_stage0" in lines[x-3] and "ap_loop_init" in lines[x-2] for x,y in enumerate(lines) if y.strip()==line)
   line=conditions[m[1]]+" & (1'b0 == ap_block_pp0_stage0_11001) & (1'b1 == ap_CS_fsm_pp0_stage0) & (ap_loop_init == 1'b0)"
  # Only evaluate an AND of equalities with directly sampled operands.
  # HLS implements the last valid bank of a 3:1 selector as !bank1 && !bank0.
  if "~(" in line:
   def last(m):
    assert k==3
    return "("+m[1]+" == 2'd2)"
   line=re.sub(r"~\((\w+) == 2'd([01])\) & ~\(\1 == 2'd([01])\)",last,line)
   if "~(" in line:return
  tests=re.findall(r"(\w+(?:'[bd]\d+)?) == (\w+(?:'[bd]\d+)?)",line)
  if not tests or len(tests)!=line.count('&')+1 or '|' in line:return
  const=lambda u: "'" in u
  pairs=[(b if const(a) else a,int((a if const(a) else b).split("'")[1][1:])) for a,b in tests if const(a)!=const(b)]
  if len(pairs)!=len(tests) or not all(a in names for a,b in pairs):return
  banks=[(a,b) for a,b in pairs if a.startswith(('bank','trunc_ln378'))]
  if banks:return banks[0],pairs
 decoded=[decode(u) for u in gates]
 decoded=[x for x in decoded if x is not None]
 wb=[]
 if decoded:
  for t,s in samples:
   written={bank for (_,bank),test in decoded if all(bit(s[x])==b for x,b in test)}
   if written:
    assert len(written)==1
    wb.append([t+1,written.pop()])
 expected=[b for g,w,b in valid if w<14]
 if len(wb)==len(expected):assert [b for _,b in wb]==expected
 if k>1:
  assert matched and len(wb)==len(expected),(worker,tag,matched,len(decoded),len(wb),len(expected))
 if matched:assert len(shift)==1,(tag,shift)
 if k==1:proof='H1 single'
 elif matched:proof='combinational bank at operation advance'
 elif len(wb)==len(expected):proof='row RAW gates'
 else:proof='slot inference only, feature writes observed'
 same=[]
 for g in range(16):
  times=[a for a,(group,w,b) in zip(pe,valid) if group==g]
  same.extend(j-i for i,j in zip(times,times[1:]))
 return dict(bank_evidence=proof,operation_signal=op,bank_signals=matched,counter_cycles=[x[0] for x in changes],
  empty_steps=[j for _,j,_ in changes if plan[j][0]>=16],slot_to_handshake=shift,
  within_group_same_bank_intervals=hist(same),decoded_raw_gates=len(decoded),row_writebacks=wb,
  row_return_match=len(wb)==len(expected),gate_example=gates[:1])
