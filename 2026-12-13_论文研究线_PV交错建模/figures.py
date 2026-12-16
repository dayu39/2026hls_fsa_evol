import csv,os
from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
mpl.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.hashsalt':'fsa-paper-1','figure.dpi':150})
def rows(name):return list(csv.DictReader(open(name+'.csv',encoding='utf-8-sig')))
d=Path('figures')
d.mkdir(exist_ok=True)
s=rows('selection')
points=rows('results')
def label(r):return {'A':'A · calibration','B':'B · development','C':'C · held out','C2':'C2 · held out'}[r['batch']]+'\nPE target II '+r['target']
def save(fig,n):
 fig.tight_layout()
 fig.savefig(d/(n+'.svg'),metadata={'Date':None})
 fig.savefig(d/(n+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
 fig.savefig(d/(n+'.png'),dpi=180)
 plt.close(fig)
for p,a,title,file in [('lb','actual_ii','PV initiation interval (cycles)','ii'),('req','actual_req','Top-level request (cycles)','cycles')]:
 fig,axes=plt.subplots(1,len(s),figsize=(3.35*len(s),3.7),sharey=True,squeeze=False)
 for ax,r in zip(axes[0],s):
  x=[z for z in points if z['target']==r['target'] and z['L']=='8']
  for field,fmt,col,lab in [(p,'o--','#c36610','Bound' if p=='lb' else 'Prediction'),(a,'x-','#00647a','Measured')]:
   ax.plot([int(z['K']) for z in x],[int(z[field]) for z in x],fmt,color=col,label=lab,lw=1.65,ms=8,mfc='white')
  ax.set(xticks=[1,2,3,4],xlabel='Interleaved groups K',title=label(r))
  ax.grid(axis='y',alpha=.25)
 axes[0,0].set_ylabel(title)
 fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',ncol=2,frameon=False)
 fig.tight_layout(rect=(0,0,1,.87));fig.set_layout_engine('none')
 fig.subplots_adjust(top=.74)
 fig.savefig(d/(file+'.svg'),metadata={'Date':None})
 fig.savefig(d/(file+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
 fig.savefig(d/(file+'.png'),dpi=180)
 plt.close(fig)
fig,ax=plt.subplots(figsize=(11,4))
for j,(key,lab,col) in enumerate(zip(['H1','fixed2','ii_only','model'],['H1','Fixed K=2','Predicted II only','Model'],['#536582','#c36610','#3377ad','#007464'])):
 y=[100*float(r[key+'_loss']) for r in s]
 bars=ax.bar([a+(j-1.5)*.21 for a in range(len(s))],y,.19,color=col,label=lab)
 ax.bar_label(bars,fmt='%.1f',padding=3,fontsize=8)
ax.set(xticks=range(len(s)),xticklabels=[label(r) for r in s],ylabel='Selection loss (%)')
ax.set_ylim(0,max(1,ax.get_ylim()[1]*1.2))
ax.legend(ncol=4,loc='lower center',bbox_to_anchor=(.5,1),frameon=False)
save(fig,'loss')
