from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
prev=Path(sys.argv[1])
def emit(name,s): (root/'scripts'/name).write_bytes(s.encode())
s=(prev/'bitwise.py').read_text().replace('Path(__file__).resolve().parent','Path(__file__).resolve().parents[1]')
s=s.replace('if length==17:', 'if length in (9,17):')
s=s.replace("  for length in [16,17]:","  for length in [8,9,16,17]:").replace("   for v in versions:","   for v in (['H1_PE8','H3_PE8','M1_PE8','M2_PE8','M2_SW_PE8'] if length<16 else ['M2_HIST','M2_SW']):")
s=s.replace("    phase=('random' if engine=='g++' else 'synth') if length==16 else 'directed'","    if v=='M2_HIST':d=root/'history/PE16/evidence'/(('local_' if engine=='g++' else '')+'M2')\n    phase=('random' if engine=='g++' else 'synth') if length in (8,16) else 'directed'")
emit('bitwise.py',s)
s=(prev/'analyze.py').read_text().replace("Path(__file__).resolve().parent","Path(__file__).resolve().parents[1]").replace("versions=['H1','direct','M1','M2']","versions=['M2_SW','H1_PE8','H3_PE8','M1_PE8','M2_PE8','M2_SW_PE8']").replace("def locate(folder,worker,phase):","def locate(folder,worker,phase,steps):").replace("cells[6]=='384'","cells[6]==str(steps)").replace(" for v in versions:\n"," for v in versions:\n  R=8 if v.endswith('_PE8') else 16\n  N=16*(R+8)\n").replace("'PE=16x16 HEAD_DIM=128 L_MAX=4096'","f'PE={R}x{R} HEAD_DIM=128 L_MAX=4096'").replace("root/v/'src/","root/'src'/v/'src/").replace("locate(report,w,'PV')","locate(report,w,'PV',N)").replace("locate(report,w,'QK')","locate(report,w,'QK',N)").replace("p['steps']==384","p['steps']==N").replace("K=2 if v in ('direct','M2') else 1,worker=w","K=1 if v.startswith(('H1','M1')) else 2,PE_DIM=R,worker=w").replace("pv_pe_calls_source=368","pv_pe_calls_source=16*(R+7)")
emit('analyze.py',s)
emit('summarize_hls.py',(prev/'summarize_hls.py').read_text())
s=(prev/'dependency_model.py').read_text().replace('def run(mapping,k):\n R,W,G=16,8,16','def run(mapping,k,R):\n W,G=8,16').replace("==368 and","==16*(R+W-1) and").replace("'calls':368","'calls':16*(R+W-1),'R':R").replace("run(m,k) for m in ['row','context'] for k in [1,2]","run(m,k,R) for R in [8,16] for m in ['row','context'] for k in [1,2]")
s=s.replace("  assert len({a for a,_ in writes})==len(writes)","""  assert len({a for a,_ in writes})==len(writes)
  if mapping=='context':
   target=[(('partial',bank,c),(g,c,wave-c)) for c in range(W) if 0<=wave-c<R-1]
   target.extend((('completed',bank,c),(g,c,row)) for row,c in valid if row==R-1)
   assert set(target)==set(writes)""")
emit('dependency_model.py',s)
