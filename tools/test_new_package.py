#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Phosphor Works Team
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of tools/new-package and of the check that it puts in each package."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW = HERE / 'new-package'
TOKEN = r'@[a-z]+@'


def run(*args, cwd=None):
    return subprocess.run([sys.executable, '-I', *map(str, args)], capture_output=True, text=True, cwd=cwd,
                          timeout=60)


VALUES = {'id': 'hello', 'name': 'Hello "world"', 'description': 'Says hello when it loads.',
          'author': 'Alice Example', 'license': 'MIT'}


def arguments(**changes):
    """The options of new-package, with the values of changes."""
    return [f'--{key}={value}' for key, value in {**VALUES, **changes}.items()]


ARGS = arguments()


def pe_stub():
    data = bytearray(0x80)
    data[0:2] = b'MZ'
    data[0x3c:0x40] = (0x40).to_bytes(4, 'little')
    data[0x40:0x44] = b'PE\0\0'
    return bytes(data)


class NewPackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # One generated package that each check test copies, to keep the tests fast.
        cls.base_tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.base_tmp.name) / 'base'
        result = run(NEW, cls.base, *ARGS)
        assert result.returncode == 0, result.stderr

    @classmethod
    def tearDownClass(cls):
        cls.base_tmp.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, directory='pkg', *extra, **changes):
        target = self.root / directory
        result = run(NEW, target, *arguments(**changes), *extra)
        self.assertEqual(result.returncode, 0, result.stderr)
        return target

    def copy(self, directory='pkg'):
        target = self.root / directory
        shutil.copytree(self.base, target)
        return target

    def check(self, target, *extra):
        return run(target / '.github' / 'check-package.py', *extra, target)

    def assertRefused(self, target, why):
        result = self.check(target)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(why, result.stderr)

    def test_a_package_passes_its_check(self):
        target = self.make()
        manifest = json.loads((target / 'package.json').read_text())
        self.assertEqual(manifest['id'], 'hello')
        self.assertEqual(manifest['name'], 'Hello "world"')
        self.assertEqual(manifest['kind'], 'package')
        init = (target / 'init.luau').read_text()
        self.assertIn('SPDX-License-Identifier: MIT', init)
        self.assertIn('Alice Example', init)
        self.assertIn('afterglow.log("hello "', init)
        readme = (target / 'README.md').read_text()
        self.assertIn('afterglow pkg add gh:OWNER/hello', readme)
        self.assertIn('The package is MIT.', readme)
        for path in target.rglob('*'):
            if path.is_file() and path.name != 'CC0-1.0.txt':
                self.assertNotRegex(path.read_text(), TOKEN, path)
        self.assertTrue((target / 'LICENSES' / 'CC0-1.0.txt').is_file())
        self.assertIn('SPDX-License-Identifier = "MIT"', (target / 'REUSE.toml').read_text())
        result = self.check(target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.check(target, '--tag', 'v0.1.0').returncode, 0)
        result = self.check(target, '--tag', 'v0.2.0')
        self.assertEqual(result.returncode, 1)
        self.assertIn('differ', result.stderr)

    def test_a_library_passes_its_check(self):
        target = self.make('lib', '--library')
        self.assertEqual(json.loads((target / 'package.json').read_text())['kind'], 'library')
        self.assertIn('return M', (target / 'init.luau').read_text())
        readme = (target / 'README.md').read_text()
        self.assertIn('"hello": {"source": "gh:OWNER/hello", "version": "^0.1"}', readme)
        self.assertIn('require("@hello")', readme)
        self.assertEqual(self.check(target).returncode, 0)

    def test_user_text_is_not_substituted_again(self):
        target = self.make('tokens', name='Uses @id@', description='Says @author@ and @license@.')
        self.assertEqual(json.loads((target / 'package.json').read_text())['name'], 'Uses @id@')
        readme = (target / 'README.md').read_text()
        self.assertIn('# Uses @id@', readme)
        self.assertIn('Says @author@ and @license@.', readme)

    def test_the_check_refuses_what_the_installer_refuses(self):
        cases = [
            ('helper.so', b'x', 0o644, 'code of a kind'),
            ('run.py', b'print()', 0o644, 'code of a kind'),
            ('view.qml', b'Item {}', 0o644, 'code of a kind'),
            ('blur.comp', b'void main() {}', 0o644, 'code of a kind'),
            ('data.bin2', b'\x7fELF\x02', 0o644, 'binary'),
            ('plugin.dat', b'\0asm\1\0\0\0', 0o644, 'binary'),
            ('tool.dat', b'\xcf\xfa\xed\xfe' + bytes(28), 0o644, 'binary'),
            ('setup.dat', pe_stub(), 0o644, 'binary'),
            ('hook', b'#!/bin/sh\n', 0o644, '#!'),
            ('tool.luau', b'return {}', 0o755, 'executable'),
            ('big.png', b'\0' * (4 * 1024 * 1024 + 1), 0o644, 'is larger than'),
            ('a/' * 16 + 'deep.txt', b'x', 0o644, 'deeper than 16'),
            ('back\\slash.txt', b'x', 0o644, 'backslash'),
        ]
        for name, data, mode, why in cases:
            with self.subTest(name=name[:40]):
                target = self.copy('refuse')
                path = target / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                os.chmod(path, mode)
                self.assertRefused(target, why)
                shutil.rmtree(target)

    def test_the_check_accepts_data(self):
        target = self.copy()
        (target / 'images').mkdir()
        (target / 'images' / 'logo.png').write_bytes(b'\x89PNG\r\n')
        # Text that starts with MZ is not a PE program.
        (target / 'notes.txt').write_bytes(b'MZ is a text file' + b' ' * 0x40)
        (target / 'shader.frag').write_text('void main() {}\n')
        # A dot directory is not part of the package, and a link is left out.
        (target / '.github' / 'build.sh').write_text('#!/bin/sh\n')
        (target / 'link.py').symlink_to('/bin/sh')
        result = self.check(target)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_the_check_counts_files(self):
        target = self.copy()
        (target / 'data').mkdir()
        for i in range(1024):
            (target / 'data' / f'{i}.txt').touch()
        self.assertRefused(target, 'more than 1024 files')

    def test_the_check_reads_git(self):
        if not shutil.which('git'):
            self.skipTest('git is not installed')
        target = self.copy()
        (target / 'untracked.py').write_text('print()\n')
        git = ['git', '-C', str(target), '-c', 'user.name=t', '-c', 'user.email=t@example.org']
        subprocess.run([*git, 'init', '-q'], check=True, timeout=60)
        subprocess.run([*git, 'add', 'package.json', 'init.luau'], check=True, timeout=60)
        # Git leaves out the untracked file, and its mode decides what is executable.
        result = self.check(target)
        self.assertEqual(result.returncode, 0, result.stderr)
        subprocess.run([*git, 'update-index', '--chmod=+x', 'init.luau'], check=True, timeout=60)
        self.assertRefused(target, 'init.luau is executable')
        # A name that no file system here can hold, from the index alone.
        blob = subprocess.run([*git, 'hash-object', '-w', '--stdin'], input=b'', capture_output=True, check=True,
                              timeout=60).stdout.decode().strip()
        long_name = 'n' * 256 + '.txt'
        subprocess.run([*git, 'update-index', '--add', '--cacheinfo', f'100644,{blob},{long_name}'], check=True,
                       timeout=60)
        self.assertRefused(target, 'longer than 255 bytes')

    def test_the_check_refuses_a_bad_manifest(self):
        manifest = json.loads((self.base / 'package.json').read_text())
        dep = 'dependency fmt'
        cases = [
            ('id', {'id': '-bad'}, 'id must be'),
            ('id type', {'id': 5}, 'id must be'),
            ('version', {'version': '1.0'}, 'version must be X.Y.Z'),
            ('version type', {'version': 1}, 'version must be X.Y.Z'),
            ('api_version', {'api_version': 2}, 'api_version must be 1'),
            ('api_version text', {'api_version': '1'}, 'api_version must be 1'),
            ('api_version bool', {'api_version': True}, 'api_version must be 1'),
            ('kind', {'kind': 'plugin'}, 'kind must be'),
            ('name control', {'name': 'a\nb'}, 'name must be text'),
            ('name bidi', {'name': 'a‮b'}, 'name must be text'),
            ('name length', {'name': '\U0001F600' * 33}, 'name must be text of 1 to 64 UTF-16 units'),
            ('description', {'description': 'x' * 513}, 'description must be text'),
            ('permission unknown', {'permissions': {'net': 'x'}}, 'permission net is unknown'),
            ('permission reason', {'permissions': {'process': 'a b'}}, 'the reason of permission process'),
            ('permission length', {'permissions': {'process': '\U0001F600' * 257}}, 'the reason of permission'),
            ('library permissions', {'kind': 'library', 'permissions': {'process': 'Runs git.'}},
             'a library declares no permissions'),
            ('dependencies type', {'dependencies': []}, 'dependencies must map'),
            ('too many', {'dependencies': {f'd{i}': {'source': 'gh:a/b'} for i in range(33)}},
             'at most 32 dependencies'),
            ('bad key', {'dependencies': {'-x': {'source': 'gh:a/b'}}}, 'dependency -x must be a package ID'),
            ('self', {'dependencies': {'hello': {'source': 'gh:a/b'}}}, 'cannot depend on itself'),
            ('short form range', {'dependencies': {'fmt': 'latest'}}, f'{dep}: the version range "latest"'),
            ('number', {'dependencies': {'fmt': 3}}, f'{dep} must be a version range or an object'),
            ('neither', {'dependencies': {'fmt': {'version': '1.0.0'}}}, f'{dep} needs either'),
            ('both', {'dependencies': {'fmt': {'path': 'fmt', 'source': 'gh:a/b'}}}, f'{dep} needs either'),
            ('path outside', {'dependencies': {'fmt': {'path': '../fmt', 'version': '1.0.0'}}},
             f'{dep} needs a path in the package'),
            ('path absolute', {'dependencies': {'fmt': {'path': '/fmt', 'version': '1.0.0'}}},
             f'{dep} needs a path in the package'),
            ('path dot', {'dependencies': {'fmt': {'path': 'a/..', 'version': '1.0.0'}}},
             f'{dep} needs a path in the package'),
            ('path backslash', {'dependencies': {'fmt': {'path': 'a\\b', 'version': '1.0.0'}}},
             f'{dep} needs a path in the package'),
            ('path empty', {'dependencies': {'fmt': {'path': '', 'version': '1.0.0'}}},
             f'{dep} needs a path in the package'),
            ('path range', {'dependencies': {'fmt': {'path': 'fmt', 'version': '^1.0'}}},
             f'{dep} needs a path in the package'),
            ('source empty', {'dependencies': {'fmt': {'source': ''}}}, f'{dep} needs a source of 1 to 512'),
            ('source long', {'dependencies': {'fmt': {'source': 'x' * 513}}}, f'{dep} needs a source of 1 to 512'),
            ('version number', {'dependencies': {'fmt': {'source': 'gh:a/fmt', 'version': 1}}},
             f'{dep} needs a source and a version range, as text'),
            ('range star', {'dependencies': {'fmt': {'source': 'gh:a/fmt', 'version': '* 1.0'}}},
             'joins * with another comparator'),
            ('range comparators', {'dependencies': {'fmt': {'source': 'gh:a/fmt', 'version': '>1 >1 >1 >1 >1'}}},
             'more than 4 comparators'),
            ('range text', {'dependencies': {'fmt': {'source': 'gh:a/fmt', 'version': 'latest'}}},
             'has the comparator "latest"'),
            ('range leading zero', {'dependencies': {'fmt': {'source': 'gh:a/fmt', 'version': '^01.0'}}},
             'has the comparator'),
            ('range long', {'dependencies': {'fmt': {'source': 'gh:a/fmt', 'version': '1' * 129}}},
             'must have 1 to 128 characters'),
            ('range empty', {'dependencies': {'fmt': {'source': 'gh:a/fmt', 'version': '   '}}},
             'must have 1 to 128 characters'),
            ('range none', {'dependencies': {'fmt': {'source': 'gh:a/fmt', 'version': '>999999'}}},
             'contains no version'),
        ]
        target = self.copy()
        for label, change, why in cases:
            with self.subTest(label):
                (target / 'package.json').write_text(json.dumps({**manifest, **change}))
                self.assertRefused(target, why)
        (target / 'package.json').write_text('[]')
        self.assertRefused(target, 'not a JSON object')
        (target / 'package.json').write_text(' ' * (64 * 1024 + 1))
        self.assertRefused(target, 'larger than 64 KiB')
        # These dependencies install.
        manifest['dependencies'] = {
            'a': {'source': 'gh:x/a'},
            'b': {'source': 'gh:x/b', 'version': '>=1.2 <2'},
            'c': {'source': 'gh:x/c', 'version': '^0.1'},
            'd': {'source': 'gh:x/d', 'version': '~1.2.3'},
            'e': {'source': 'gh:x/e', 'version': ''},
            'f': {'path': 'vendor/./f', 'version': '1.0.0'},
            # The short form: a library of the package index that gave the package.
            'g': '^0.3',
        }
        manifest['api_version'] = 1.0
        (target / 'package.json').write_text(json.dumps(manifest))
        result = self.check(target)
        self.assertEqual(result.returncode, 0, result.stderr)
        # A missing version is not printed as None.
        del manifest['version']
        (target / 'package.json').write_text(json.dumps(manifest))
        result = self.check(target, '--tag', 'v0.1.0')
        self.assertNotIn('None', result.stderr)
        self.assertIn('the tag v0.1.0 and the version of package.json differ', result.stderr)

    def test_refuses_bad_arguments(self):
        cases = [
            ('id', arguments(id='-bad'), 'an ID is'),
            ('license', arguments(license='MIT; rm'), '--license takes'),
            ('license words', arguments(license='MIT or GPL'), '--license takes'),
            ('control', arguments(name='a\tb'), '--name must be text'),
            ('bidi', arguments(description='a⁦b'), '--description must be text'),
            ('long name', arguments(name='x' * 65), '--name must be text of 1 to 64 UTF-16 units'),
            ('wide name', arguments(name='\U0001F600' * 33), '--name must be text of 1 to 64 UTF-16 units'),
            ('empty name', arguments(name='  '), '--name must be text'),
            ('heading', arguments(name='# Hello'), '--name must not start with'),
            ('html', arguments(description='<b>x</b>'), '--description must not start with'),
            ('code', arguments(description='`x`'), '--description must not start with'),
            ('comment end', arguments(author='Alice --> x'), '--author must not contain -->'),
            ('long author', arguments(author='x' * 129), '--author must be text'),
        ]
        for label, args, why in cases:
            with self.subTest(label):
                result = run(NEW, self.root / 'x', *args)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(why, result.stderr)
                self.assertEqual(list(self.root.iterdir()), [])
        self.make('taken')
        result = run(NEW, self.root / 'taken', *ARGS)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('exists', result.stderr)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ['taken'])


if __name__ == '__main__':
    unittest.main()
