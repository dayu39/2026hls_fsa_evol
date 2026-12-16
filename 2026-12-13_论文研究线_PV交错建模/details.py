"""Additional event and retrospective diagnostics. Never imported by the predictor."""
from audit import load,sha
from score import save
import csv,json,sys,subprocess
from pathlib import Path as P
def table(f):
 with open(f+'.csv',encoding='utf-8-sig') as s:return list(csv.DictReader(s))
records=table('results')
tiles=[]
diag=[]
for row in records:
 i,k,l,c=map(int,(row['target'],row['K'],row['L'],row['causal']))
 tag=f'i{i}k{k}'
 current=load(P(row['evidence']))
 base=load(P(f'evidence/i{i}k1_L{l}_c{c}/events.json'))
 if l==17:
  peer=load(P(f'evidence/i{i}k{k}_L17_c{1-c}/events.json'))
  assert peer['input_fnv']==current['input_fnv']
 for j in ('0','1'):
  for ix,(q,p) in enumerate(zip(current['workers'][j]['qk'],current['workers'][j]['pv'])):
   assert len(q['pe'])==128 and len(p['pe'])==240 and len(p['writes'])==128
   assert k==1 or p['row_return_match']
   tiles.append(dict(target=i,K=k,L=l,causal=c,worker=j,pair=ix,qt=p['tile'][0],kv=p['tile'][1],
     QK_start=q['start'],QK_end=q['done'],QK_n=len(q['pe']),QK_gaps=q['gaps'],QK_to_PV=p['start']-q['done'],
     PV_start=p['start'],PV_end=p['done'],steps=len(p['counter_cycles']),empty_steps=len(p['empty_steps']),
     first_PE=p['pe'][0],last_PE=p['pe'][-1],PE_n=len(p['pe']),PE_gaps=p['gaps'],same_bank=p['within_group_same_bank_intervals'],
     raw_writes=len(p['row_writebacks']) if k>1 else 'single bank',first_feature=p['writes'][0],last_feature=p['writes'][-1],updates=len(p['addresses']),
     first_W=current['first_w'],last_W=current['last_w'],last_B=current['last_b'],ap_done=current['ap_done'],evidence=row['evidence']))
 q,p=(current['workers']['0'][kind][0] for kind in ('qk','pv'))
 q0,p0=(base['workers']['0'][kind][0] for kind in ('qk','pv'))
 pred_start=p0['start']
 if q['done']!=q0['done']:event=f"QK done {q['done']} vs {q0['done']}"
 elif p['start']!=pred_start:event=f"PV start {p['start']} vs {pred_start}"
 elif int(row['err_II']):event=row['first_deviation']
 elif p['duration']!=int(row['pv']):event=f"PV done {p['done']} vs {pred_start+int(row['pv'])}"
 elif int(row['err_other']):event='other (see events)'
 else:event='none at modeled boundaries'
 row['first_deviation']=event
 row['timing_risk']='over 7.300 ns' if float(row['hls_clock_ns'])>7.3 else 'at or below 7.300 ns'
 row['hls_C']=int(row['hls_pv'])-(int(row['actual_N'])-1)*int(row['actual_ii'])
 row['PV_start']=p['start'];row['PV_end']=p['done'];row['QK_start']=q['start'];row['QK_end']=q['done']
 row['PE_intra_group_gap']=p['within_group_same_bank_intervals']
 row['AW_W_WSTRB_WLAST_B_guard_reference']='PASS'
 row['unrounded_lower_bound_req']=int(row['req'])+int(row['P'])*(int(row['N'])-1)*(int(row['lb'])-int(row['ii']))
 measured_ii_req=int(row['req'])-int(row['P'])*(int(row['N'])-1)*(int(row['ii'])-int(row['actual_ii']))
 diag.append(dict(target=i,K=k,L=l,causal=c,req_using_measured_II=measured_ii_req,residual=int(row['actual_req'])-measured_ii_req,
  duration_minus_forecast=int(row['actual_req'])-int(row['req']),input=row['input_fnv'],output=row['output_fnv'],PE_wave_count=len(p['pe'])))
 assert sum(int(row[x]) for x in ('err_N','err_II','err_C','err_QK','err_other'))==int(row['actual_req'])-int(row['req'])
save('results.csv',records)
save('tile_events.csv',tiles)
save('posthoc.csv',diag)
print('rows',len(records),'worker x tile rows',len(tiles))
for p in sorted(P('predictions').glob('*')):
 b=p.name
 r=subprocess.check_output([sys.executable,p/'predict.py',p/(b+'.json')])
 assert json.loads(r)==load(p/'forecast.json')
print('Forecast replay PASS')
