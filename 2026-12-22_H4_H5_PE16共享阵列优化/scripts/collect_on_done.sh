#!/usr/bin/env bash
# Diagnostic/collection helper added after the experiment freeze.
set -eo pipefail
cd "$(dirname "$0")/.."
while [ ! -s evidence/batch.exit ]; do sleep 60; done
test ! -e evidence_remote.tgz
date -Is > evidence/collection_start.txt
tar czf evidence_remote.tgz evidence batch.log
sha256sum evidence_remote.tgz > evidence_remote.sha256
date -Is > collection_end.txt
