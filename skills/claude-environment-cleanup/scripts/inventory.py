#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only Mac inventory. Report file presence and origin counts, never values."""
from pathlib import Path
import json
import os
import re
import sqlite3
import stat
from urllib.parse import urlsplit

DOMAINS = ('claude.ai', 'claude.com', 'anthropic.com', 'claudeusercontent.com',
           'claudeusercontent.ai', 'claudeassets.com')
BROWSERS = {
    'Chrome': 'Library/Application Support/Google/Chrome',
    'Chrome Beta': 'Library/Application Support/Google/Chrome Beta',
    'ego lite': 'Library/Application Support/Citro Labs/ego lite',
    'Chromium': 'Library/Application Support/Chromium',
    'Brave': 'Library/Application Support/BraveSoftware/Brave-Browser',
    'Edge': 'Library/Application Support/Microsoft Edge',
    'Comet': 'Library/Application Support/Comet',
    'CDP-1': '.cdp-chrome-profile', 'CDP-2': 'chrome-cdp-profile',
    'ChromeCDP': 'Library/Application Support/ChromeCDP',
    'Chrome Debug': '.chrome-debug-profile',
}
DIRECT = {
    'ChatGPT embedded browser (legacy path)': 'Library/Application Support/Codex/Default/Partitions/codex-browser-app',
    'Claude Desktop': 'Library/Application Support/Claude',
    'Claude-3p': 'Library/Application Support/Claude-3p',
}
MARKERS = {
    'Claude Code settings': '.claude.json',
    'Multi-account settings': '.claude-accounts',
    'Claude Science authorization directory': '.claude-science/.oauth-tokens',
    'ClaudeQuota settings': 'Library/Preferences/us.marave.claudequota.plist',
    'Magpie login configuration': '.config/magpie/logins.json',
    'Safari website data': 'Library/Containers/com.apple.Safari/Data/Library/WebKit/WebsiteData',
    'Atlas browser directory': 'Library/Application Support/com.openai.atlas/browser-data',
}

def relevant(host):
    if not isinstance(host, str):
        return False
    host = host.strip('.').lower()
    return any(host == d or host.endswith('.' + d) for d in DOMAINS)

def partition(value):
    try:
        return relevant(urlsplit(value or '').hostname)
    except (TypeError, ValueError, AttributeError):
        return False

def kind(root, item):
    cur = root
    for part in item.relative_to(root).parts:
        cur = cur / part
        try:
            mode = cur.lstat().st_mode
        except FileNotFoundError:
            return 'missing'
        except OSError:
            return 'unreadable'
        if stat.S_ISLNK(mode):
            return 'skipped_symlink'
    return 'directory' if stat.S_ISDIR(mode) else ('file' if stat.S_ISREG(mode) else 'special_file')

def cookies(root, p):
    if kind(root, p) != 'file':
        return kind(root, p)
    try:
        for suffix in ('-wal', '-journal'):
            fp = Path(str(p) + suffix)
            k = kind(root, fp)
            if k != 'missing' and (k != 'file' or fp.stat().st_size):
                return 'transaction_file_present_unverified'
        db = sqlite3.connect(p.as_uri() + '?mode=ro&immutable=1', uri=True, timeout=0.5)
        try:
            db.execute('pragma query_only=on')
            db.execute('pragma trusted_schema=off')
            if db.execute("select type from sqlite_master where name='cookies'").fetchone() != ('table',):
                return 'unknown_schema'
            db.create_function('target_host', 1, relevant)
            db.create_function('target_part', 1, partition)
            cols = {x[1] for x in db.execute('pragma table_info(cookies)')}
            extra = ' or target_part(top_frame_site_key)' if 'top_frame_site_key' in cols else ''
            return db.execute('select count(*) from cookies where target_host(host_key)' + extra).fetchone()[0]
        finally:
            db.close()
    except (OSError, sqlite3.Error, ValueError):
        return 'read_failed_unverified'

def profile(root, p):
    res = {}
    for name in ('Cookies', 'Network/Cookies'):
        q = p / name
        if kind(root, q) != 'missing':
            res[name] = cookies(root, q)
    idx = p / 'IndexedDB'
    res['IndexedDB'] = kind(root, idx)
    if res['IndexedDB'] == 'directory':
        try:
            res['IndexedDB'] = sum(1 for d in idx.iterdir()
                if (m := re.fullmatch(r'https?_(.+)_\d+\.indexeddb\.(?:leveldb|blob)', d.name))
                and relevant(m[1]) and kind(root, d) == 'directory')
        except OSError:
            res['IndexedDB'] = 'unreadable'
    res['Claude extension settings'] = kind(root, p/'Local Extension Settings/fcoeoabgfenejglbffodgkkbkcdhcgfn')
    return res

def inventory(root):
    result = {}
    for name, rel in BROWSERS.items():
        folder = root / rel
        state = kind(root, folder)
        if state != 'directory':
            if state != 'missing':
                result[name] = state
            continue
        try:
            for p in sorted(folder.iterdir()):
                if re.fullmatch(r'Default|Profile [0-9]+|Guest Profile', p.name):
                    k = kind(root, p)
                    result[name + ' / ' + p.name] = profile(root, p) if k == 'directory' else k
        except OSError:
            result[name] = 'unreadable'
    for name, rel in DIRECT.items():
        p = root / rel
        k = kind(root, p)
        result[name] = profile(root, p) if k == 'directory' else k
    markers = {k: kind(root, root / v) for k, v in MARKERS.items()}
    return {'mode':'read_only; running browser disk records may lag; missing does not mean logged out','profiles':result,'presence_only':markers}

if __name__ == '__main__':
    print(json.dumps(inventory(Path.home().resolve()), ensure_ascii=False, indent=2))
