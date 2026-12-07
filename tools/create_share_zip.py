r"""Create a source/research ZIP without local credentials, vaults or dependencies.

Run from Command Prompt: python tools\create_share_zip.py
Uses only Python's standard library; never modifies the source files.
"""
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import sys
from zipfile import ZipFile, ZIP_DEFLATED


ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {
    '.git', '.codex', '.agents', '.aws', '.ssh', '.idea', '.vscode',
    '.venv', 'venv', '.deps', 'node_modules', 'dist', 'build',
    '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache',
    '.ipynb_checkpoints', '.runtime', 'runtime', 'data',
    'playwright-report', 'test-results', 'coverage', '.coverage',
    'share', 'tmp', 'temp',
}
PRIVATE_SUFFIXES = {
    '.db', '.sqlite', '.sqlite3', '.key', '.pem', '.pfx', '.p12',
    '.log', '.pyc', '.pyo', '.zip', '.7z', '.rar', '.bak',
}


def private_name(name):
    lower = name.lower()
    if lower.startswith('.env') and lower != '.env.example':
        return True
    if lower.endswith('.env') or lower.startswith(('credentials', 'secrets')):
        return True
    if any(marker in lower for marker in ('recovery-kit', 'recovery-key', 'development-device-key')):
        return True
    return Path(lower).suffix in PRIVATE_SUFFIXES or bool(re.search(r'\.(?:db|sqlite3?)(?:-|$)', lower))


def local_secrets():
    """Read private envs only for comparison; never print their values."""
    values = set()
    for env in (ROOT / '.env', ROOT / 'version_1/backend/.env', ROOT / 'version_2/backend/.env'):
        if not env.is_file():
            continue
        for line in env.read_text(encoding='utf-8-sig').splitlines():
            key, sep, value = line.partition('=')
            if sep and re.search(r'TOKEN|SECRET|PASSWORD|KEY|ACCOUNT_SID|SERVICE_SID', key.upper()):
                value = value.strip().strip('\"\'')
                if len(value) >= 12:
                    values.add(value.encode())
    return values


def source_files():
    for current, dirs, files in os.walk(ROOT, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d.lower() not in EXCLUDED_DIRS
                         and not (Path(current) / d).is_symlink()
                         and not getattr(Path(current) / d, 'is_junction', lambda: False)())
        for name in sorted(files):
            path = Path(current) / name
            if private_name(name) or path.is_symlink():
                continue
            if not path.resolve().is_relative_to(ROOT):
                continue
            yield path


def main():
    destination = ROOT / 'share'
    destination.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    archive = destination / f'ICS_Project-share-{stamp}.zip'
    secrets = local_secrets()
    count = 0
    try:
        with ZipFile(archive, 'x', compression=ZIP_DEFLATED, compresslevel=6) as output:
            for path in source_files():
                content = path.read_bytes()
                # Refuse the archive if an included file contains a known env secret.
                if any(secret in content for secret in secrets):
                    raise ValueError('A source file contains a known private environment value. ZIP creation stopped; no secret was displayed.')
                if path.name == '.env.example':
                    # Package a fixed safe template even if someone later edits the example.
                    if path.relative_to(ROOT).as_posix() == 'version_2/backend/.env.example':
                        content = (ROOT / 'tools/share.env.example').read_bytes()
                    elif re.search(rb'(?:AC|VA)[0-9a-fA-F]{32}', content):
                        raise ValueError('An example configuration appears to contain a real Twilio identifier. Restore placeholders before sharing.')
                output.writestr('ICS_Project/' + path.relative_to(ROOT).as_posix(), content)
                count += 1
        with ZipFile(archive) as result:
            if result.testzip() is not None:
                raise ValueError('ZIP integrity verification failed.')
            if 'ICS_Project/RUN_ON_ANOTHER_LAPTOP.md' not in result.namelist():
                raise ValueError('The friend setup guide is missing.')
        print(f'Created: {archive}')
        print(f'Included files: {count}; size: {archive.stat().st_size / 1024 / 1024:.2f} MB')
        print('Excluded private configuration, vault databases, keys, runtime files and installed dependencies.')
        print('Known local environment-secret scan and ZIP integrity check passed.')
        print('Send this ZIP. Your friend should extract it and read RUN_ON_ANOTHER_LAPTOP.md.')
    except Exception:
        if archive.exists():
            archive.unlink()
        raise


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Avoid displaying arbitrary third-party exception content or secret values.
        if isinstance(error, ValueError):
            print(str(error), file=sys.stderr)
        else:
            print('ZIP creation failed. Check that project files are readable and share/ is writable.', file=sys.stderr)
        sys.exit(1)
