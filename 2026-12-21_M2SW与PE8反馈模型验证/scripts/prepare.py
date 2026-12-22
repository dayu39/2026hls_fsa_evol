from pathlib import Path
import hashlib,shutil,difflib,json,csv,datetime,sys
root=Path(__file__).resolve().parents[1]
prev=Path(sys.argv[1])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(folder):return {p.relative_to(folder).as_posix():sha(p) for d in ['include','src'] for p in sorted((folder/d).rglob('*')) if p.is_file()}
versions={'M2_SW':('M2',16),'H1_PE8':('H1',8),'H3_PE8':('direct',8),'M1_PE8':('M1',8),'M2_PE8':('M2',8),'M2_SW_PE8':('M2',8)}
controller='src/stream/split_d/split_d_controller.cpp'
tb='tests/stream/test_fsa_stream_split_d.cpp'
orig='''                    for(int row=0; row<PE_DIM; ++row){
                        #pragma HLS UNROLL
                        const int context = wave-row;
                        if(context>=0 && context<active_contexts){
                            for(int col=0; col<QUERY_BLOCK_COLS; ++col){
                                #pragma HLS UNROLL
                                if(row+1<PE_DIM){
                                    pv_partial_sum[bank][context][col] =
                                        pe_result[row][col].out_accType;
                                }else{
                                    pv_sum[bank][context][col] =
                                        pe_result[row][col].out_accType;
                                }
                            }
                        }
                    }'''
new='''                    // Select the physical source for each fixed context, then
                    // commit its in-flight partial sum at one source write site.
                    for(int context=0; context<detail::PV_INTERLEAVE; ++context){
                        #pragma HLS UNROLL
                        const int row = wave-context;
                        if(context<active_contexts && row>=0 && row<PE_DIM-1){
                            for(int col=0; col<QUERY_BLOCK_COLS; ++col){
                                #pragma HLS UNROLL
                                pv_partial_sum[bank][context][col] =
                                    pe_result[row][col].out_accType;
                            }
                        }
                    }
                    // Keep the original final-row condition and destination.
                    for(int row=0; row<PE_DIM; ++row){
                        #pragma HLS UNROLL
                        const int context = wave-row;
                        if(context>=0 && context<active_contexts){
                            for(int col=0; col<QUERY_BLOCK_COLS; ++col){
                                #pragma HLS UNROLL
                                if(row+1==PE_DIM){
                                    pv_sum[bank][context][col] =
                                        pe_result[row][col].out_accType;
                                }
                            }
                        }
                    }'''
audits={}
for v,(base,r) in versions.items():
 source=prev/base
 actual=inventory(source)
 expected={f:h for h,f in (s.split(maxsplit=1) for s in (prev/(base+'_design.sha256')).read_text().splitlines())}
 assert actual==expected,(base,'stale')
 dest=root/'src'/v
 for d in ['include','src','tests','hls/fsa_stream_split_d']:
  shutil.copytree(source/d,dest/d,ignore=shutil.ignore_patterns('build*','.*'))
 f=dest/controller
 before=f.read_text(encoding='utf8')
 if v.startswith('M2_SW'):
  assert before.count(orig)==1
  after=before.replace(orig,new)
  f.write_bytes(after.encode())
  (root/'patches'/(v+'_vs_M2.patch')).write_bytes(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),'M2/'+controller,v+'/'+controller)).encode())
 f=dest/tb
 if r==8:
  s=f.read_bytes()
  assert s.count(b'static_assert(PE_DIM==16 && HEAD_DIM==128,')==1
  f.write_bytes(s.replace(b'static_assert(PE_DIM==16 && HEAD_DIM==128,',b'static_assert(PE_DIM==8 && HEAD_DIM==128,'))
 new_inventory=inventory(dest)
 changes=[k for k in actual if actual[k]!=new_inventory[k]]
 assert changes==([controller] if v.startswith('M2_SW') else []),(v,changes)
 (root/(v+'_design.sha256')).write_bytes(''.join(h+'  '+p+'\n' for p,h in sorted(new_inventory.items())).encode())
 audits[v]=dict(base=base,PE_DIM=r,K=1 if v.startswith(('H1','M1')) else 2,changes=changes,controller_sha=new_inventory[controller],tb_sha=sha(f))
 print(v,audits[v])
(root/'source_audit.json').write_bytes(json.dumps(audits,indent=2).encode())
# Freeze from stated equations, no new HLS artifacts read.
rows=[]
for v,F,K,known in [('H1_PE8',10,1,'historical'),('H3_PE8',10,2,'historical'),('M1_PE8',16,1,'held-out'),('M2_PE8',16,2,'held-out')]:
 b0=max(5,(F+K-1)//K); b1=10 if 5<b0<10 else b0
 rows.append(dict(version=v,category=known,R=8,W=8,D=128,K=K,Ipe=5,F=F,C=F+1,N=256,B0_II=b0,B0_PV=255*b0+F+1,B1_II=b1,B1_PV=255*b1+F+1))
assert [r['B0_PV'] for r in rows]==[2561,1286,4097,2057]
assert [r['B1_PV'] for r in rows]==[2561,1286,4097,2567]
with (root/'predictions/predictions.csv').open('w',newline='',encoding='utf8') as f:
 writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
(root/'predictions/time.txt').write_bytes((datetime.datetime.now().astimezone().isoformat()+'\n').encode())
