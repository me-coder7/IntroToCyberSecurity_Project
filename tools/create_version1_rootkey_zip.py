"""Package the frozen baseline and current Rootkey sources for another laptop."""
from __future__ import annotations

import base64
from collections import Counter
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile


WORKSPACE = Path(__file__).resolve().parents[1]
ROOTKEY = Path(r'C:\Users\mohan sai praneeth\Downloads\rootkey-manager-project-2026-10-23')
SOURCES = {'version_1': WORKSPACE / 'version_1', ROOTKEY.name: ROOTKEY}
PACKAGE = 'Password_Manager_Both_Versions'
SKIP_DIRS = {
    '.git', '.codex', '.agents', '.aws', '.ssh', '.idea', '.vscode',
    '.venv', 'venv', 'env', '.deps', '.python-deps', 'node_modules', 'dist', 'build',
    '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache',
    '.ipynb_checkpoints', '.runtime', 'runtime', 'data', '.local', '.build',
    'playwright-report', 'test-results', 'coverage', 'share', 'tmp', 'temp',
    'history',
}
SKIP_SUFFIXES = {
    '.db', '.sqlite', '.sqlite3', '.key', '.pem', '.pfx', '.p12', '.log',
    '.pyc', '.pyo', '.zip', '.7z', '.rar', '.bak', '.tsbuildinfo',
    '.dmp', '.tmp', '.crdownload',
}

GUIDE = r'''# Version 1 and Rootkey sharing package

This package contains two separate applications:

- `version_1`: the original-paper baseline, using React, Python FastAPI and SQLite.
- `rootkey-manager-project-2026-10-23`: the current Rootkey application, using
  React/TypeScript, browser cryptography, Node/Express and SQLite.

The source and relevant research, presentation and report files are included.
Installed dependencies, virtual environments, build caches, local databases,
encryption keys, credentials and runtime/browser-profile files are excluded.
Each recipient must register their own accounts. The original projects were not
modified to create this package.

## 1. Prerequisites

- Install Node.js 24 or newer, including npm.
- Install Python 3.11 or newer for Version 1. Python 3.13 was used on the source laptop.
- Internet access is needed to install dependencies once.
- Extract the ZIP completely. Do not run files inside the ZIP viewer.

The commands below use Windows PowerShell. `npm.cmd` avoids PowerShell script
execution-policy problems. Replace `C:\path\to` with your extraction location.

```powershell
node --version
npm.cmd --version
python --version
```

If `python` is unavailable but the Python launcher is installed, use `py` instead
of `python` when creating the virtual environment. Reopen PowerShell after
installing prerequisites.

## 2. Rootkey application

### Install dependencies once

```powershell
cd "C:\path\to\Password_Manager_Both_Versions\rootkey-manager-project-2026-10-23"
npm.cmd ci
```

### Run both frontend and backend in one terminal

```powershell
cd "C:\path\to\Password_Manager_Both_Versions\rootkey-manager-project-2026-10-23"
npm.cmd run dev
```

Open **http://127.0.0.1:5173**.
The backend listens on **http://127.0.0.1:4174** and is started automatically.
The backend health URL is **http://127.0.0.1:4174/api/health**.

If you prefer separate terminals, run `npm.cmd run dev:server` in one and
`npm.cmd run dev:web` in the other, both from the Rootkey project folder.
Use either this option or `npm.cmd run dev`, not both simultaneously.

Register a new email and master password, then save your own recovery code
privately. Optional TOTP enrollment uses an authenticator app. Rootkey does not
send SMS OTPs or print authenticator codes in the terminal.

Use the exact same address and browser profile each time. The vault and device
key are in browser IndexedDB. Clearing browser site data can remove them. The
recovery code alone cannot restore deleted vault ciphertext and account records.
The backend creates its own `.local` directory on first startup.

## 3. Version 1 baseline

### Install backend dependencies once

```powershell
cd "C:\path\to\Password_Manager_Both_Versions\version_1\backend"
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Install frontend dependencies once

```powershell
cd "C:\path\to\Password_Manager_Both_Versions\version_1\frontend"
npm.cmd ci
```

### Terminal 1 for the backend

```powershell
cd "C:\path\to\Password_Manager_Both_Versions\version_1\backend"
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Terminal 2 for the frontend

```powershell
cd "C:\path\to\Password_Manager_Both_Versions\version_1\frontend"
npm.cmd run dev -- --host 127.0.0.1 --port 5176 --strictPort
```

Open **http://127.0.0.1:5176**.
The backend health URL is **http://127.0.0.1:8000/api/health**.

Version 1 normally defaults to port 5173. The command above uses 5176 so it can
run alongside Rootkey without a port conflict; the Vite proxy still uses 8000.

Register your own demo account. After clicking Send OTP, read the six-digit
development code in the Version 1 backend terminal. No actual SMS is sent.
The backend creates a new database under `backend/data` on first startup.

## 4. Later launches and stopping

Dependency installation is needed only once unless package requirements change.
On later launches, repeat only the run commands. Keep the server terminals open.
Press Ctrl+C in each running terminal to stop its server. For the combined
Rootkey command, Ctrl+C stops both processes.

If a port is occupied, stop the old copy of that application before restarting.
Avoid changing the Rootkey origin after creating a vault. If the page cannot
reach its API, confirm the backend is running and read its terminal errors.

## Research evidence

Retained evaluation data and screenshots use synthetic demonstration inputs.
Recorded timings describe the original evaluation laptop, not the recipient's
machine. Some saved research files retain source-machine paths; the run commands
above are the application setup instructions for this sharing package.

`PACKAGE_MANIFEST.json` records included files and SHA-256 hashes. Private local
configuration, the sender's accounts and live browser data are not included.
'''


