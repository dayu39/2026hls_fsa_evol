#!/bin/bash
set -eo pipefail
name=$1
shift
mkdir -p work evidence
mkdir "evidence/batch_$name"
dest="evidence/batch_$name"
trap 'echo $? > "$dest/status"; date -Is > "$dest/end"' EXIT
if test -d predictions/$name; then
 sha256sum -c predictions/$name/manifest.sha256 > "$dest/verify"
 date -Is > "$dest/frozen"
 sha256sum predictions/$name/manifest.sha256 > "$dest/seal"
fi
date -Is > "$dest/start"
printf '%s\n' "$@" | xargs -P 6 -n 1 bash -c 'IFS=, read -ra args <<< "$1"; bash point_v2.sh "${args[@]}" > "evidence/launch_$1.log" 2>&1' --
