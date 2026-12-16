#!/bin/bash
# Launch only explicitly selected designs with their own snapshot.
set -eo pipefail
mkdir "evidence/batch_$1"
b=$1
shift
trap 'echo $? > "evidence/batch_$b/status"; date -Is > "evidence/batch_$b/end"' EXIT
date -Is > "evidence/batch_$b/start"
for tag in "$@"; do
  test "$(cat "evidence/$tag/outer.status")" = 0
  (cd "work/$tag" && sha256sum --quiet -c "../../evidence/$tag/source.sha256")
  printf '%s\n' "$tag,0" "$tag,1"
done | xargs -P 4 -n 1 bash -c 'bash replay_v2.sh "${1%,*}" 17 "${1#*,}"' --
