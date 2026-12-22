from pathlib import Path
import csv,json,collections,math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
root=Path(__file__).resolve().parents[1]
plt.rcParams.update({'font.size':10,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.hashsalt':'m2sw-pe8-20261221'})
def read(f):return list(csv.DictReader((root/f).open(encoding='utf-8-sig')))
def save(fig,name):
 fig.tight_layout()
 for ext in ['png','svg','pdf']:
  kwargs={'dpi':180} if ext=='png' else {'metadata':{'Date':None}} if ext=='svg' else {'metadata':{'CreationDate':None,'ModDate':None}}
  fig.savefig(root/'figures'/(name+'.'+ext),**kwargs)
 plt.close(fig)
hist={r['version']:r for r in read('history/results.csv') if r['worker']=='0'}
data={r['version']:r for r in read('results.csv') if r['worker']=='0'}
summary={(r['version'],r['PE_DIM']):r for r in json.loads((root/'port_summary.json').read_text()) if r['worker']==0}
ports=[r for r in read('ports.csv') if r['worker']=='0']
colors=['#24738a','#429b9c','#b97528','#d2a252']
labels=['H1','H3','M1','M2']
fig,axes=plt.subplots(2,2,figsize=(10,6.8))
for j,(dim,rr) in enumerate([(16,[hist[k] for k in ['H1','direct','M1','M2']]),(8,[data[k+'_PE8'] for k in labels])]):
 for i,(key,title) in enumerate([('pv_achieved_ii','PV initiation interval (cycles)'),('pv_latency','PV loop latency (cycles)')]):
  ax=axes[i,j];vals=[int(r[key]) for r in rr]
  bs=ax.bar(labels,vals,color=colors,width=.65)
  ax.bar_label(bs,padding=3,fontsize=9);ax.set_ylim(0,max(vals)*1.18)
  ax.set_title('PE16 · archived' if dim==16 else 'PE8 · new measurements')
  ax.set_ylabel(title);ax.grid(axis='y',alpha=.22);ax.set_axisbelow(True)
save(fig,'figure1_factorial')
if 'M2_SW' in data:
 fig,ax=plt.subplots(figsize=(10,3.9))
 for j,(name,key) in enumerate([('H3 direct (archived)','direct'),('M2 (archived)','M2'),('M2-SW','M2_SW')]):
  x=summary[(key,16)];s=x['states']
  y=2-j
  r=s['partial read'];pe=s['PE call'];wr=s['partial write']
  ax.scatter(r,[y]*len(r),marker='D',color='#006878',s=50,zorder=5)
  ax.barh(y,max(pe)-min(pe)+1,left=min(pe)-.5,height=.32,color='#8cc1d0',alpha=.8)
  ax.scatter(wr,[y]*len(wr),marker='|',s=220,linewidth=2,color='#b66a19',zorder=6)
  ax.text(max(wr)+.7,y,f'F span = {x["F_span"]}\nlast write {max(wr)}',va='center',fontsize=9)
 ax.set_yticks([2,1,0],['H3 direct (archived)','M2 (archived)','M2-SW'])
 ax.set_xlabel('HLS schedule state (not RTL cycle)');ax.set_xlim(0,max(summary[(k,16)]['write_max'] for k in ['direct','M2','M2_SW'])+7)
 ax.set_xticks(range(1,ax.get_xlim()[1].__int__(),2));ax.grid(axis='x',alpha=.2)
 ax.legend(handles=[Line2D([0],[0],marker='D',color='none',markerfacecolor='#006878',label='Partial read'),Line2D([0],[0],color='#8cc1d0',lw=7,label='PE call'),Line2D([0],[0],marker='|',color='#b66a19',lw=0,markersize=12,label='Partial write')],ncol=3,loc='upper center',bbox_to_anchor=(.5,1.2),frameon=False)
 save(fig,'figure2_schedule')
 fig,axes=plt.subplots(2,3,figsize=(13,6.6),sharey=True)
 for j,(pe,names) in enumerate([(16,['M1','M2','M2_SW']),(8,['M1_PE8','M2_PE8','M2_SW_PE8'])]):
  for ax,v in zip(axes[j],names):
   ps=[p for p in ports if p['version']==v and int(p['PE_DIM'])==pe]
   groups=collections.Counter((p['rtl_mux_input'],int(p['last_write_state']),int(p['unique_write_state_count'])) for p in ps)
   for (pin,y,unique),count in groups.items():
    x=int(pin) if pin.isdigit() else 8
    ax.scatter(x,y,s=25+count*5,c=[unique],vmin=1,vmax=15,cmap='viridis',edgecolor='#3b4652',linewidth=.5)
    ax.annotate(f'{count} ({unique})',(x,y),xytext=(0,8),textcoords='offset points',ha='center',fontsize=6.7)
   for p in ps:
    if p['raw_violation']=='YES':
     x=int(p['rtl_mux_input']) if p['rtl_mux_input'].isdigit() else 8
     ax.scatter(x,int(p['last_write_state']),marker='x',color='#b32227',s=85,zorder=5)
   ax.set_title(v+f' · PE{pe}');ax.set_xticks(range(8));ax.set_xlim(-.65,7.65);ax.set_ylim(9,31)
   ax.set_xlabel('Read MUX input · label: ports (states)');ax.grid(axis='y',alpha=.2)
  axes[j,0].set_ylabel('Last partial-write state')
 axes[0,0].legend(handles=[Line2D([0],[0],marker='x',color='#b32227',lw=0,label='Named RAW violation')],loc='upper left',frameon=False,fontsize=8)
 save(fig,'figure3_ports')
errs=[r for r in read('prediction_errors.csv') if r['worker']=='0']
fig,axes=plt.subplots(1,2,figsize=(10.8,4))
for ax,key,title in [(axes[0],'II','PV initiation interval (cycles)'),(axes[1],'PV','PV loop latency (cycles)')]:
 for j,(lab,col) in enumerate([('B0','#af772b'),('B1','#8e9cb1'),('Measured','#08758a')]):
  vals=[]
  for v in labels:
   if lab=='Measured':val=next(r[key+'_actual'] for r in errs if r['version']==v+'_PE8')
   else:val=next(r[key+'_pred'] for r in errs if r['version']==v+'_PE8' and r['model']==lab)
   vals.append(int(val))
  b=ax.bar(np.arange(4)+(j-1)*.24,vals,width=.23,label=lab,color=col)
  ax.bar_label(b,fmt='%d',fontsize=8,padding=2,rotation=90)
 ax.set_xticks(range(4),['H1\nknown','H3\nknown','M1\nheld out','M2\nheld out']);ax.set_ylim(0,ax.get_ylim()[1]*1.2)
 ax.set_ylabel(title);ax.axvline(1.5,ls=':',color='#999');ax.grid(axis='y',alpha=.2)
axes[1].legend(loc='upper left',frameon=False)
save(fig,'figure4_prediction')
