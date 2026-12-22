from pathlib import Path
import hashlib, shutil, difflib, json, sys
root=Path(__file__).resolve().parent
handoff,ref=map(Path,sys.argv[1:3])
versions={'H1':ref/'H1','direct':ref/'direct','M1':handoff/'M1','M2':handoff/'M2'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(v,folder):
 expected={f:d for d,f in (x.split(maxsplit=1) for x in (root/(v+'_design.sha256')).read_text().splitlines())}
 actual={p.relative_to(folder).as_posix():sha(p) for name in ('include','src') for p in (folder/name).rglob('*') if p.is_file()}
 assert actual==expected,(v,actual.keys()-expected.keys(),expected.keys()-actual.keys(),[k for k in expected.keys()&actual.keys() if expected[k]!=actual[k]])
 return actual
original={v:verify(v,d) for v,d in versions.items()}
controller='src/stream/split_d/split_d_controller.cpp'
for v,expected in [('M1','ce387c6c7a395634f40b9add1d16f548dc342208583398ad9632a7872f999229'),('M2','6894881c2ff9a902d1109085c5776831010e7c185a3770a6632e1eca92126db8')]:
 assert original[v][controller]==expected
changes={}
for before,after in [('H1','M1'),('direct','M2')]:
 assert original[before].keys()==original[after].keys()
 changed=[k for k in original[before] if original[before][k]!=original[after][k]]
 assert changed==[controller],changed
 a=(versions[before]/controller).read_text(encoding='utf-8')
 b=(versions[after]/controller).read_text(encoding='utf-8')
 (root/(after+'_verified.patch')).write_bytes(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),before+'/'+controller,after+'/'+controller)).encode())
 changes[after]=changed
tb='tests/stream/test_fsa_stream_split_d.cpp'
for v,folder in versions.items():
 for f in [tb,'hls/fsa_stream_split_d/run_hls.tcl','hls/fsa_stream_split_d/run_regression.tcl']:
  assert (folder/f).read_bytes()==(versions['H1']/f).read_bytes(),(v,f)
 dest=root/v
 for f in ('include','src','tests','hls/fsa_stream_split_d'):
  shutil.copytree(folder/f,dest/f,ignore=shutil.ignore_patterns('build*','.*'))
 for f in ('validate_local_wsl.sh',):
  shutil.copyfile(folder/f,dest/f)
 verify(v,dest)
 # Add identical instrumentation inside original testbench's fixed-input branch.
 f=dest/tb
 s=f.read_bytes()
 marker=b'        std::uint64_t output_hash = 14695981039346656037ULL;'
 assert s.count(marker)==1
 s=s.replace(marker,b'''        std::cout << "[mm-check] status=0 guard=16 PASS" << std::endl;
        for(unsigned word=0; word<output_words; ++word){
            std::cout << "[mm-word] " << std::dec << word << " "
                << std::hex << o_memory[word].to_uint64() << std::dec << "\\n";
        }
        const dma_word_t* mm_inputs[3] = {q_memory, k_memory, v_memory};
        for(int input=0; input<3; ++input){
            for(unsigned word=0; word<length*(unsigned)QKV_WORDS_PER_TOKEN; ++word){
                std::cout << "[mm-input] " << input << " " << std::dec << word << " "
                    << std::hex << mm_inputs[input][word].to_uint64() << std::dec << "\\n";
            }
        }
'''+marker)
 f.write_bytes(s)
 for name in ['run_hls','run_regression']:
  t=dest/'hls/fsa_stream_split_d'/(name+'.tcl')
  content=t.read_text().replace('set RUN_COSIM 1','set RUN_COSIM 0').replace('set EXPORT_IP 1','set EXPORT_IP 0')
  t.write_bytes(content.encode())
  if name=='run_hls':
   (t.parent/'run_directed.tcl').write_bytes(content.replace('"build"','"build_directed"').replace('\ncsynth_design\n','\n# CSim only.\n').encode())
 verify(v,dest)
 print(v,len(original[v]),original[v][controller],sha(dest/tb))
(root/'evidence/source_audit.json').write_bytes(json.dumps({'source':{v:str(d) for v,d in versions.items()},'changes':changes,'hashes':original},indent=2).encode())
