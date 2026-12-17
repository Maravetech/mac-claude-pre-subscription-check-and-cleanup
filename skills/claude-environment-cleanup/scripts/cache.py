#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Preview first. Delete only reproducible cache files for one verified application."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import stat
import subprocess
import sys

FOLDERS = ('Cache.noindex', 'Code Cache', 'GPUCache', 'DawnGraphiteCache',
           'DawnWebGPUCache', 'GraphiteDawnCache', 'GPUPersistentCache')
GROUPS = {
    'desktop': tuple('Library/Application Support/Claude/' + d for d in FOLDERS),
    'desktop-3p': tuple('Library/Application Support/Claude-3p/' + d for d in ('Cache',) + FOLDERS),
    'code': ('.claude/cache/model-catalog',),
}
OPEN = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW

class Blocked(Exception):
    pass

def app_running(group):
    lines = subprocess.check_output(['/bin/ps','-axo','comm='],text=True,timeout=8).splitlines()
    if not lines:
        raise Blocked('Cannot determine process state')
    for line in lines:
        exe = line.strip().lower()
        binary = exe.rsplit('/', 1)[-1]
        if ('/claude.app/' in exe or '/claude-3p.app/' in exe or
                binary in ('claude', 'claude-3p') or binary.startswith(('claude helper', 'claude-3p helper'))):
            return True
        if group == 'code' and (binary in ('claude.exe', 'claude-code') or
                                '/claude-code/' in exe or 'claudequota' in exe):
            return True
    return False

def open_path(root, parts, device):
    fd = os.open(root, OPEN)
    try:
        for name in parts:
            if name in ('', '.', '..') or '/' in name:
                raise Blocked('Unsafe path component')
            child = os.open(name, OPEN, dir_fd=fd)
            os.close(fd)
            fd = child
            if os.fstat(fd).st_dev != device:
                raise Blocked('Cross-device directory')
        return fd
    except BaseException:
        os.close(fd)
        raise

def identity(s):
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)

def walk(fd, parts, files, device):
    for n in sorted(os.listdir(fd)):
        s = os.stat(n, dir_fd=fd, follow_symlinks=False)
        if s.st_dev != device or s.st_uid != os.getuid():
            raise Blocked('Foreign owner or cross-device entry')
        if stat.S_ISDIR(s.st_mode):
            sub = os.open(n, OPEN, dir_fd=fd)
            try:
                if identity(os.fstat(sub))[:2] != identity(s)[:2]:
                    raise Blocked('Directory changed')
                walk(sub, parts + (n,), files, device)
            finally:
                os.close(sub)
        elif stat.S_ISREG(s.st_mode) and s.st_nlink == 1:
            files.append((parts + (n,), identity(s)))
        else:
            raise Blocked('Link or special file found; group blocked')

def plan(root, group):
    device = root.stat().st_dev
    files = []
    for name in GROUPS[group]:
        parts = Path(name).parts
        try:
            fd = open_path(root, parts, device)
        except FileNotFoundError:
            continue
        try:
            walk(fd, parts, files, device)
        finally:
            os.close(fd)
    digest = hashlib.sha256(json.dumps([str(root),group,files],ensure_ascii=True).encode()).hexdigest()[:24]
    return files,digest

def perform(root, group, token=None, running=app_running):
    removed = 0
    info = {'group':group,'deleted_files':0}
    try:
        busy = running(group)
        info['busy'] = busy
        if token is not None and busy:
            raise Blocked('Application is running')
        files,digest = plan(root, group)
        info.update({'preview_files':len(files),'preview_bytes':sum(s[2] for _,s in files)})
        if token is None:
            info['status'] = 'preview'
            if not busy and files:
                info['digest'] = digest
            return info
        if not files or digest != token:
            raise Blocked('No files or snapshot changed; preview again')
        device = root.stat().st_dev
        if running(group):
            raise Blocked('Application started')
        previous = None
        fd = None
        try:
            for parts,expected in files:
                if removed and removed % 500 == 0 and running(group):
                    raise Blocked('Application restarted')
                if previous != parts[:-1]:
                    if fd is not None:
                        os.close(fd)
                        fd = None
                    fd = open_path(root, parts[:-1], device)
                    previous = parts[:-1]
                s = os.stat(parts[-1], dir_fd=fd, follow_symlinks=False)
                if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or identity(s) != expected:
                    raise Blocked('File changed')
                os.unlink(parts[-1], dir_fd=fd)
                removed += 1
        finally:
            if fd is not None:
                os.close(fd)
        left,_ = plan(root,group)
        info['remaining_files'] = len(left)
        if left or running(group):
            raise Blocked('New files or application activity; verification required')
        info['status'] = 'verified_empty'
    except (Blocked,OSError,subprocess.SubprocessError,NotImplementedError) as error:
        info['status'] = 'partial' if removed else 'blocked'
        info['reason'] = str(error) if isinstance(error,Blocked) else type(error).__name__
    info['deleted_files'] = removed
    return info

def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--group',choices=sorted(GROUPS))
    parser.add_argument('--apply',metavar='DIGEST',help='Apply this group using its current preview digest after authorization')
    a = parser.parse_args()
    if a.apply is not None and (not a.group or not re.fullmatch('[0-9a-f]{24}', a.apply)):
        parser.error('Apply requires one group and a 24-character lowercase hex preview digest')
    if a.apply is not None and (sys.platform != 'darwin' or os.getuid()==0):
        parser.error('Apply requires macOS and a non-root user')
    root = Path.home().resolve()
    if a.apply is not None:
        import pwd
        if root != Path(pwd.getpwuid(os.getuid()).pw_dir).resolve():
            parser.error('HOME must match the current user account home directory')
    result = [perform(root,g,a.apply) for g in ([a.group] if a.group else GROUPS)]
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return int(any(r['status'] in ('blocked','partial') for r in result))

if __name__ == '__main__':
    sys.exit(main())
