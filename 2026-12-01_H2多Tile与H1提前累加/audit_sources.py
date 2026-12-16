"""Record exact design-source differences against B, excluding testbenches."""
from pathlib import Path
import difflib
import hashlib

root = Path(__file__).resolve().parent
evidence = root / 'evidence'
evidence.mkdir(exist_ok=True)
base = root / 'B'
for variant in ('H1', 'H2'):
    changed = []
    patch = []
    for subdir in ('src', 'include'):
        for file in sorted((base / subdir).rglob('*')):
            if not file.is_file():
                continue
            rel = file.relative_to(base)
            other = root / variant / rel
            a = file.read_bytes()
            b = other.read_bytes()
            if a != b:
                changed.append(str(rel))
                patch.extend(difflib.unified_diff(
                    a.decode('utf-8').splitlines(keepends=True),
                    b.decode('utf-8').splitlines(keepends=True),
                    fromfile='B/' + str(rel), tofile=variant + '/' + str(rel)))
    (evidence / f'{variant}_design_diff.patch').write_text(''.join(patch), encoding='utf-8')
    (evidence / f'{variant}_changed_sources.txt').write_text(
        '\n'.join(changed) + '\n', encoding='utf-8')
    print(variant, 'changed design files:', changed)

with (evidence / 'source_sha256.txt').open('w', encoding='utf-8') as out:
    for variant in ('B', 'H1', 'H2'):
        for subdir in ('src', 'include'):
            for file in sorted((root / variant / subdir).rglob('*')):
                if file.is_file():
                    print(hashlib.sha256(file.read_bytes()).hexdigest(),
                          file.relative_to(root), file=out)
