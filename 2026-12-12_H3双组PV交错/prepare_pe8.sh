#!/usr/bin/env bash
set -eo pipefail
root=$(cd "$(dirname "$0")" && pwd)
cd "$root"
for version in H1 direct fixed; do
    mkdir "${version}_pe8"
    (
        cd "$version"
        tar --exclude=build --exclude=build_regression --exclude=.git -cf - .
    ) | tar -xf - -C "${version}_pe8"
    (
        cd "${version}_pe8"
        sha256sum -c "$root/${version}_design.sha256" > "$root/evidence/${version}_pe8_source_check.txt"
        python3 - tests/stream/test_fsa_stream_split_d.cpp <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
text = p.read_bytes()
old = b'static_assert(PE_DIM==16 && HEAD_DIM==128,'
new = b'static_assert(PE_DIM==8 && HEAD_DIM==128,'
assert text.count(old) == 1
p.write_bytes(text.replace(old, new))
PY
    )
done
