#!/usr/bin/env python3
"""Deterministic source-only local add-on bundle; explicit file allowlist."""
import hashlib
from pathlib import Path
import tarfile
import io

ROOT = Path(__file__).resolve().parents[1]
FILES = ['config.yaml', 'Dockerfile', 'requirements.txt', 'run.py', '.dockerignore',
         'README.md', 'DOCS.md', 'CHANGELOG.md']
FILES += ['app/' + p.name for p in sorted((ROOT/'alexa_name_sync/app').iterdir()) if p.suffix in ('.py', '.html', '.mjs')]
output = ROOT/'dist'
output.mkdir(exist_ok=True)
archive = output/'alexa-name-sync-0.1.16.tar'
with tarfile.open(archive, 'w') as tar:
    for name in FILES:
        data = (ROOT/'alexa_name_sync'/name).read_bytes()
        info = tarfile.TarInfo('alexa_name_sync/'+name)
        info.size, info.mtime, info.mode = len(data), 0, 0o644
        info.uid = info.gid = 0
        tar.addfile(info, io.BytesIO(data))
print(archive)
print(hashlib.sha256(archive.read_bytes()).hexdigest())
