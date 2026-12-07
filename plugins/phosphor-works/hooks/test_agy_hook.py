#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Phosphor Works Team
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for agy_hook.py: PreToolUse guard translation, PreInvocation lesson dedup, and Stop translation.

  python3 -I plugins/phosphor-works/hooks/test_agy_hook.py
"""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import agy_hook  # noqa: E402


def run_hook(func, payload):
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = func(io.StringIO(raw))
    return rc, json.loads(out.getvalue())


class PreToolUseTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        project = Path(self._tmp.name) / 'workspace'
        project.mkdir()
        self.project = str(project)

    def tearDown(self):
        self._tmp.cleanup()

    def call_pre(self, name, args, cwd=None):
        return run_hook(
            agy_hook.cmd_pre_tool,
            {
                'hookEventName': 'PreToolUse',
                'cwd': cwd if cwd is not None else self.project,
                'workspacePaths': [self.project],
                'toolCall': {'id': 'tool-1', 'name': name, 'args': args},
            },
        )

    def test_blocks_pkill_on_run_command(self):
        rc, res = self.call_pre('run_command', {'CommandLine': 'pkill afterglow'})
        self.assertEqual(rc, 0)
        self.assertEqual(res['decision'], 'deny')
        self.assertIn('pkill', res['reason'])

    def test_allows_safe_run_command(self):
        rc, res = self.call_pre('run_command', {'CommandLine': 'git status'})
        self.assertEqual(rc, 0)
        self.assertEqual(res, {'decision': 'allow'})

    def test_blocks_broad_git_add(self):
        rc, res = self.call_pre('run_command', {'CommandLine': 'git add -A'})
        self.assertEqual(rc, 0)
        self.assertEqual(res['decision'], 'deny')
        self.assertIn('by name', res['reason'])

    def test_blocks_mcp_afterglow_run_via_call_mcp_tool(self):
        rc, res = self.call_pre(
            'call_mcp_tool',
            {'ServerName': 'afterglow', 'ToolName': 'run', 'Arguments': {'command': 'pkill afterglow'}},
        )
        self.assertEqual(rc, 0)
        self.assertEqual(res['decision'], 'deny')

    def test_allows_afterglow_ctl_inside_mcp_afterglow_run(self):
        rc, res = self.call_pre(
            'call_mcp_tool',
            {'ServerName': 'afterglow', 'ToolName': 'run', 'Arguments': {'command': 'afterglow ctl focus'}},
        )
        self.assertEqual(rc, 0)
        self.assertEqual(res, {'decision': 'allow'})

    def test_blocks_afterglow_ctl_on_run_command(self):
        rc, res = self.call_pre('run_command', {'CommandLine': 'afterglow ctl focus'})
        self.assertEqual(rc, 0)
        self.assertEqual(res['decision'], 'deny')

    def test_blocks_eager_mcp_afterglow_run(self):
        rc, res = self.call_pre('mcp_afterglow_run', {'command': 'sudo pacman -Syu'})
        self.assertEqual(rc, 0)
        self.assertEqual(res['decision'], 'deny')

    def test_allows_unrelated_mcp_tool(self):
        rc, res = self.call_pre(
            'call_mcp_tool',
            {'ServerName': 'afterglow', 'ToolName': 'list_panes', 'Arguments': {}},
        )
        self.assertEqual(rc, 0)
        self.assertEqual(res, {'decision': 'allow'})

    def test_blocks_edit_in_suite_main_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / 'workspace'
            app = root / 'Afterglow'
            (ws / 'workspace.repos').parent.mkdir(parents=True)
            (ws / 'workspace.repos').write_text('repositories:\n  Afterglow:\n', encoding='utf-8')
            subprocess.run(['git', 'init', '-q', str(app)], check=True)
            subprocess.run(['git', '-C', str(app), 'config', 'user.email', 'a@b.c'], check=True)
            subprocess.run(['git', '-C', str(app), 'config', 'user.name', 'A'], check=True)
            target = app / 'README.md'
            target.write_text('hi\n', encoding='utf-8')
            subprocess.run(['git', '-C', str(app), 'add', 'README.md'], check=True)
            subprocess.run(['git', '-C', str(app), 'commit', '-q', '-m', 'init'], check=True)

            rc, res = self.call_pre('edit_file', {'Path': str(target)}, cwd=str(ws))
            self.assertEqual(rc, 0)
            self.assertEqual(res['decision'], 'deny')
            self.assertIn('main checkout', res['reason'])

    def test_allows_write_in_worktree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / 'workspace'
            app = root / 'Afterglow'
            wt = root / '.worktrees' / 'feat-x' / 'Afterglow'
            (ws / 'workspace.repos').parent.mkdir(parents=True)
            (ws / 'workspace.repos').write_text('repositories:\n  Afterglow:\n', encoding='utf-8')
            subprocess.run(['git', 'init', '-q', str(app)], check=True)
            subprocess.run(['git', '-C', str(app), 'config', 'user.email', 'a@b.c'], check=True)
            subprocess.run(['git', '-C', str(app), 'config', 'user.name', 'A'], check=True)
            (app / 'README.md').write_text('hi\n', encoding='utf-8')
            subprocess.run(['git', '-C', str(app), 'add', 'README.md'], check=True)
            subprocess.run(['git', '-C', str(app), 'commit', '-q', '-m', 'init'], check=True)
            wt.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(['git', '-C', str(app), 'worktree', 'add', '-q', '-b', 'feat/x', str(wt)], check=True)

            rc, res = self.call_pre('write_file', {'Path': str(wt / 'README.md')}, cwd=str(wt))
            self.assertEqual(rc, 0)
            self.assertEqual(res, {'decision': 'allow'})

    def test_fails_closed_on_malformed_json(self):
        rc, res = run_hook(agy_hook.cmd_pre_tool, '{not json')
        self.assertEqual(rc, 0)
        self.assertEqual(res['decision'], 'deny')

    def test_fails_closed_on_missing_tool_call(self):
        rc, res = run_hook(agy_hook.cmd_pre_tool, {'cwd': self.project})
        self.assertEqual(rc, 0)
        self.assertEqual(res['decision'], 'deny')


class PreInvocationTests(unittest.TestCase):
    def test_skips_short_prompt(self):
        with mock.patch.object(agy_hook.subprocess, 'run') as mocked:
            rc, res = run_hook(agy_hook.cmd_pre_invocation, {'conversationId': 'c1', 'lastUserInput': 'yes'})
        self.assertEqual(rc, 0)
        self.assertEqual(res, {})
        mocked.assert_not_called()

    def test_injects_lessons_and_deduplicates_same_prompt(self):
        lesson_out = json.dumps({
            'hookSpecificOutput': {
                'hookEventName': 'UserPromptSubmit',
                'additionalContext': 'Lessons from earlier sessions...',
            }
        })
        fake_res = mock.Mock(returncode=0, stdout=lesson_out, stderr='')
        with tempfile.TemporaryDirectory() as state_dir:
            with mock.patch.dict(os.environ, {'PHOSPHOR_LESSONS_STATE': state_dir}), \
                    mock.patch.object(agy_hook.subprocess, 'run', return_value=fake_res) as mocked:
                payload = {
                    'conversationId': 'conv-42',
                    'lastUserInput': 'Why does mesh mode show red blocky artifacts?',
                    'cwd': '/tmp',
                }
                rc1, res1 = run_hook(agy_hook.cmd_pre_invocation, payload)
                rc2, res2 = run_hook(agy_hook.cmd_pre_invocation, payload)
                payload2 = dict(payload, lastUserInput='A completely new user prompt about Vulkan')
                rc3, res3 = run_hook(agy_hook.cmd_pre_invocation, payload2)

        self.assertEqual(rc1, 0)
        self.assertEqual(res1, {'injectSteps': [{'systemMessage': {'systemMessage': 'Lessons from earlier sessions...'}}]})
        self.assertEqual(rc2, 0)
        self.assertEqual(res2, {})
        self.assertEqual(rc3, 0)
        self.assertIn('injectSteps', res3)
        self.assertEqual(mocked.call_count, 2)

    def test_fails_open_on_error(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc, res = run_hook(agy_hook.cmd_pre_invocation, '{bad')
        self.assertEqual(rc, 0)
        self.assertEqual(res, {})


class StopTests(unittest.TestCase):
    def test_translates_audit_block_to_continue(self):
        block = json.dumps({'decision': 'block', 'reason': 'code-audit loop is ACTIVE'})
        fake_res = mock.Mock(returncode=0, stdout=block, stderr='')
        with mock.patch.object(agy_hook.subprocess, 'run', return_value=fake_res):
            rc, res = run_hook(
                agy_hook.cmd_stop,
                {
                    'terminationReason': 'NO_TOOL_CALL',
                    'fullyIdle': True,
                    'continuationActive': False,
                    'executionNum': 0,
                    'transcriptPath': '/tmp/t.jsonl',
                    'cwd': '/tmp',
                },
            )
        self.assertEqual(rc, 0)
        self.assertEqual(res, {'decision': 'continue', 'reason': 'code-audit loop is ACTIVE'})

    def test_allows_stop_when_not_idle_or_user_canceled(self):
        with mock.patch.object(agy_hook.subprocess, 'run') as mocked:
            rc1, res1 = run_hook(agy_hook.cmd_stop, {'terminationReason': 'NO_TOOL_CALL', 'fullyIdle': False})
            rc2, res2 = run_hook(agy_hook.cmd_stop, {'terminationReason': 'USER_CANCELED', 'fullyIdle': True})
            rc3, res3 = run_hook(
                agy_hook.cmd_stop,
                {'terminationReason': 'NO_TOOL_CALL', 'fullyIdle': True, 'continuationActive': True, 'executionNum': 3},
            )
        self.assertEqual((rc1, res1), (0, {'decision': 'stop'}))
        self.assertEqual((rc2, res2), (0, {'decision': 'stop'}))
        self.assertEqual((rc3, res3), (0, {'decision': 'stop'}))
        mocked.assert_not_called()

    def test_end_to_end_audit_stop_script_with_antigravity_transcript(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'repo'
            subprocess.run(['git', 'init', '-q', str(repo)], check=True)
            (repo / '.claude').mkdir()
            (repo / '.claude' / 'audit-state.json').write_text(
                json.dumps({'complete': False, 'phase': 'A', 'pass': 1, 'findings': []}),
                encoding='utf-8',
            )
            transcript = Path(tmp) / 'transcript.jsonl'
            transcript.write_text(
                json.dumps({'tool_calls': [{'name': 'read_file', 'args': {'Path': '/x/plugins/phosphor-works/skills/code-audit/SKILL.md'}}]}) + '\n',
                encoding='utf-8',
            )
            rc, res = run_hook(
                agy_hook.cmd_stop,
                {
                    'terminationReason': 'NO_TOOL_CALL',
                    'fullyIdle': True,
                    'continuationActive': False,
                    'executionNum': 0,
                    'transcriptPath': str(transcript),
                    'cwd': str(repo),
                },
            )
        self.assertEqual(rc, 0)
        self.assertEqual(res['decision'], 'continue')
        self.assertIn('code-audit loop is ACTIVE', res['reason'])


if __name__ == '__main__':
    unittest.main()
