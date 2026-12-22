#!/usr/bin/env bash
set -eo pipefail
cd /home/fpga_user/FSA_four_20261208
for name in H1H2 H1H2_two H1_L17_RTL H1H2_L17_RTL B_L17_RTL; do
  bash replay_case_remote.sh "$name" > "${name}_replay_launcher.log" 2>&1 &
done
wait
