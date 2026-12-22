#!/usr/bin/env bash
# Read-only collection of completed attempt evidence, including partial failed logs.
set -eo pipefail
cd "$(dirname "$0")/.."
name=${1:-evidence_remote.tgz}
test ! -e "$name"
tar czf "$name" evidence batch.log
sha256sum "$name"
