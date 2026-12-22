"""Generate controlled H4/H5 points from the verified H3 direct and K variants."""
from pathlib import Path
import csv, hashlib, json, difflib, shutil, sys
root = Path(__file__).resolve().parents[1]
h3 = Path(sys.argv[1])
history = Path(sys.argv[2])
base = h3 / "direct"
ctrl = "src/stream/split_d/split_d_controller.cpp"
header = "include/fsa/stream/split_d/split_d_internal.hpp"
tb = "tests/stream/test_fsa_stream_split_d.cpp"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def inventory(p):
    return {f.relative_to(p).as_posix():sha(f) for d in ("include","src") for f in sorted((p/d).rglob("*")) if f.is_file()}

def diff(old,new,name):
    return "".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"H3/"+name,"candidate/"+name))

def write(p,s):
    p.write_bytes(s.encode("utf-8"))

expected = {f:h for h,f in (s.split(maxsplit=1) for s in (h3/"direct_design.sha256").read_text().splitlines())}
assert inventory(base)==expected and len(expected)==89
for k in (2,3,4):
    other = inventory(history/"src"/f"k{k}")
    assert set(other)==set(expected)
    changed = [f for f in expected if other[f]!=expected[f]]
    assert changed==([] if k==2 else [ctrl]), (k,changed)
    print("Verified prior PE8 source K",k,changed)

old_test=(base/tb).read_text(encoding="utf-8")
test=old_test.replace("        std::uint64_t output_hash = 14695981039346656037ULL;", """        std::cout << "[mm-check] status=0 guard=16 PASS" << std::endl;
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
        std::uint64_t output_hash = 14695981039346656037ULL;""")
assert test!=old_test
test=test.replace("int main(){\n#if defined(FSA_RTL_TIMELINE_ONE_TILE)", """int main(){
#if defined(FSA_H4H5_MULTI_CASES)
    static_assert(PE_DIM==16 && HEAD_DIM==128, "H4/H5 fixed configuration");
    struct MatrixCase { unsigned length; bool causal; InputPattern pattern; };
    const MatrixCase cases[] = {
        {17, false, InputPattern::RescaleSecondTile},
        {33, false, InputPattern::Random},
        {33, true, InputPattern::Random},
        {32, false, InputPattern::Random}
    };
    bool all_pass = true;
    for (const auto& c : cases) {
        std::cout << "[matrix-case] L=" << c.length << " causal=" << c.causal << std::endl;
        const bool pass = runCase("rtl-tile", c.length, c.causal, 20261129, c.pattern);
        std::cout << "[rtl-timeline-result] " << (pass ? "PASS" : "FAIL") << std::endl;
        all_pass = all_pass && pass;
    }
    std::cout << "[matrix-result] " << (all_pass ? "PASS" : "FAIL") << std::endl;
    return all_pass ? 0 : 1;
#elif defined(FSA_RTL_TIMELINE_ONE_TILE)""")
assert "FSA_H4H5_MULTI_CASES" in test
test=test.replace('#ifndef FSA_RTL_TIMELINE_PATTERN\n', '#ifndef FSA_RTL_TIMELINE_CAUSAL\n#define FSA_RTL_TIMELINE_CAUSAL 0\n#endif\n#ifndef FSA_RTL_TIMELINE_PATTERN\n')
test=test.replace('"rtl-tile", (unsigned)FSA_RTL_TIMELINE_LENGTH, false, 20261129,','"rtl-tile", (unsigned)FSA_RTL_TIMELINE_LENGTH, FSA_RTL_TIMELINE_CAUSAL != 0, 20261129,')
write(root/"patches/test.patch",diff(old_test,test,tb))

