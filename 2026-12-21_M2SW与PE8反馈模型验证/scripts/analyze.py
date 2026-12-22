from pathlib import Path
import csv, json,re,hashlib
from summarize_hls import table_row,instance_calls,loop
root=Path(__file__).resolve().parents[1]
versions=['M2_SW','H1_PE8','H3_PE8','M1_PE8','M2_PE8','M2_SW_PE8']
files={}
def locate(folder,worker,phase,steps):
 for f in sorted(folder.glob(f'runQueryBlock_{worker}_Pipeline_*_csynth.rpt')):
  s=f.read_text(errors='replace')
  if phase=='QK':
   if 'VITIS_LOOP_109_1_VITIS_LOOP_110_2' in f.name:return f,'VITIS_LOOP_109_1_VITIS_LOOP_110_2'
   continue
  if 'runPeArray' not in s or 'runAccumulatorColumns' not in s:continue
  for line in s.splitlines():
   cells=[x.strip() for x in line.strip().split('|')[1:-1]]
   if len(cells)==8 and cells[0].startswith('- ') and cells[6]==str(steps):
    return f,cells[0][2:]
 raise ValueError((folder,worker,phase))
def lines(f,patterns):
 return '\n'.join(f'{i}: {s}' for i,s in enumerate(f.read_text(errors='replace').splitlines(),1) if any(re.search(p,s,re.I) for p in patterns))
def main():
 data=[]
 for v in versions:
  R=8 if v.endswith('_PE8') else 16
  N=16*(R+8)
  s=root/'raw'/v/'syn'
  report=s/'report'
  top=report/'fsa_stream_split_d_csynth.rpt'
  t=top.read_text(errors='replace')
  assert 'xcvu37p_CIV-fsvh2892-2-e' in t and '2024.2' in t
  clk=table_row(top,'ap_clk',4)
  assert clk[0]=='10.00 ns' and clk[2]=='2.70 ns',clk
  bram,dsp,ff,lut,uram=map(int,table_row(top,'Total',6))
  d=root/'evidence'/v
  assert (d/'outer.exit').read_text().strip()=='0'
  for phase in ['regression','synth','directed']:
   assert (d/(phase+'.exit')).read_text().strip()=='0'
   log=(d/(phase+'.log')).read_text(errors='replace')
   assert 'CSim done with 0 errors' in log
   assert 'COSIM=0 EXPORT_IP=0' in log
   assert f'PE={R}x{R} HEAD_DIM=128 L_MAX=4096' in log
   assert not re.search(r'Running:\s+(cosim_design|export_design)',log)
   if phase=='regression':assert '[math-summary] 22/22' in log and '[PASS] fsa_stream_split_d' in log
   else:assert '[rtl-timeline-result] PASS' in log
  assert (root/'evidence'/('local_'+v)/'outer.exit').read_text().strip()=='0'
  local=(root/'evidence'/('local_'+v)/'regression.log').read_text(errors='replace')
  assert '[math-summary] 22/22' in local and '[PASS] fsa_stream_split_d' in local
  pe_count=acc_count=0
  all_instances=[]
  srcsha=hashlib.sha256((root/'src'/v/'src/stream/split_d/split_d_controller.cpp').read_bytes()).hexdigest()
  for w in [0,1]:
   pv,pvlabel=locate(report,w,'PV',N)
   qk,qklabel=locate(report,w,'QK',N)
   p,q=loop(pv,pvlabel),loop(qk,qklabel)
   pe=instance_calls(pv,'runPeArray')
   a=instance_calls(pv,'runAccumulatorColumns')
   assert instance_calls(qk,'runPeArray')==pe
   ctl=table_row(pv,'Total',6)
   mux=table_row(pv,'Multiplexer',6)
   instances={}
   for kind in ['runPeArray','runAccumulatorColumns']:
    r=re.compile(r'^\s*(fsa_stream_split_d_'+kind+r'(?:_\d+)?)\s+(\w+)\s*\(',re.M)
    hits=[]
    for f in sorted((s/'verilog').glob(f'*runQueryBlock_{w}_*.v')):
     for m in r.finditer(f.read_text(errors='replace')):
      hits.append([f.name,m[1],m[2]])
    instances[kind]=hits
   pc,ac=map(len,instances.values())
   pe_count+=pc;acc_count+=ac
   all_instances.append(dict(worker=w,**instances))
   assert pc==ac==1,(v,w,instances)
   assert p['steps']==N and q['steps']==128
   row=dict(version=v,mapping='context' if 'M' in v else 'row',K=1 if v.startswith(('H1','M1')) else 2,PE_DIM=R,worker=w,source_sha256=srcsha,
     local_cpp='22/22 PASS',csim='22/22 PASS',fixed_csim='PASS',directed_csim='PASS',bitwise='PASS',
     **{'pv_'+k:val for k,val in p.items()},**{'qk_'+k:val for k,val in q.items()},
     pv_pe_calls_source=16*(R+7),pv_feature_updates_source=128,pe_latency=pe['latency'],pe_ii=pe['ii'],acc_latency=a['latency'],acc_ii=a['ii'],
     pv_LUT=int(ctl[3]),pv_FF=int(ctl[2]),pv_MUX_LUT=int(mux[3]),pv_DSP=int(ctl[1]),pv_BRAM_18K=int(ctl[0]),pe_instances_worker=pc,acc_instances_worker=ac,
     top_LUT=lut,top_FF=ff,top_DSP=dsp,top_BRAM_18K=bram,top_URAM=uram,hls_clock_ns=float(clk[1].split()[0]),
     pv_report=pv.relative_to(root).as_posix(),qk_report=qk.relative_to(root).as_posix(),pv_label=pvlabel,top_report=top.relative_to(root).as_posix())
   data.append(row)
   patterns=[re.escape(pvlabel),r'^\s*\|\s*Total\s*\|',r'^\s*\|\s*Multiplexer\s*\|',r'\|\s*runPeArray\s*\|',r'\|\s*runAccumulatorColumns\s*\|']
   (d/f'worker{w}_report_rows.txt').write_text(str(pv.relative_to(root))+'\n'+lines(pv,patterns)+'\n\n'+str(qk.relative_to(root))+'\n'+lines(qk,[qklabel,r'\|\s*runPeArray\s*\|'])+'\n',encoding='utf8')
   print(v,w,p,pe,'PV MUX',row['pv_MUX_LUT'], 'top',lut,ff,dsp)
  assert pe_count==acc_count==2
  (d/'instances.json').write_text(json.dumps(all_instances,indent=2),encoding='utf8')
  txt=(d/'synth.log').read_text(errors='replace').splitlines()
  rx=re.compile(r'200-880|200-875|200-1470|200-871|200-1016|carried dependence|dependence.*(RAW|WAW|WAR)|distance\s*=',re.I)
  selected=[]
  for i,line in enumerate(txt):
   if rx.search(line) and (re.search(r'pv_partial_sum|pv_row_sum|pv_sum|output_acc|h3_pv_steps|VITIS_LOOP_373_33|runPeArray|VITIS_LOOP_109_1_VITIS_LOOP_110_2',line) or '200-871' in line):
    selected.append(f'{i+1}: {line}')
  (d/'dependency_log.txt').write_text('\n'.join(selected)+'\n',encoding='utf8')
 with (root/'results.csv').open('w',newline='',encoding='utf-8-sig') as f:
  writer=csv.DictWriter(f,fieldnames=data[0].keys());writer.writeheader();writer.writerows(data)
 (root/'results.json').write_text(json.dumps(data,indent=2),encoding='utf8')
if __name__=='__main__':main()
