"""Pure predictor. The only file input is an explicit list of H1 calibrations."""
import json,sys,math
ceil=math.ceil
def predict(b):
 R,D,W,L=b['R'],b['D'],b['W'],b['L']
 g,s,m=ceil(D/W),R+W,ceil(L/R)
 p=m*(m+1)//2 if b['causal'] else m*m
 i,f=b['ipe'],b['F']
 c=b['pv']-(g*s-1)*b['ii']
 rows=[]
 for k in range(1,5):
  n=ceil(g/k)*k*s
  lower=max(i,ceil(f/k),b.get('resource_floor',1))
  # HLS 200-875 on the shared function in A and potentially H1 of this tier.
  # Assume uniform periodic accepts for II shorter than pipeline depth.
  point=ceil(lower/i)*i if lower<f and i>1 else lower
  ii=point if k>1 else b['ii']
  pv=(n-1)*ii+c
  saved=p*(b['pv']-pv)
  rows.append(dict(target=b['target'],L=L,causal=b['causal'],K=k,P=p,N=n,E=n-g*s,issues=g*(s-1),updates=D,
   Ksat=ceil(f/i),lb=lower,ii=ii,C=c,pv=pv,qk=b['qk'],saved=saved,req=b['req']-saved))
 for r in rows:
  r['model']=min(rows,key=lambda x:x['req'])['K']
  r['ii_only']=min(rows,key=lambda x:x['ii'])['K']
  r['ties']=[x['K'] for x in rows if x['req']==min(t['req'] for t in rows)]
 return rows
if __name__=='__main__':
 print(json.dumps([r for b in json.load(open(sys.argv[1],encoding='utf-8')) for r in predict(b)],indent=2))