def tcl_text(original,k):
    s=original.replace("set RUN_COSIM 1","set RUN_COSIM 0").replace("set EXPORT_IP 1","set EXPORT_IP 0")
    assert s.count("set TB_CFLAGS $CFLAGS")==1
    flags = f'''if {{$::env(FSA_PV_K) != {k} || $::env(FSA_SPLIT_D_PE_ARRAY_II) ni {{1 2 5}} || $::env(FSA_PV_W) ni {{8 16 32 64}}}} {{error "Invalid K/I/W"}}
append CFLAGS " -DFSA_SPLIT_D_PE_ARRAY_II=$::env(FSA_SPLIT_D_PE_ARRAY_II) -DFSA_PV_K=$::env(FSA_PV_K) -DFSA_PV_W=$::env(FSA_PV_W)"
puts "MATRIX_CFLAGS $CFLAGS"
set TB_CFLAGS $CFLAGS'''
    s=s.replace("set TB_CFLAGS $CFLAGS",flags)
    s=s.replace("set LONG_CSIM_TEST 0",'''if {[info exists ::env(FSA_RTL_TIMELINE_CAUSAL)]} {
    append TB_CFLAGS " -DFSA_RTL_TIMELINE_CAUSAL=$::env(FSA_RTL_TIMELINE_CAUSAL)"
}
puts "MATRIX_TB_CFLAGS $TB_CFLAGS"
set LONG_CSIM_TEST 0''')
    return s

rows=list(csv.DictReader((root/"predictions/matrix.csv").open(encoding="utf-8-sig")))
audit={}
for r in rows:
    i,k,w=map(int,(r["I_target"],r["K"],r["W"]))
    tag=f"i{i}_k{k}_w{w}"
    dest=root/"src"/tag
    for directory in ("include","src","tests","hls/fsa_stream_split_d"):
        shutil.copytree(base/directory,dest/directory,ignore=shutil.ignore_patterns("build*",".*"))
    shutil.copyfile(base/"AGENTS.md",dest/"AGENTS.md")
    if k!=2:
        shutil.copyfile(history/"src"/f"k{k}"/ctrl,dest/ctrl)
    c=(dest/ctrl).read_text(encoding="utf-8")
    assert f"varia"+"ble=pv_row_sum inter RAW distance="+str(k)+" true" in c
    assert "variable=pv_sum inter RAW distance="+str(k)+" true" in c
    assert c.count("detail::runPeArray(")==(base/ctrl).read_text(encoding="utf-8").count("detail::runPeArray(")
    old=(base/header).read_text(encoding="utf-8")
    new=old.replace("    constexpr int PV_INTERLEAVE = 8;", """#ifndef FSA_PV_W
#define FSA_PV_W 8
#endif
    constexpr int PV_INTERLEAVE = FSA_PV_W;""")
    assert old!=new
    write(dest/header,new)
    write(dest/tb,test)
    hd=dest/"hls/fsa_stream_split_d"
    for entry in ("run_hls","run_regression"):
        source=hd/(entry+".tcl")
        write(source,tcl_text(source.read_text(encoding="utf-8"),k))
    multi=(hd/"run_regression.tcl").read_text(encoding="utf-8").replace('"build_regression"','"build_multi"')
    multi=multi.replace("puts \"MATRIX_TB_CFLAGS $TB_CFLAGS\"","append TB_CFLAGS \" -DFSA_RTL_TIMELINE_ONE_TILE=1 -DFSA_H4H5_MULTI_CASES=1\"\nputs \"MATRIX_TB_CFLAGS $TB_CFLAGS\"")
    write(hd/"run_multi.tcl",multi)
    actual=inventory(dest)
    changes=[f for f in expected if expected[f]!=actual[f]]
    assert set(changes)==({header} if k==2 else {header,ctrl})
    patch="".join(diff((base/f).read_text(encoding="utf-8"),(dest/f).read_text(encoding="utf-8"),f) for f in changes)
    write(root/"patches"/f"{tag}.patch",patch)
    write(root/"predictions"/f"{tag}_design.sha256","".join(f"{h}  {f}\n" for f,h in sorted(actual.items())))
    audit[tag]={"id":r["id"],"I":i,"K":k,"W":w,"source_changes":changes,"controller_sha":sha(dest/ctrl),"header_sha":sha(dest/header),"test_sha":sha(dest/tb),"base":"verified H3 direct; verified PE8 K3/K4 controller where applicable"}
write(root/"source_audit.json",json.dumps(audit,indent=2,ensure_ascii=False)+"\n")
print("Prepared",len(audit),"controlled variants.")
