#!/bin/bash
set -eo pipefail
sha256sum -c C_lock.sha256
date -Is > C_locked.txt
bash batch_v2.sh C0 3,1
bash multi.sh C0multi i3k1
