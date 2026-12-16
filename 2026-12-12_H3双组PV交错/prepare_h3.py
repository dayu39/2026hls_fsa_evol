"""Create source copies from the archived H1 and preserve byte-level provenance."""
import difflib
import hashlib
from pathlib import Path
import shutil

root = Path(__file__).resolve().parent
archive = root.parent / "2026-12-01_H2多Tile与H1提前累加"
l33 = root.parent / "2026-12-11_L33预测验证与BH1布局布线"
base = archive / "H1"
rel = Path("src/stream/split_d/split_d_controller.cpp")


def design_hashes(tree):
    return {
        p.relative_to(tree).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for directory in ("src", "include")
        for p in sorted((tree / directory).rglob("*")) if p.is_file()
    }


expected = {}
for line in (l33 / "H1_design.sha256").read_text().splitlines():
    digest, name = line.split("  ", 1)
    expected[name] = digest
assert design_hashes(base) == expected, "H1 source does not match the accepted archive"
original = (base / rel).read_text(encoding="utf-8")
a = original.index("            // PV每组保留8个独立feature上下文")
b = original.index("            for(int col=0; col<QUERY_BLOCK_COLS; ++col){\n                #pragma HLS UNROLL\n                if(tile_has_value[col])", a)
pv = original[a:b]

for name in ("H1", "direct", "fixed"):
    project = root / name
    shutil.copytree(base, project, ignore=shutil.ignore_patterns(
        "build", "build_regression", ".git", "*.tar.gz"))
    if name != "H1":
        fixed = name == "fixed"
        header = """            // Each pair advances A and B alternately through one shared PE array.
            // An unpaired feature group uses A; B's empty steps have no side effects.
            constexpr int pv_wave_operations = PE_DIM+detail::PV_INTERLEAVE-1;
            constexpr int pv_group_operations = pv_wave_operations+1;
            constexpr int pv_groups =
                (HEAD_DIM+detail::PV_INTERLEAVE-1)/detail::PV_INTERLEAVE;
            constexpr int pv_pairs = (pv_groups+1)/2;
"""
        if fixed:
            for bank in ("a", "b"):
                header += f"""            acc_t pv_row_sum_{bank}[PE_DIM][QUERY_BLOCK_COLS]{{}};
            acc_t pv_sum_{bank}[detail::PV_INTERLEAVE][QUERY_BLOCK_COLS]{{}};
            #pragma HLS ARRAY_PARTITION variable=pv_row_sum_{bank} complete dim=0
            #pragma HLS ARRAY_PARTITION variable=pv_sum_{bank} complete dim=0
"""
        else:
            header += """            acc_t pv_row_sum[2][PE_DIM][QUERY_BLOCK_COLS]{};
            acc_t pv_sum[2][detail::PV_INTERLEAVE][QUERY_BLOCK_COLS]{};
            #pragma HLS ARRAY_PARTITION variable=pv_row_sum complete dim=0
            #pragma HLS ARRAY_PARTITION variable=pv_sum complete dim=0
"""
        header += """            int pv_pair = 0;
            int pv_group_operation = 0;
            h3_pv_steps: for(int operation=0;
                    operation<pv_pairs*2*pv_group_operations; ++operation){
                #pragma HLS PIPELINE II=1
                #pragma HLS DEPENDENCE variable=output_acc inter false
                // The next operation in this bank issues two iterations later.
                // This includes the wave-to-cleanup edge. The first wave of
                // a new group starts at row zero, so stale sums are never read.
"""
        for state in ("pv_row_sum", "pv_sum"):
            for var in (f"{state}_a", f"{state}_b") if fixed else (state,):
                header += f"                #pragma HLS DEPENDENCE variable={var} inter RAW distance=2 true\n"
        header += """                const int bank = operation & 1;
                const int feature_base = (2*pv_pair+bank)*detail::PV_INTERLEAVE;
                const int remaining_features = HEAD_DIM-feature_base;
                const int active_contexts =
                    remaining_features<detail::PV_INTERLEAVE
                        ? remaining_features : detail::PV_INTERLEAVE;

"""
        begin = pv.index("                // The previous wave")
        end = pv.index("                ++pv_group_operation;")
        body = pv[begin:end].replace(
            "if(pv_group_operation<pv_wave_operations){",
            "if(active_contexts>0 && pv_group_operation<pv_wave_operations){")
        if fixed:
            body = body.replace("pv_sum[completed_context][col];",
                                "bank == 0 ? pv_sum_a[completed_context][col]\n"
                                "                                              : pv_sum_b[completed_context][col];")
            body = body.replace("accZero() : pv_row_sum[row][col];",
                                "accZero() : (bank == 0 ? pv_row_sum_a[row][col]\n"
                                "                                                          : pv_row_sum_b[row][col]);")
            old = """                                if(row+1<PE_DIM){
                                    pv_row_sum[row+1][col] =
                                        pe_result[row][col].out_accType;
                                }else{
                                    pv_sum[context][col] =
                                        pe_result[row][col].out_accType;
                                }"""
            new = """                                const acc_t result = pe_result[row][col].out_accType;
                                if(row+1<PE_DIM){
                                    if(bank==0){
                                        pv_row_sum_a[row+1][col] = result;
                                    }else{
                                        pv_row_sum_b[row+1][col] = result;
                                    }
                                }else if(bank==0){
                                    pv_sum_a[context][col] = result;
                                }else{
                                    pv_sum_b[context][col] = result;
                                }"""
            assert body.count(old) == 1
            body = body.replace(old, new)
        else:
            body = body.replace("pv_sum[", "pv_sum[bank][").replace("pv_row_sum[", "pv_row_sum[bank][")
        tail = """                if(bank==1){
                    ++pv_group_operation;
                    if(pv_group_operation==pv_group_operations){
                        pv_group_operation = 0;
                        ++pv_pair;
                    }
                }
            }

"""
        changed = original[:a] + header + body + tail + original[b:]
        original_bytes = (base / rel).read_bytes()
        if b"\r\n" in original_bytes:
            (project / rel).write_bytes(changed.replace("\n", "\r\n").encode())
        else:
            (project / rel).write_bytes(changed.encode())
        diff = difflib.unified_diff(original.splitlines(True), changed.splitlines(True),
                                    fromfile="H1/" + rel.as_posix(), tofile=name + "/" + rel.as_posix())
        (root / f"{name}_vs_H1.patch").write_text("".join(diff), encoding="utf-8", newline="\n")
    hashes = design_hashes(project)
    changed_files = [path for path in hashes if hashes[path] != expected[path]]
    assert changed_files == ([] if name == "H1" else [rel.as_posix()])
    (root / f"{name}_design.sha256").write_text(
        "".join(f"{digest}  {path}\n" for path, digest in sorted(hashes.items())),
        encoding="ascii", newline="\n")

print("Verified H1 source and wrote H1/direct/fixed with controller-only design changes.")
