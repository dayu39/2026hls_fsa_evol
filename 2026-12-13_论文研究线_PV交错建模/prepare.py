from pathlib import Path as P
import shutil,re,difflib,hashlib
h=P('../2026-12-12_H3双组PV交错')
for k in range(1,5):
 v='H1' if k==1 else 'direct'
 d=P('src')/f'k{k}'
 for f in ('include','src','tests','hls/fsa_stream_split_d'):
  shutil.copytree(h/v/f,d/f,ignore=shutil.ignore_patterns('build*'))
 for line in (h/f'{v}_design.sha256').read_text().splitlines():
  sha,rel=line.split()
  assert hashlib.sha256((d/rel).read_bytes()).hexdigest()==sha
 p=d/'src/stream/split_d/split_d_controller.cpp'
 if k>=3:
  old=p.read_text(encoding='utf-8')
  s=old.replace('Each pair advances A and B alternately through one shared PE array.', 'K banks advance in order on one shared PE array.').replace("An unpaired feature group uses A; B's empty steps have no side effects.",'The final batch retains empty slots without PE calls or writes.')
  s=s.replace('constexpr int pv_pairs = (pv_groups+1)/2;',f'''constexpr int banks = FSA_PV_K;
            static_assert(banks=={k}, "RAW distance must match compiled K");
            constexpr int pv_batches = (pv_groups+banks-1)/banks;''').replace('[2][PE_DIM]','[banks][PE_DIM]').replace('[2][detail::PV_INTERLEAVE]','[banks][detail::PV_INTERLEAVE]')
  s=s.replace('pv_pairs*2*','pv_batches*banks*').replace('pv_pair','pv_batch').replace('two iterations later','K iterations later').replace('distance=2 true',f'distance={k} true').replace('operation & 1','operation % banks').replace('2*pv_batch','banks*pv_batch').replace('if(bank==1)','if(bank==banks-1)')
  assert s.count(f'distance={k} true')==2 and s.count('[banks]')==2
  p.write_bytes(s.encode())
  P(f'direct_to_k{k}.patch').write_bytes(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),'direct/controller',f'k{k}/controller')).encode())
 for name in ['run_hls','run_regression']:
  t=d/'hls/fsa_stream_split_d'/(name+'.tcl')
  txt=t.read_text().replace('set RUN_COSIM 1','set RUN_COSIM 0').replace('set EXPORT_IP 1','set EXPORT_IP 0')
  t.write_bytes(txt.replace('set TB_CFLAGS $CFLAGS',r'''if {$::env(FSA_PV_K) != @K@ || $::env(FSA_SPLIT_D_PE_ARRAY_II) ni {2 3 4 5 8 10}} {error "Invalid K or II"}
append CFLAGS " -DFSA_SPLIT_D_PE_ARRAY_II=$::env(FSA_SPLIT_D_PE_ARRAY_II) -DFSA_PV_K=$::env(FSA_PV_K)"
puts "PAPER_FLAGS $CFLAGS"
set TB_CFLAGS $CFLAGS'''.replace('@K@',str(k))).encode())
 t=d/'tests/stream/test_fsa_stream_split_d.cpp'
 assert b'PE_DIM==16 && HEAD_DIM==128,' in t.read_bytes()
 t.write_bytes(t.read_bytes().replace(b'static_assert(PE_DIM==16 && HEAD_DIM==128,',b'static_assert(PE_DIM==8 && HEAD_DIM==128,'))
for f in ['summarize_hls.py','analyze_h3.py','capture_h3.tcl','retarget_test.py','replay_case.sh']:
 shutil.copy(h/f,P(f))
p=P('retarget_test.py')
p.write_bytes(p.read_text().replace('("InputPattern::RescaleSecondTile" if length == 17 else "InputPattern::Random")','"InputPattern::Random"').encode())
p=P('capture_h3.tcl')
s=p.read_text()
s=s[:s.index('    if {[string first h3')]+'''    foreach scope [list $qk $pv] {
        foreach pat {*grp_runPeArray*_ap_* bank* *bank_* pv_group_operation* operation_* ap_enable_reg_pp0_iter* ap_CS_fsm_pp0_stage* ap_block_pp0_stage*_11001 and_ln*} {
            foreach signal [get_objects -quiet $scope/$pat] {
                puts "EXTRA $signal"
                log_vcd $signal
            }
        }
    }
}
run all
close_vcd
quit
'''
p.write_bytes(s.encode())
p=P('replay_case.sh')
s=p.read_text()
s=s[:s.index('if [[ $variant == H1')]+'''solution="$root/work/$variant/hls/fsa_stream_split_d/build/solution1"
test "$(cat "$root/evidence/$variant/hls.status")" = 0
'''+s[s.index('cp -a --reflink'):]
p.write_bytes(s.encode())
