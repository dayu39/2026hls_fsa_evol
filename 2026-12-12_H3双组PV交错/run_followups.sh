#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
cd "$root"
wait_exit() {
    local path=$1
    until [[ -s $path ]]; do sleep 20; done
}
analyze() {
    python3 "$root/analyze_h3.py" "$@"
}

# Re-run the H1 capture with feature addresses and software reference samples.
if [[ -d evidence/H1_L16_c0 && ! -d evidence/H1_L16_c0_initial ]]; then
    mv evidence/H1_L16_c0 evidence/H1_L16_c0_initial
    mv replay/H1_L16_c0 replay/H1_L16_c0_initial
fi
[[ -s evidence/H1_L16_c0/exit.txt ]] || bash "$root/replay_case.sh" H1 16 0
analyze 16 0 H1

# Each candidate progresses only after its own fixed L=16 test passed.
complete_candidate() {
    local version=$1
    wait_exit "evidence/${version}_l16/exit.txt"
    [[ -s evidence/"$version"_L16_c0/exit.txt ]] || bash "$root/replay_case.sh" "$version" 16 0
    analyze 16 0 H1 "$version" > "evidence/$version"_L16_audit.log
}
pids=()
for version in direct fixed; do
    (set -e; complete_candidate "$version") &
    pids+=("$!")
done
good=()
for i in 0 1; do
    version=(direct fixed)
    if wait "${pids[$i]}"; then good+=("${version[$i]}"); else echo "L=16 failed: ${version[$i]}"; fi
done
if ((${#good[@]} == 0)); then
    echo "No H3 candidate passed L=16. Preserving its partial evidence."
    exit 1
fi
analyze 16 0 H1 "${good[@]}"
[[ -s evidence/H1_L17_c0/exit.txt ]] || bash "$root/replay_case.sh" H1 17 0
analyze 17 0 H1
survivors=()
for version in "${good[@]}"; do
    name="${version}_L17_c0"
    if [[ -s evidence/"$name"/exit.txt ]] || bash "$root/replay_case.sh" "$version" 17 0; then
        if analyze 17 0 H1 "$version" > "evidence/$version"_L17_audit.log; then
            survivors+=("$version")
        fi
    fi
done
analyze 17 0 H1 "${survivors[@]}"
if ((${#survivors[@]} == 0)); then
    echo "No H3 candidate passed L=17. Preserving its partial evidence."
    exit 1
fi
for causal in 0 1; do
    for version in H1 "${survivors[@]}"; do
        if [[ ! -s evidence/"${version}_L33_c${causal}"/exit.txt ]]; then
            bash "$root/replay_case.sh" "$version" 33 "$causal" || continue
        fi
    done
    analyze 33 "$causal" H1
    verified=()
    for version in "${survivors[@]}"; do
        if analyze 33 "$causal" H1 "$version" > "evidence/$version"_L33_c"$causal"_audit.log; then
            verified+=("$version")
        fi
    done
    analyze 33 "$causal" H1 "${verified[@]}"
done
