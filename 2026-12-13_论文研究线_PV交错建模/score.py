import json,sys,csv,math
from pathlib import Path as P
from audit import load
def save(path,rows):
 with open(path,'w',newline='',encoding='utf-8-sig') as f:
  writer=csv.DictWriter(f,fieldnames=rows[0].keys())
  writer.writeheader()
  writer.writerows(rows)
def measure(batch,f):
 i,k,l,c=[f[key] for key in ('target','K','L','causal')]
 tag=f'i{i}k{k}'
 d=P('evidence')/tag
 w=load(d/'hw.json')
 hw=w['workers']['0']
 sub=P(str(d)+f'_L{l}_c{c}')
 if tag=='i5k3':sub=sub.with_name('gate_'+sub.name)
 tr=load(sub/'events.json')
 assert tr['bitwise'] and tr['status_reference_and_16_guard_words_pass']
 base=load(P('evidence')/f'i{i}k1_L{l}_c{c}'/'events.json')
 assert tr['input_fnv']==base['input_fnv'] and tr['output_sha256']==base['output_sha256']
 pv,qk=hw['pv'],hw['qk']
 spans=lambda kind:{r['duration'] for x in tr['workers'].values() for r in x[kind]}
 t,=spans('pv')
 q,=spans('qk')
 p=f['P']
 n=pv['steps']
 ii=pv['achieved_ii']
 pe=hw['shared_pe']
 gap=min(int(g) for x in tr['workers'].values() for r in x['pv'] for g in r['gaps'])
 cost=t-(n-1)*ii
 dn=(n-f['N'])*f['ii']
 di=(n-1)*(ii-f['ii'])
 dc=cost-f['C']
 dq=q-f['qk']
 total=tr['ap_done']-f['req']
 other=total-p*(dn+di+dc+dq)
 saved=base['ap_done']-tr['ap_done']
 a=tr['workers']['0']['pv'][0]
 detail='none'
 if total or any((dn,di,dc,dq)):
  detail='PV end '+str(a['done'])+' vs '+str(a['start']+f['pv'])
  if dq: detail='QK end '+str(tr['workers']['0']['qk'][0]['done'])
  elif di:
   intervals=[x-a['counter_cycles'][0] for x in a['counter_cycles']]
   first=next((j for j,v in enumerate(intervals) if v!=j*f['ii']),None)
   if first!=None:detail='PV step %d @%d vs %d'%(first,a['counter_cycles'][first],a['counter_cycles'][0]+first*f['ii'])
  elif other and not any((dn,di,dc)):
   z=base['workers']['0']['pv'][0]['start']
   detail=('PV start %d vs %d'%(a['start'],z) if a['start']!=z else 'residual, inspect events')
 return dict(batch=batch,**f,actual_N=n,pe_latency=pe['latency'],ipe=pe['ii'],min_accept_gap=gap,actual_ii=ii,actual_pv=t,
  actual_qk=q,actual_req=tr['ap_done'],actual_saved=saved,abs_req_err=abs(total),rel_req_err=abs(total)/tr['ap_done'],
  saving_error=saved-f['saved'],abs_rel_saving_error=abs(saved-f['saved'])/abs(saved) if saved else '',
  err_N=p*dn,err_II=p*di,err_C=p*dc,err_QK=p*dq,err_other=other,first_deviation=detail,
  actual_C=cost,hls_pv=pv['latency'],hls_qk=qk['latency'],qk_ii=qk['achieved_ii'],cosim=w['cosim'] if l==8 else 'replay',
  **{key:w[key] for key in ['LUT','FF','DSP','BRAM_18K','hls_clock_ns','actual_pe_instances_count','actual_accumulator_instances_count','CSim','eligible']},
  **{key:hw[key] for key in ['pv_multiplexer_LUT','pv_control_LUT','pv_control_FF']},
  **{key:tr[key] for key in ['first_w','last_w','last_b','beats','bursts','input_fnv','output_fnv','bitwise']},
  evidence=sub.as_posix()+'/events.json')
def main(batches):
 data=[];summary=[];transfer=[];missing=[]
 for batch in batches:
  forecasts=load(P('predictions')/batch/'forecast.json')
  for i,l,c in sorted(set((f['target'],f['L'],f['causal']) for f in forecasts)):
   pred=[r for r in forecasts if (r['target'],r['L'],r['causal'])==(i,l,c)]
   rows={}
   for f in pred:
    try:r=measure(batch,f)
    except FileNotFoundError as e:
     missing.append(dict(batch=batch,target=i,K=f['K'],L=l,causal=c,reason='outside transfer subset' if l==17 and f['K'] not in (1,2,f['model']) else str(e)))
     continue
    data.append(r)
    if r['eligible']:rows[f['K']]=r
   if not rows:continue
   best=min(r['actual_req'] for r in rows.values())
   wins=sorted(k for k,r in rows.items() if r['actual_req']==best)
   z=dict(batch=batch,target=i,L=l,causal=c,ipe=rows[1]['ipe'],coverage=len(rows),forecast_ties=pred[0]['ties'],winners=wins,best=best,
    evidence='evidence/i%dk*_L%d_c%d/events.json'%(i,l,c))
   for name,k in [('H1',1),('fixed2',2),('ii_only',pred[0]['ii_only']),('model',pred[0]['model'])]:
    z[name]=k
    a=rows.get(k)
    z[name+'_cycles']=a['actual_req'] if a else 'unavailable'
    z[name+'_gap']=a['actual_req']-best if a else ''
    z[name+'_loss']=z[name+'_gap']/best if a else ''
    z[name+'_hit']=k in wins if a else 'failed'
   z['gain_over_fixed2']=z['fixed2_cycles']-z['model_cycles'] if all(isinstance(z[x+'_cycles'],int) for x in ['model','fixed2']) else ''
   (summary if l==8 else transfer).append(z)
   print(batch,i,l,c,'model',z['model'],'best',wins,'gain',z['gain_over_fixed2'],[(k,a['ii'],a['actual_ii'],a['req'],a['actual_req'],a['actual_C']) for k,a in rows.items()])
 for name,rows in [('results',data),('selection',summary),('transfer',transfer),('missing',missing)]:
  if rows:save(name+'.csv',rows)
if __name__=='__main__':main(sys.argv[1:] or ['A','B','C'])
