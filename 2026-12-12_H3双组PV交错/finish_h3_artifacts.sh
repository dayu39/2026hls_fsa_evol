#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
cd "$root"
while pgrep -u "$(id -un)" -f '^bash run_followups\.sh$' >/dev/null; do sleep 30; done
[[ -s evidence/pe8_followups.log ]]
while pgrep -u "$(id -un)" -f '^bash run_pe8_followups\.sh$' >/dev/null; do sleep 15; done

# Include native CoSim reports with the replay logs and selective waves.
shopt -s nullglob
copy_cosim_reports() {
    for version in direct fixed H1_pe8 direct_pe8 fixed_pe8; do
        reports=("$version"/hls/fsa_stream_split_d/build/solution1/sim/report/*.rpt)
        mkdir -p "raw/$version/sim/report"
        if (("${#reports[@]}" > 0)); then cp "${reports[@]}" "raw/$version/sim/report/"; fi
    done
}
copy_cosim_reports
python3 compare_cycles.py
tar -czf h3_rtl_final.tar.gz evidence raw/*/sim/report
sha256sum h3_rtl_final.tar.gz > h3_rtl_final.sha256

pids=()
versions=()
for version in direct fixed; do
    (
        # Use the Vivado license configured in the caller environment.
        bash run_ooc.sh "$version"
    ) > "evidence/${version}_ooc_launcher.log" 2>&1 &
    pids+=("$!")
    versions+=("$version")
done
for i in "${!pids[@]}"; do
    version=${versions[$i]}
    if wait "${pids[$i]}"; then
        echo "OOC done: $version"
    else
        echo "OOC skipped or failed: $version"
    fi
    if [[ -s ooc_$version/vivado_exit.txt ]]; then
        python3 summarize_ooc.py "$version" "ooc_$version"
    fi
done
python3 compare_cycles.py
bash archive_evidence.sh
