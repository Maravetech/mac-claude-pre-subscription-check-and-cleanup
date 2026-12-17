#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline regression checks using synthetic directories only."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/claude-environment-cleanup/scripts'))
import cache
import inventory

HERE = Path(__file__).resolve().parents[1] / 'skills/claude-environment-cleanup/scripts'

class OfflineTest(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name).resolve()
        self.folder = self.root / 'Library/Application Support/Claude/Code Cache'
        self.folder.mkdir(parents=True)
        self.cached = self.folder / 'one'
        self.cached.write_bytes(b'abc')
        self.safe = self.folder.parent / 'claude-code-sessions/history'
        self.safe.parent.mkdir()
        self.safe.write_bytes(b'keep')
        self.credentials = self.root / '.claude.json'
        self.credentials.write_text(json.dumps({'apiKey': 'synthetic-api-config', 'oauthAccount': {'id': 'synthetic-account'}}))
        self.credentials_before = self.credentials.read_bytes()
        self.profile = self.root / 'Library/Application Support/Citro Labs/ego lite/Profile 4'
        self.profile.mkdir(parents=True)
        self.db = self.profile / 'Cookies'
        db = sqlite3.connect(str(self.db))
        db.execute('create table cookies(host_key text, top_frame_site_key text, value text)')
        db.executemany('insert into cookies values(?,?,?)',
            [('.claude.ai','','private-fixture'), ('foo.anthropic.com','','hidden'),
             ('unrelated.invalid','https://platform.claude.com/','not-to-print'),
             ('notclaude.ai','','x'), ('claude.ai.invalid','','y')])
        db.commit()
        db.close()
        self.before = self.db.read_bytes()

    def tearDown(self):
        self.assertEqual(self.db.read_bytes(),self.before)
        self.assertEqual(self.safe.read_bytes(), b'keep')
        self.assertEqual(self.credentials.read_bytes(), self.credentials_before)

    def preview(self):
        return cache.perform(self.root,'desktop',running=lambda g:False)

    def test_scope(self):
        plan=self.preview()
        self.assertEqual(plan['preview_files'],1)
        self.assertEqual(plan['preview_bytes'],3)
        self.assertTrue(self.cached.exists())
        out=cache.perform(self.root,'desktop',plan['digest'],lambda g:False)
        self.assertEqual((out['deleted_files'],out['remaining_files']),(1,0))
        self.assertFalse(self.cached.exists())

    def test_process_names(self):
        for name in ('/Applications/Claude-3p.app/Contents/MacOS/Claude-3p',
                     'Claude-3p Helper (Renderer)', '/Applications/Claude.app/Contents/MacOS/Claude'):
            with patch.object(cache.subprocess,'check_output',return_value=name):
                self.assertTrue(cache.app_running('desktop-3p'))
        with patch.object(cache.subprocess,'check_output',return_value='/bin/zsh'):
            self.assertFalse(cache.app_running('desktop'))

    def test_busy(self):
        out=cache.perform(self.root,'desktop',self.preview()['digest'],lambda g:True)
        self.assertEqual(out['status'],'blocked')
        self.assertTrue(self.cached.exists())

    def test_drift(self):
        key=self.preview()['digest']
        self.cached.write_bytes(b'changed')
        out=cache.perform(self.root,'desktop',key,lambda g:False)
        self.assertEqual(out['deleted_files'],0)
        self.assertEqual(self.cached.read_bytes(),b'changed')

    def test_links(self):
        link=self.folder/'link'
        link.symlink_to(self.safe.parent)
        self.assertEqual(self.preview()['status'],'blocked')
        link.unlink()
        os.link(self.safe,link)
        self.assertEqual(self.preview()['status'],'blocked')
        link.unlink()
        (self.folder.parent/'GPUCache').symlink_to(self.safe.parent)
        self.assertEqual(self.preview()['status'],'blocked')

    def test_different_groups(self):
        cli=self.root/'.claude/cache/model-catalog'
        cli.mkdir(parents=True)
        (cli/'one').write_text('keep')
        out=cache.perform(self.root,'code',self.preview()['digest'],lambda g:False)
        self.assertEqual(out['status'],'blocked')
        self.assertEqual((cli/'one').read_text(),'keep')

    def test_domain_boundaries(self):
        self.assertTrue(inventory.relevant('a.claude.ai.'))
        self.assertFalse(inventory.relevant('notclaude.ai'))
        self.assertFalse(inventory.relevant('claude.ai.example.org'))
        self.assertFalse(inventory.partition('https://claude.ai@unrelated.invalid'))
        self.assertEqual(inventory.cookies(self.root,self.db),3)
        self.assertFalse(Path(str(self.db)+'-shm').exists())

    def test_incomplete(self):
        Path(str(self.db)+'-wal').write_bytes(b'x')
        self.assertIn('unverified',inventory.cookies(self.root,self.db))
        link=self.root/'linked'
        link.symlink_to(self.db)
        self.assertEqual(inventory.cookies(self.root,link),'skipped_symlink')

    def test_commands(self):
        for filename in ('cache.py','inventory.py'):
            r=subprocess.run([sys.executable,'-B',str(HERE/filename)],cwd=self.root,
                             env={'HOME':str(self.root),'PATH':'/usr/bin:/bin'},
                             capture_output=True,check=True,text=True)
            data=json.loads(r.stdout)
            self.assertNotIn('private-fixture',r.stdout)
            self.assertNotIn(str(self.root),r.stdout)
            if filename=='inventory.py':
                self.assertEqual(data['profiles']['ego lite / Profile 4']['Cookies'],3)
            else:
                self.assertEqual(sum(x['deleted_files'] for x in data),0)
            self.assertTrue(self.cached.exists())

    def test_failure_after_first_file(self):
        (self.folder/'two').write_bytes(b'abc')
        key=self.preview()['digest']
        real=os.unlink
        def stop(path,**kw):
            if path=='two':
                raise PermissionError
            return real(path,**kw)
        with patch.object(cache.os,'unlink',side_effect=stop):
            out=cache.perform(self.root,'desktop',key,lambda g:False)
        self.assertEqual((out['status'],out['deleted_files']),('partial',1))

    def test_empty_group_has_no_digest(self):
        result = cache.perform(self.root, 'code', running=lambda group: False)
        self.assertEqual(result['preview_files'], 0)
        self.assertNotIn('digest', result)
        self.assertEqual(result['deleted_files'], 0)

    def test_busy_preview_has_no_digest(self):
        result = cache.perform(self.root, 'desktop', running=lambda group: True)
        self.assertEqual(result['preview_files'], 1)
        self.assertNotIn('digest', result)
        self.assertTrue(self.cached.exists())

    def test_process_scan_failure_blocks(self):
        with patch.object(cache.subprocess, 'check_output', side_effect=subprocess.TimeoutExpired('ps', 8)):
            result = cache.perform(self.root, 'desktop')
        self.assertEqual(result['status'], 'blocked')
        self.assertEqual(result['deleted_files'], 0)

    def test_restart_after_preview_blocks(self):
        digest = self.preview()['digest']
        states = iter([False, True])
        result = cache.perform(self.root, 'desktop', digest, lambda group: next(states))
        self.assertEqual(result['status'], 'blocked')
        self.assertTrue(self.cached.exists())

    def test_file_created_during_apply_is_reported(self):
        digest = self.preview()['digest']
        unlink = os.unlink
        def add_new_file(path, **kwargs):
            unlink(path, **kwargs)
            (self.folder / 'new-cache').write_bytes(b'new')
        with patch.object(cache.os, 'unlink', side_effect=add_new_file):
            result = cache.perform(self.root, 'desktop', digest, lambda group: False)
        self.assertEqual(result['status'], 'partial')
        self.assertEqual(result['deleted_files'], 1)
        self.assertEqual(result['remaining_files'], 1)
        self.assertEqual((self.folder / 'new-cache').read_bytes(), b'new')

    def test_unknown_cookie_schema_is_read_only(self):
        unknown = self.profile / 'unknown.sqlite'
        with sqlite3.connect(str(unknown)) as connection:
            connection.execute('create table unrelated(id integer)')
        before = unknown.read_bytes()
        self.assertEqual(inventory.cookies(self.root, unknown), 'unknown_schema')
        self.assertEqual(unknown.read_bytes(), before)

    def test_missing_database_not_created(self):
        missing = self.profile / 'missing.sqlite'
        self.assertEqual(inventory.cookies(self.root, missing), 'missing')
        self.assertFalse(missing.exists())

    def test_apply_cli_requires_explicit_group(self):
        result = subprocess.run([sys.executable, '-B', str(HERE / 'cache.py'), '--apply', 'a' * 24],
                                env={'HOME': str(self.root), 'PATH': '/usr/bin:/bin'}, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertTrue(self.cached.exists())

    def test_apply_cli_rejects_replaced_home(self):
        digest = self.preview()['digest']
        result = subprocess.run([sys.executable, '-B', str(HERE / 'cache.py'), '--group', 'desktop', '--apply', digest],
                                env={'HOME': str(self.root), 'PATH': '/usr/bin:/bin'}, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertTrue(self.cached.exists())

if __name__=='__main__':
    unittest.main(verbosity=2)
