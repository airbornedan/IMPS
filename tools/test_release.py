"""Release identity, archive safety and installed version display."""
import io
from pathlib import Path
import runpy
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from jinja2 import Environment
import build_release as release


def archive(files):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode='w') as target:
        for name, data in files.items():
            member = tarfile.TarInfo(name)
            member.size = len(data)
            target.addfile(member, io.BytesIO(data))
    return output.getvalue()


class ReleaseTests(unittest.TestCase):
    def test_version_and_first_run(self):
        version, files = release.release_files(archive({'VERSION': b'1.2.3\n', 'README.md': b'Public'}))
        self.assertEqual(version, '1.2.3')
        self.assertEqual(files['first.run'], b'')

    def test_invalid_and_missing_versions(self):
        for version in (b'', b'1.2', b'01.2.3', b'1.2.2026-11-11', b'../1.2.3'):
            with self.subTest(version=version), self.assertRaises(ValueError):
                release.release_files(archive({'VERSION': version}))

    def test_private_runtime_files_rejected(self):
        for name in ('imps_config.toml', '.env', 'deploy/mail_credentials.toml', 'git_token',
                     '.secret_key', 'certificates/server.key', 'static/images/items/private.jpg',
                     'static/backup/private.sql', 'static/images/qrcodes/box.png', 'deploy/tools/reset.py'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                release.release_files(archive({'VERSION': b'1.0.0', name: b'private'}))

    def test_private_key_signature_rejected(self):
        with self.assertRaises(ValueError):
            release.release_files(archive({'VERSION': b'1.0.0', 'unusual.txt': b'-----BEGIN ' + b'PRIVATE KEY-----'}))

    def test_unsafe_paths_and_symlinks_rejected(self):
        for name in ('../outside', '/absolute', '.git/config'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                release.release_files(archive({'VERSION': b'1.0.0', name: b''}))
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode='w') as target:
            member = tarfile.TarInfo('config-link');member.type = tarfile.SYMTYPE;member.linkname = '/private'
            target.addfile(member)
        with self.assertRaises(ValueError):
            release.release_files(out.getvalue())

    def test_examples_and_placeholder_image_allowed(self):
        files = {'VERSION': b'1.0.0', 'imps_config.toml.example': b'password = "example"',
                 'deploy/docker/.env.example': b'example', 'static/images/items/none.jpg': b'image'}
        self.assertEqual(release.release_files(archive(files))[1]['static/images/items/none.jpg'], b'image')

    def test_build_uses_snapshot_version_and_refuses_overwrite_or_mismatch(self):
        folder = Path(tempfile.mkdtemp(prefix='imps-release-test-', dir=Path.home()/'.cache'))
        self.addCleanup(subprocess.run, ['gio', 'trash', '--', str(folder)], check=True)
        sample = archive({'VERSION': b'1.2.3', 'README.md': b'Snapshot README'})
        with patch.object(release.subprocess, 'check_output', return_value=sample):
            with self.assertRaises(ValueError):
                release.build('reviewed-tree', folder, '9.9.9')
            output = release.build('reviewed-tree', folder)
            self.assertEqual(output.name, 'imps_1.2.3.zip')
            original = output.read_bytes()
            with self.assertRaises(FileExistsError):
                release.build('reviewed-tree', folder)
            self.assertEqual(output.read_bytes(), original)
        with zipfile.ZipFile(output) as zipped:
            self.assertEqual(zipped.read('VERSION'), b'1.2.3')
            self.assertEqual(zipped.read('README.md'), b'Snapshot README')
            self.assertIn('first.run', zipped.namelist())
            self.assertIsNone(zipped.testzip())

    def test_footer_displays_single_version_source(self):
        version = runpy.run_path(str(release.ROOT/'app/version.py'))['__version__']
        template = Environment(autoescape=True).from_string((release.ROOT/'templates/includes/footer.html').read_text())
        html = template.render(imps_version=version, logged_in=False)
        self.assertIn(f'IMPS {version}', html)
        self.assertNotIn('href="/logout"', html)


if __name__ == '__main__':
    unittest.main()
