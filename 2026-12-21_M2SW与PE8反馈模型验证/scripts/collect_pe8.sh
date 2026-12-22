#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
for v in H1_PE8 H3_PE8 M1_PE8 M2_PE8 M2_SW_PE8; do
 test "$(cat "evidence/$v/outer.exit")" = 0
done
# Collect all finished PE8 evidence while the PE16 job continues.
sed 's/for v in M2_SW H1_PE8/for v in H1_PE8/;s/tar czf evidence_remote.tgz evidence raw batch.log/tar czf evidence_pe8.tgz evidence\/*_PE8* raw\/*_PE8/;s/sha256sum evidence_remote.tgz/sha256sum evidence_pe8.tgz/' scripts/collect.sh > scripts/collect_pe8_impl.sh
bash scripts/collect_pe8_impl.sh
