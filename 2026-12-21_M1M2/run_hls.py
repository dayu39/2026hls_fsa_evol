"""PE16/head128 CSim + CSynth. Run in a fresh short ASCII directory on Windows."""
import hashlib, os, shutil, subprocess, sys
from pathlib import Path

root = Path(__file__).absolute().parent
env = dict(os.environ, FSA_SPLIT_D_PE_DIM="16", FSA_SPLIT_D_HEAD_DIM="128",
           FSA_MAX_SEQUENCE_LENGTH="4096", FSA_SPLIT_D_LONG_CSIM_TEST="0",
           FSA_RTL_TIMELINE_LENGTH="16", FSA_RTL_TIMELINE_PATTERN="0",
           RUN_CSIM="1", RUN_COSIM="0", EXPORT_IP="0")
tool = os.environ.get("VITIS_RUN") or shutil.which("vitis-run")
if not tool:
    sys.exit("Set VITIS_RUN to the Vitis 2024.2 vitis-run executable")
for v in sys.argv[1:] or ["M1","M2"]:
    if v not in ("M1","M2"):
        sys.exit("Expected M1 or M2")
    folder = root / v
    for line in (root / (v+"_design.sha256")).read_text().splitlines():
        digest, name = line.split(None,1)
        if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=digest:
            sys.exit("Source mismatch: "+name)
    output = root / "evidence" / v
    output.mkdir(parents=True, exist_ok=True)
    for phase,entry,build in [("regression","run_regression","build_regression"),("synth","run_hls","build")]:
        if (folder / "hls/fsa_stream_split_d" / build).exists():
            sys.exit("Use a fresh copy to preserve "+v+" "+build)
        print(v,phase,flush=True)
        with (output/(phase+".log")).open("wb") as log:
            proc=subprocess.run([tool,"--mode","hls","--tcl","hls/fsa_stream_split_d/"+entry+".tcl"],
                                cwd=folder,env=env,stdout=log,stderr=subprocess.STDOUT)
        text=(output/(phase+".log")).read_text(errors="replace")
        if proc.returncode or ("[math-summary] 22/22" if phase=="regression" else "[rtl-timeline-result] PASS") not in text:
            sys.exit(text[-1600:]+"\nCheck "+v+" "+phase)
        if phase=="synth" and not (folder/"hls/fsa_stream_split_d/build/solution1/syn/report/fsa_stream_split_d_csynth.rpt").is_file():
            sys.exit("Missing top-level report")
    print(v,"completed",flush=True)
