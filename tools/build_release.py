"""Build a versioned release from a reviewed Git snapshot."""
import argparse
import io
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
PRIVATE_NAMES = {'.env', '.secret_key', 'git_token', 'git_HEAD', 'imps_config.toml',
                 'not_first.run', 'mail_credentials.toml', 'reset_credentials.toml'}
KEY_PATTERN = re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----|'
                         rb'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|'
                         rb'AKIA[0-9A-Z]{16}|xkeysib-[A-Za-z0-9-]{30,}')


def release_files(archive):
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as source:
        for member in source:
            if member.isdir():
                continue
            name = member.name
            path = PurePosixPath(name)
            if (not member.isfile() or path.is_absolute() or '..' in path.parts or
                    '.git' in path.parts or name in files):
                raise ValueError(f'Unsafe archive member: {name}')
            if (path.name in PRIVATE_NAMES or 'credentials' in path.name.lower() or
                    path.suffix.lower() in {'.key', '.pem', '.crt', '.p12', '.pfx', '.zip', '.tar', '.db', '.sqlite'} or
                    name.startswith(('deploy/tools/', 'certificates/', 'static/images/qrcodes/')) or
                    (name.startswith('static/images/items/') and name != 'static/images/items/none.jpg') or
                    (name.startswith('static/backup/') and name != 'static/backup/.gitkeep')):
                raise ValueError(f'Private/runtime file: {name}')
            data = source.extractfile(member).read()
            if KEY_PATTERN.search(data):
                raise ValueError(f'Credential signature in: {name}')
            files[name] = data
    version = files.get('VERSION', b'').decode('ascii').strip()
    if not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', version):
        raise ValueError('VERSION must contain major.minor.patch without leading zeros')
    files['first.run'] = b''
    return version, files


def build(ref='HEAD', output_dir=ROOT, expected_version=None):
    archive = subprocess.check_output(['git', '-C', str(ROOT), 'archive', '--format=tar', ref])
    version, files = release_files(archive)
    if expected_version is not None and expected_version != version:
        raise ValueError('Requested version differs from VERSION in the selected snapshot')
    output = Path(output_dir) / f'imps_{version}.zip'
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED) as target:
        for name, data in sorted(files.items()):
            target.writestr(name, data)
    with zipfile.ZipFile(output) as target:
        if target.testzip() is not None:
            raise ValueError('ZIP integrity check failed')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ref', default='HEAD')
    parser.add_argument('--output-dir', type=Path, default=ROOT)
    parser.add_argument('--version', help='Require this version in the selected snapshot')
    args = parser.parse_args()
    try:
        output = build(args.ref, args.output_dir, args.version)
    except (ValueError, FileExistsError) as exc:
        parser.exit(1, f'{exc}\n')
    print(output)


if __name__ == '__main__':
    main()
