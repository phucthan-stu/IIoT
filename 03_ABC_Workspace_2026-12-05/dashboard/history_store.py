"""Bounded SQLite observation history, separate from device telemetry."""
import json
import sqlite3
import threading
from pathlib import Path


class HistoryStore:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, stamp TEXT NOT NULL, body TEXT NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, stamp TEXT NOT NULL, body TEXT NOT NULL)')
        self.db.commit()
        self.states = {}

    def append(self, row, snapshot):
        with self.lock, self.db:
            if row is not None:
                self.db.execute('INSERT INTO history(stamp,body) VALUES (?,?)',
                                (row['observed_at'], json.dumps(row, allow_nan=False)))
            for key, item in snapshot['items'].items():
                state = item['quality']['state'] if item['ok'] else 'unavailable'
                # A/B have no source freshness: only API availability can be asserted.
                if key in ('A', 'B') and item['ok']:
                    state = 'api_available'
                if self.states.get(key) != state:
                    event = dict(observed_at=snapshot['read_at'], device=key,
                                 previous=self.states.get(key), state=state)
                    self.db.execute('INSERT INTO events(stamp,body) VALUES (?,?)',
                                    (snapshot['read_at'], json.dumps(event)))
                    self.states[key] = state
            self.db.execute('DELETE FROM history WHERE id <= (SELECT MAX(id)-100000 FROM history)')
            self.db.execute('DELETE FROM events WHERE id <= (SELECT MAX(id)-10000 FROM events)')

    def rows(self, table='history', since=None, limit=1200):
        if table not in ('history','events'):
            raise ValueError('Invalid table')
        limit = min(max(int(limit), 1), 100000)
        with self.lock:
            clause, params = (' WHERE stamp >= ?', [since]) if since else ('', [])
            values = self.db.execute('SELECT body FROM '+table+clause+' ORDER BY id DESC LIMIT ?',
                                     params+[limit]).fetchall()
        return [json.loads(x[0]) for x in reversed(values)]

    def close(self):
        with self.lock:
            self.db.close()
