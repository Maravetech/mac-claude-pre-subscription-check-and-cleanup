#!/usr/bin/env python3
"""Validate distributable skill metadata, references, syntax, and privacy patterns."""
from pathlib import Path
import ast
import re
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills/claude-environment-cleanup'
EXCLUDED = {'.git', '.venv', 'venv', '__pycache__', 'dist', 'build'}


def public_files():
    for path in sorted(ROOT.rglob('*')):
        if not any(p in EXCLUDED for p in path.relative_to(ROOT).parts):
            if path.is_symlink():
                raise ValueError(f'Symlink in public source: {path.relative_to(ROOT)}')
            if path.is_file():
                yield path


def validate():
    main = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
    match = re.match(r'\A---\n(.*?)\n---\n', main, re.S)
    if not match:
        raise ValueError('Missing YAML frontmatter')
    meta = yaml.safe_load(match.group(1))
    if not isinstance(meta, dict):
        raise ValueError('Frontmatter must be a mapping')
    allowed = {'name', 'description', 'license', 'compatibility', 'metadata', 'allowed-tools'}
    if set(meta) - allowed:
        raise ValueError('Unsupported frontmatter keys')
    name = meta.get('name', '')
    if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name):
        raise ValueError('Invalid skill name')
    if len(name) > 64 or name != SKILL.name:
        raise ValueError('Skill name and directory mismatch')
    description = meta.get('description')
    if not isinstance(description, str) or not 1 <= len(description) <= 1024:
        raise ValueError('Invalid description')
    if 'compatibility' in meta and not (
        isinstance(meta['compatibility'], str) and 1 <= len(meta['compatibility']) <= 500
    ):
        raise ValueError('Invalid compatibility')
    metadata = meta.get('metadata', {})
    if not isinstance(metadata, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in metadata.items()
    ):
        raise ValueError('Metadata must map strings to strings')
    if meta.get('license') != 'MIT' or len(main.splitlines()) > 500:
        raise ValueError('Unexpected license or oversized entrypoint')
    if (SKILL / 'LICENSE').read_bytes() != (ROOT / 'LICENSE').read_bytes():
        raise ValueError('Installed skill must include the same license')
    ui = yaml.safe_load((SKILL / 'agents/openai.yaml').read_text())['interface']
    if not 25 <= len(ui['short_description']) <= 64:
        raise ValueError('UI description length')
    if '$' + name not in ui['default_prompt']:
        raise ValueError('UI prompt does not invoke this skill')

    patterns = [
        r'/(?:Users|home)/[A-Za-z0-9_.-]+/',
        r'gh[pousr]_[A-Za-z0-9]{20,}',
        r'github_pat_[A-Za-z0-9_]{30,}',
        r'sk-ant-[A-Za-z0-9_-]{12,}',
        r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----',
    ]
    count = 0
    for path in public_files():
        relative = path.relative_to(ROOT)
        if path.suffix.lower() in {'.db', '.sqlite', '.zip', '.log', '.pem', '.key'}:
            raise ValueError(f'Unexpected artifact: {relative}')
        content = path.read_text(encoding='utf-8')
        if any(re.search(pattern, content) for pattern in patterns):
            raise ValueError(f'Potential personal or secret content: {relative}')
        emails = re.findall(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', content)
        if any(not value.lower().endswith(('.invalid', '.example', '@example.com', '@example.org', '@example.net')) for value in emails):
            raise ValueError(f'Potential personal email: {relative}')
        if path.suffix == '.py':
            ast.parse(content, filename=str(relative))
        if path.suffix == '.md':
            for link in re.findall(r'\]\(([^)]+)\)', content):
                if re.match(r'https?://', link) or link.startswith('#'):
                    continue
                target = (path.parent / link.split('#')[0]).resolve()
                if not target.is_relative_to(ROOT) or not target.is_file():
                    raise ValueError(f'Broken or external local link in {relative}')
            for script in re.findall(r'(?<![\w/])scripts/[a-z_-]+\.py', content):
                if not (SKILL / script).is_file():
                    raise ValueError(f'Missing script referenced by {relative}')
        count += 1
    print(f'Validated skill metadata, licenses, relative links, Python syntax, and privacy patterns in {count} files.')
    print('Pattern scanning is a limited check and does not prove the absence of all sensitive data.')


if __name__ == '__main__':
    try:
        validate()
    except (ValueError, KeyError, TypeError, OSError, SyntaxError, yaml.YAMLError) as exc:
        print(f'Validation failed: {exc}', file=sys.stderr)
        sys.exit(1)
