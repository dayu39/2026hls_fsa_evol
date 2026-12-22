from pathlib import Path
import csv,json,statistics
root=Path(__file__).resolve().parents[1]
def read(f):return list(csv.DictReader((root/f).open(encoding='utf-8-sig')))
pred=read('predictions/predictions.csv')
result={(r['version'],int(r['worker'])):r for r in read('results.csv')}
ports=json.loads((root/'port_summary.json').read_text())
pmap={(x['version'],x['worker']):x for x in ports if x['PE_DIM']==8}
rows=[]
for f in pred:
 for w in (0,1):
  a=result[(f['version'],w)]; p=pmap[(f['version'],w)]
  actual_ii=int(a['pv_achieved_ii']);actual_T=int(a['pv_latency']);F=p['F_span']
  assert F is not None
  for model in ['B0','B1']:
   pi=int(f[model+'_II']);pt=int(f[model+'_PV']);pf=int(f['F'])
   rows.append(dict(version=f['version'],category=f['category'],worker=w,model=model,F_pred=pf,F_actual=F,F_abs_error=abs(pf-F),
     II_pred=pi,II_actual=actual_ii,II_abs_error=abs(pi-actual_ii),PV_pred=pt,PV_actual=actual_T,
     PV_abs_error=abs(pt-actual_T),PV_relative_error_pct=100*abs(pt-actual_T)/actual_T,
     C_pred=int(f['C']),C_actual=actual_T-(int(a['pv_steps'])-1)*actual_ii,PE_II=a['pe_ii'],PE_latency=a['pe_latency']))
with (root/'prediction_errors.csv').open('w',newline='',encoding='utf-8-sig') as f:
 wr=csv.DictWriter(f,fieldnames=rows[0].keys());wr.writeheader();wr.writerows(rows)
summary=[]
for category in ['historical','held-out']:
 for model in ['B0','B1']:
  data=[r for r in rows if r['category']==category and r['model']==model and r['worker']==0]
  assert all(next(x for x in rows if x['version']==r['version'] and x['model']==model and x['worker']==1)['PV_actual']==r['PV_actual'] for r in data)
  metrics={key:{'mean':statistics.mean(r[key] for r in data),'max':max(r[key] for r in data)} for key in ['F_abs_error','II_abs_error','PV_abs_error','PV_relative_error_pct']}
  summary.append(dict(category=category,model=model,n_designs=len(data),metrics=metrics))
(root/'prediction_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
for s in summary:print(s)