def excluded_file(name: str) -> bool:
    lower = name.lower()
    return (
        lower.startswith('.env')
        or lower.endswith('.env')
        or lower in {'.ds_store', 'thumbs.db', '.coverage', 'desktop.ini'}
        or lower.startswith(('~$', 'credentials', 'secrets'))
        or Path(lower).suffix in SKIP_SUFFIXES
        or bool(re.search(r'\.(?:db|sqlite3?)(?:-|$)', lower))
        or any(x in lower for x in ('recovery-kit', 'development-device-key'))
    )


def files_for(root: Path, alias: str):
    def onerror(error):
        raise error

    for current, dirs, files in os.walk(root, followlinks=False, onerror=onerror):
        base = Path(current)
        dirs[:] = sorted(
            n for n in dirs
            if n.lower() not in SKIP_DIRS
            and not (base / n).is_symlink()
            and not getattr(base / n, 'is_junction', lambda: False)()
            and not (alias == 'version_1' and n in {'version_1', 'version_2'})
        )
        for name in sorted(files):
            path = base / name
            if excluded_file(name) or path.is_symlink():
                continue
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError('A file resolved outside its selected source folder.')
            yield path


def known_private_values():
    values = set()
    for root in SOURCES.values():
        for env in (root / '.env', root / 'backend/.env', root / '.env.local'):
            if not env.is_file():
                continue
            for line in env.read_text(encoding='utf-8-sig').splitlines():
                key, sep, value = line.partition('=')
                value = value.strip().strip('"\'')
                if sep and len(value) >= 12 and re.search(r'TOKEN|SECRET|PASSWORD|KEY|SID', key.upper()):
                    values.add(value.encode())
    keyfile = ROOTKEY / '.local/otp-encryption.key'
    if keyfile.is_file():
        key = keyfile.read_bytes()
        if len(key) == 32:
            values.update((key, key.hex().encode(), base64.b64encode(key)))
    return values


