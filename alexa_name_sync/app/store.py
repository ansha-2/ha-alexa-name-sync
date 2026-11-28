"""Private, durable state and write-ahead history; no secret in logs."""
import json
import os
from pathlib import Path
import sqlite3
import uuid


class Store:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.root.chmod(0o700)
        self.db = sqlite3.connect(self.root / 'state.sqlite3')
        (self.root / 'state.sqlite3').chmod(0o600)
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS journal (id TEXT PRIMARY KEY, data TEXT NOT NULL)')
        self.db.commit()
        if self.get('schema_version', 1) != 1:
            raise ValueError('unsupported_state_schema')
        self.set('schema_version', 1)
        # A restart after any uncertain write requires explicit review.
        pending = [r for r in self.history() if r['status'] == 'pending']
        if pending:
            self.set('auto', False)
            for row in pending:
                row['status'] = 'uncertain_restart'
                self.record(row)
            self.set('recovery_required', True)

    def get(self, key, default=None):
        row = self.db.execute('SELECT value FROM state WHERE key=?', (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO state VALUES (?,?)', (key, json.dumps(value)))

    def record(self, row):
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO journal VALUES (?,?)', (row['id'], json.dumps(row)))

    def prepare(self, data):
        if len(self.history()) >= 1000:
            raise ValueError('history_full_export_and_review_required')
        row = dict(data, id=uuid.uuid4().hex, status='pending')
        self.record(row)
        return row

    def history(self):
        return [json.loads(r[0]) for r in self.db.execute('SELECT data FROM journal ORDER BY rowid DESC')]

    def close(self):
        self.db.close()
