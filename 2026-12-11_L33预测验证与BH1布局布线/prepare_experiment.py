"""Prepare independent projects and compare design files to the original B ZIP."""
from pathlib import Path
import difflib
import hashlib
import shutil
import sys
import zipfile

archive, experiment, baseline_zip = map(Path, sys.argv[1:])
sources = {version: archive / f"{version}_L17_RTL" for version in ("B", "H1")}

def design_files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for subdir in ("include", "src") for p in (root / subdir).rglob("*")
            if p.is_file()}

baseline = design_files(sources["B"])
with zipfile.ZipFile(baseline_zip) as z:
    archived = {name.removeprefix("B_4bc3ca3/"): z.read(name)
                for name in z.namelist()
                if name.startswith(("B_4bc3ca3/include/", "B_4bc3ca3/src/"))
                and not name.endswith("/")}
assert baseline == archived, "B design tree differs from the original ZIP"
h1 = design_files(sources["H1"])
assert baseline.keys() == h1.keys()
changes = [name for name in baseline if baseline[name] != h1[name]]
assert changes == ["src/stream/split_d/split_d_controller.cpp"], changes
changed = changes[0]
patch = difflib.unified_diff(baseline[changed].decode().splitlines(True),
                             h1[changed].decode().splitlines(True),
                             fromfile="B/" + changed, tofile="H1/" + changed)
(experiment / "H1_vs_B.patch").write_text("".join(patch), encoding="utf-8", newline="\n")
test = Path("tests/stream/test_fsa_stream_split_d.cpp")
tb = (sources["B"] / test).read_bytes()
assert (sources["H1"] / test).read_bytes() == tb
tb = tb.decode().replace("\r\n", "\n")
old = '"rtl-tile", (unsigned)FSA_RTL_TIMELINE_LENGTH, false, 20261129,'
assert tb.count(old) == 1
tb = tb.replace(old, '"rtl-tile", 33U, FSA_L33_CAUSAL != 0, 20261129,')
for version, source in sources.items():
    manifest = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                       for name, data in sorted(design_files(source).items()))
    (experiment / f"{version}_design.sha256").write_text(manifest, encoding="ascii", newline="\n")
    for causal in (0, 1):
        dest = experiment / f"{version}_c{causal}"
        for name in ("include", "src", "tests", "hls"):
            subdir = source / name
            shutil.copytree(subdir, dest / name, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("build", "*_build"))
        (dest / test).write_text(tb, encoding="utf-8", newline="\n")
        flow = dest / "hls/fsa_stream_split_d/run_hls.tcl"
        text = flow.read_text(encoding="utf-8")
        assert text.count(" -DFSA_RTL_TIMELINE_ONE_TILE=1") == 1
        text = text.replace(" -DFSA_RTL_TIMELINE_ONE_TILE=1",
                            f" -DFSA_RTL_TIMELINE_ONE_TILE=1 -DFSA_L33_CAUSAL={causal}")
        for switch in ("RUN_CSIM", "RUN_COSIM", "EXPORT_IP"):
            text = text.replace(f"set {switch} 1", f"set {switch} 0", 1)
        flow.write_text(text, encoding="utf-8", newline="\n")
        assert design_files(dest) == design_files(source)
print(f"B archive matches all {len(baseline)} design files. H1 changes only {changed}.")
