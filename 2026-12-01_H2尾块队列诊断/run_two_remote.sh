#!/usr/bin/env bash
set -o pipefail
root=${HOME}/H2_tail_20261201
(
  cd "$root/B_two"
  bash ./run_timeline.sh > "$root/B_two.log" 2>&1
  echo $? > "$root/B_two.exit"
) &
(
  cd "$root/H2_two"
  bash ./run_timeline.sh > "$root/H2_two.log" 2>&1
  echo $? > "$root/H2_two.exit"
) &
wait
