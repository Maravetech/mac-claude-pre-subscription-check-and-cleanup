#!/usr/bin/env python3
"""Create a deterministic standalone skill archive without private runtime artifacts."""
from pathlib import Path
import hashlib
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills/claude-environment-cleanup'


def main():
    files = []
    for path in sorted(SKILL.rglob('*')):
        if any(part in {'__pycache__', '.DS_Store'} for part in path.relative_to(SKILL).parts):
            continue
        if path.is_symlink():
            raise ValueError('Symlinks cannot be distributed')
        if path.is_file():
            files.append(path)
    out = ROOT / 'dist'
    out.mkdir(exist_ok=True)
    archive = out / 'claude-environment-cleanup.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for path in files:
            info = zipfile.ZipInfo(str(path.relative_to(SKILL.parent)), date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, path.read_bytes())
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    (out / 'SHA256SUMS').write_text(f'{checksum}  {archive.name}\n', encoding='utf-8')
    print(f'Packaged {len(files)} skill files: {archive.name}')
    print(f'SHA256 {checksum}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        print(f'Packaging failed: {exc}', file=sys.stderr)
        sys.exit(1)
