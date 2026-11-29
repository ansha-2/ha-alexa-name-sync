"""Prepare only the mounted data directory, then permanently drop privileges."""
import os
from pathlib import Path

os.umask(0o077)
path = Path('/data')
path.mkdir(exist_ok=True)
if path.is_symlink():
    raise SystemExit('invalid_data_directory')
if os.getuid() == 0:
    os.chown(path, 1000, 1000)
    os.chmod(path, 0o700)
    os.setgroups([])
    os.setgid(1000)
    os.setuid(1000)
os.execv('/usr/local/bin/python', ['python', '/app/server.py'])
