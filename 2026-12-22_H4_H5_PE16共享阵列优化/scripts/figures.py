"""Render figures using the frozen and measured CSV; all axes describe HLS estimates."""
from pathlib import Path
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
root=Path(__file__).resolve().parents[1]
rows=list(csv.DictReader((root/"comparison.csv").open(encoding="utf-8-sig")))
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False,"svg.hashsalt":"h4h5-20261222","pdf.fonttype":42})
def measured(r):return r["status"]=="measured"
def value(r,key):return float(r[key]) if r.get(key) else np.nan
def save(fig,name):
    fig.tight_layout()
    for ext in ("png","svg","pdf"):
        kwargs={"dpi":180} if ext=="png" else {"metadata":{"Date":None}} if ext=="svg" else {"metadata":{"CreationDate":None,"ModDate":None}}
        fig.savefig(root/"figures"/(name+"."+ext),**kwargs)
    plt.close(fig)
h4=[r for r in rows if r["W"]=="8"]
x=np.arange(len(h4))
fig,ax=plt.subplots(figsize=(10,5))
q=[value(r,"qk_latency") for r in h4];pv=[value(r,"pv_latency") for r in h4]
ax.bar(x-.18,q,.36,label="QK HLS",color="#2a7788");ax.bar(x+.18,pv,.36,label="PV HLS",color="#ae7835")
ax.scatter(x+.18,[value(r,"pred_PV") for r in h4],marker="D",s=42,facecolors="none",edgecolors="#994d2b",label="Frozen PV prediction")
ax.scatter([-.18,.18],[1281,1927],marker="x",color="black",label="Historical H3 RTL phase")
for idx,r in enumerate(h4):
    if r.get("timing_risk")=="over":ax.scatter(idx,value(r,"pv_latency")+50,marker="^",color="red",label="HLS timing risk")
ax.set_xticks(x,[r["id"]+"\nI="+r["I_target"]+", K="+r["K"] for r in h4]);ax.set_ylabel("Cycles per worker and tile pair");ax.legend(frameon=False);ax.grid(axis="y",alpha=.2)
save(fig,"figure1_H4")
fig,axes=plt.subplots(1,3,figsize=(16,4.7))
for i,k,color in [(5,2,"#397b8d"),(2,2,"#a96f37"),(2,4,"#23805b")]:
    grp=sorted([r for r in rows if int(r["I_target"])==i and int(r["K"])==k],key=lambda r:int(r["W"]))
    w=[int(r["W"]) for r in grp]
    if i==5 and k==2:axes[0].plot(w,[value(r,"N_pred") for r in grp],"o-",label="K=2/4, no padding",color="#4b5965")
    axes[1].plot(w,[value(r,"pv_latency") for r in grp],"o-",label=f"I={i}, K={k} HLS",color=color)
    axes[1].plot(w,[value(r,"pred_PV") for r in grp],"D--",mfc="none",label=f"I={i}, K={k} predicted",color=color,alpha=.7)
    axes[2].plot(w,[value(r,"run_static_min") for r in grp],"o-",label=f"I={i}, K={k}",color=color)
    for r in grp:
        if r.get("timing_risk")=="over":axes[1].scatter(int(r["W"]),value(r,"pv_latency"),marker="^",s=70,c="red")
for ax,label in zip(axes,["Control iterations (source count)","PV cycles per worker and tile pair","Static run minimum (HLS cycles)"]):
    ax.set_xticks([8,16,32,64]);ax.set_xlabel("Continuous feature width W");ax.set_ylabel(label);ax.grid(alpha=.2)
axes[0].legend(fontsize=8,frameon=False)
axes[1].legend(fontsize=7,frameon=False,ncol=1)
axes[2].legend(fontsize=8,frameon=False)
save(fig,"figure2_H5")
fig,axes=plt.subplots(1,3,figsize=(14,4.8))
for ax,key,label in zip(axes[:2],("top_LUT","top_FF"),("Estimated top LUT","Estimated top FF")):
    for r in rows:
        if not measured(r):continue
        risk=r["timing_risk"]=="over" or r["resource_risk"]!="within device estimate"
        c="#bd3b38" if risk else "#177a88" if r.get("pareto_phase_area")=="True" else "#8a8f94"
        ax.scatter(value(r,key),value(r,"qk_plus_pv"),marker="^" if risk else "o",s=48,color=c)
        ax.annotate(r["id"],(value(r,key),value(r,"qk_plus_pv")),xytext=(3,4),textcoords="offset points",fontsize=8)
    ax.set_xlabel(label);ax.set_ylabel("QK + PV HLS cycle proxy");ax.grid(alpha=.2)
valid=[r for r in rows if measured(r)]
axes[2].barh([r["id"] for r in valid],[value(r,"top_DSP") for r in valid],color=["#bd3b38" if r["timing_risk"]=="over" else "#177a88" for r in valid])
axes[2].invert_yaxis();axes[2].set_xlabel("Estimated top DSP");axes[2].set_xlim(0,max(value(r,"top_DSP") for r in valid)*1.18)
for y,r in enumerate(valid):axes[2].text(value(r,"top_DSP")+4,y,r["top_DSP"],va="center",fontsize=8)
fig.suptitle("Area / stage-latency trade-off · red triangle: estimate risk · teal: Pareto")
save(fig,"figure3_tradeoff")