def main():
    output = WORKSPACE / 'share'
    output.mkdir(exist_ok=True)
    archive = output / 'Version_1_and_Rootkey_2026-10-28.zip'
    if archive.exists():
        archive = output / ('Version_1_and_Rootkey_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '.zip')
    for root in SOURCES.values():
        if not root.is_dir():
            raise ValueError('One of the selected project folders is unavailable.')

    private = known_private_values()
    manifest = {
        'package': PACKAGE,
        'prepared_date': '2026-10-28',
        'projects': list(SOURCES),
        'excluded_directories': sorted(SKIP_DIRS),
        'notes': 'Source and retained research only; install dependencies and create new local accounts.',
        'files': [],
    }
    counts = Counter()
    total = 0
    try:
        with ZipFile(archive, 'x', compression=ZIP_DEFLATED, compresslevel=6) as z:
            guide = GUIDE.encode('utf-8')
            z.writestr(PACKAGE + '/START_HERE.md', guide)
            manifest['files'].append({'path': 'START_HERE.md', 'bytes': len(guide), 'sha256': hashlib.sha256(guide).hexdigest()})
            for alias, root in SOURCES.items():
                for source in files_for(root, alias):
                    content = source.read_bytes()
                    if any(secret in content for secret in private):
                        raise ValueError('An included file contains a known local private value; packaging stopped without displaying it.')
                    relative = alias + '/' + source.relative_to(root).as_posix()
                    z.writestr(PACKAGE + '/' + relative, content)
                    manifest['files'].append({'path': relative, 'bytes': len(content), 'sha256': hashlib.sha256(content).hexdigest()})
                    counts[alias] += 1
                    total += len(content)
            z.writestr(PACKAGE + '/PACKAGE_MANIFEST.json', json.dumps(manifest, indent=2).encode())

        expected = {
            'START_HERE.md', 'PACKAGE_MANIFEST.json',
            'version_1/backend/requirements.txt', 'version_1/backend/app/main.py',
            'version_1/backend/app/services/original_password_generator.py',
            'version_1/frontend/package.json', 'version_1/frontend/package-lock.json',
            'version_1/frontend/vite.config.js', 'version_1/frontend/src/main.jsx',
            ROOTKEY.name + '/package.json', ROOTKEY.name + '/package-lock.json',
            ROOTKEY.name + '/src/main.tsx', ROOTKEY.name + '/src/crypto.ts',
            ROOTKEY.name + '/src/db.ts', ROOTKEY.name + '/backend/server.mjs',
            ROOTKEY.name + '/public/argon2.wasm', ROOTKEY.name + '/vite.config.ts',
        }
        with ZipFile(archive) as z:
            if z.testzip() is not None:
                raise ValueError('ZIP integrity verification failed.')
            names = set(z.namelist())
            if not {PACKAGE + '/' + n for n in expected}.issubset(names):
                raise ValueError('Required application or setup files are missing.')
            for name in names:
                relative = Path(name).relative_to(PACKAGE)
                if any(p.lower() in SKIP_DIRS for p in relative.parts[:-1]) or excluded_file(relative.name):
                    raise ValueError('Excluded private or generated content was found in the ZIP.')
            for record in manifest['files']:
                content = z.read(PACKAGE + '/' + record['path'])
                if hashlib.sha256(content).hexdigest() != record['sha256']:
                    raise ValueError('An archived file does not match its manifest hash.')
            for alias, root in SOURCES.items():
                for record in manifest['files']:
                    prefix = alias + '/'
                    if record['path'].startswith(prefix):
                        source = root / record['path'][len(prefix):]
                        if hashlib.sha256(source.read_bytes()).hexdigest() != record['sha256']:
                            raise ValueError('A source file changed during packaging.')
        summary = {
            'archive': str(archive), 'archive_bytes': archive.stat().st_size,
            'uncompressed_source_bytes': total, 'files_per_project': dict(counts),
            'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
            'integrity_and_manifest_checks': 'pass',
            'source_snapshot_matches': True,
            'private_and_generated_file_exclusion': 'pass',
            'known_local_secret_scan': 'pass',
        }
        (output / (archive.stem + '.verification.json')).write_text(json.dumps(summary, indent=2), encoding='utf-8')
        print(json.dumps(summary, indent=2))
    except Exception:
        if archive.exists():
            archive.unlink()
        raise


if __name__ == '__main__':
    main()
