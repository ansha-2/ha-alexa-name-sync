#!/usr/bin/env python3
"""Maintainer tool: resolve exact-version PyPI SHA256 wheel hashes, amd64 only."""
import concurrent.futures
import json
from pathlib import Path
import urllib.request
p=Path(__file__).resolve().parents[1]/'alexa_name_sync/requirements.txt'
rows=[r.split(' \\')[0] for r in p.read_text().splitlines() if r and not r.startswith((' ','#'))]
def fetch(row):
 name,version=row.split('==')
 with urllib.request.urlopen(f'https://pypi.org/pypi/{name}/{version}/json',timeout=30) as response: data=json.load(response)
 files=[]
 for f in data['urls']:
  fn=f['filename']
  if not fn.endswith('.whl'): continue
  if ('none-any' in fn or ('manylinux' in fn and 'x86_64' in fn and ('cp312' in fn or 'abi3' in fn))): files.append(f['digests']['sha256'])
 if not files: raise RuntimeError('no_matching_wheel:'+name)
 return row + ' \\\n' + ' \\\n'.join('    --hash=sha256:'+v for v in sorted(set(files)))
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool: locked=list(pool.map(fetch,rows))
p.write_text('# CPython 3.12 / Linux amd64. Regenerate with tools/lock_dependencies.py.\n'+'\n'.join(locked)+'\n')
print('locked_packages',len(locked))
