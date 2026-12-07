"""Bounded SQLite observation history, separate from device telemetry."""
import json
import sqlite3
import threading
import math
from pathlib import Path


class HistoryStore:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, stamp TEXT NOT NULL, body TEXT NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, stamp TEXT NOT NULL, body TEXT NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS devices (id INTEGER PRIMARY KEY, device TEXT NOT NULL, stamp TEXT NOT NULL, body TEXT NOT NULL)')
        self.db.execute('CREATE INDEX IF NOT EXISTS device_time ON devices(device,stamp)')
        self.db.execute('CREATE TABLE IF NOT EXISTS alerts (id INTEGER PRIMARY KEY, stamp TEXT NOT NULL, body TEXT NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
        self.db.commit()
        self.states = {}
        self.tokens = {}
        self.alert_states = {}
        saved = self.db.execute("SELECT value FROM settings WHERE key='thresholds'").fetchone()
        self.thresholds = json.loads(saved[0]) if saved else {'temperature_c': None, 'humidity_pct': None}

    def set_thresholds(self, values):
        if not isinstance(values, dict) or set(values) != {'temperature_c', 'humidity_pct'}:
            raise ValueError('Expected temperature_c and humidity_pct')
        for key, upper in (('temperature_c', 50), ('humidity_pct', 100)):
            v = values[key]
            if v is not None and (type(v) not in (float, int) or not math.isfinite(v) or not 0 <= v <= upper):
                raise ValueError('Threshold out of sensor range')
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES ('thresholds',?)", (json.dumps(values),))
            self.thresholds = dict(values)

    def alert_status(self):
        with self.lock:
            return {'thresholds': dict(self.thresholds), 'states': dict(self.alert_states)}

    def record_command(self, command, request_id, state,source_mode='serial'):
        from datetime import datetime, timezone
        stamp=datetime.now(timezone.utc).isoformat()
        event={'observed_at':stamp,'device':'C command','previous':command,
               'state':state,'request_id':request_id,'actor':'operator','source_mode':source_mode}
        with self.lock, self.db:
            self.db.execute('INSERT INTO events(stamp,body) VALUES (?,?)',(stamp,json.dumps(event)))

    def append(self, row, snapshot):
        with self.lock, self.db:
            if row is not None:
                self.db.execute('INSERT INTO history(stamp,body) VALUES (?,?)',
                                (row['observed_at'], json.dumps(row, allow_nan=False)))
            for key, item in snapshot['items'].items():
                key=item.get('source_key',key)
                state = item['quality']['state'] if item['ok'] else 'unavailable'
                # A/B have no source freshness: only API availability can be asserted.
                if key in ('A', 'B') and item['ok'] and item.get('transport') != 'mqtt':
                    state = 'api_available'
                values = item.get('values', {})
                token = (item.get('read_at'), state, json.dumps(values, sort_keys=True))
                if self.tokens.get(key) != token:
                    observation = dict(observed_at=snapshot['read_at'], read_at=item.get('read_at'),
                                       device=key, quality=state, values=values if item['ok'] else {})
                    self.db.execute('INSERT INTO devices(device,stamp,body) VALUES (?,?,?)',
                                    (key,snapshot['read_at'],json.dumps(observation,allow_nan=False)))
                    self.tokens[key] = token
                if self.states.get(key) != state:
                    event = dict(observed_at=snapshot['read_at'], device=key,
                                 previous=self.states.get(key), state=state)
                    self.db.execute('INSERT INTO events(stamp,body) VALUES (?,?)',
                                    (snapshot['read_at'], json.dumps(event)))
                    self.states[key] = state
            env = snapshot['items'].get('DHT', {})
            for field, prop in (('temperature_c','AmbientTemperatureC'), ('humidity_pct','RelativeHumidityPct')):
                threshold = self.thresholds[field]
                alarm = 'disabled' if threshold is None else 'unknown'
                value = None
                if threshold is not None and env.get('ok') and env.get('quality',{}).get('state') == 'fresh':
                    try:
                        value = float(env['values'][prop])
                        if math.isfinite(value):
                            alarm = 'high' if value > threshold else 'normal'
                    except (ValueError, TypeError, KeyError):
                        pass
                if self.alert_states.get(field) != alarm:
                    event = dict(observed_at=snapshot['read_at'], field=field,
                                 previous=self.alert_states.get(field), state=alarm,
                                 value=value if value is not None and math.isfinite(value) else None,
                                 threshold=threshold,source_mode=env.get('mode','serial'))
                    self.db.execute('INSERT INTO alerts(stamp,body) VALUES (?,?)',
                                    (snapshot['read_at'],json.dumps(event,allow_nan=False)))
                    self.alert_states[field] = alarm
            self.db.execute('DELETE FROM history WHERE id <= (SELECT MAX(id)-100000 FROM history)')
            self.db.execute('DELETE FROM events WHERE id <= (SELECT MAX(id)-10000 FROM events)')
            self.db.execute('DELETE FROM devices WHERE id <= (SELECT MAX(id)-200000 FROM devices)')
            self.db.execute('DELETE FROM alerts WHERE id <= (SELECT MAX(id)-10000 FROM alerts)')

    def device_rows(self, device, since=None, limit=1200):
        if device not in ('A','B','C','DHT','C_SIM','DHT_SIM'):
            raise ValueError('Invalid device')
        with self.lock:
            sql = 'SELECT body FROM devices WHERE device=?'
            params = [device]
            if since:
                sql += ' AND stamp>=?'
                params.append(since)
            rows = self.db.execute(sql+' ORDER BY id DESC LIMIT ?',params+[min(int(limit),200000)]).fetchall()
        return [json.loads(r[0]) for r in reversed(rows)]

    def rows(self, table='history', since=None, limit=1200,source_mode=None):
        if table not in ('history','events','alerts'):
            raise ValueError('Invalid table')
        limit = min(max(int(limit), 1), 100000)
        with self.lock:
            clause, params = (' WHERE stamp >= ?', [since]) if since else ('', [])
            if source_mode is not None:
                if source_mode not in ('sim','serial'):
                    raise ValueError('Invalid source mode')
                clause+=(' AND ' if clause else ' WHERE ')+"COALESCE(json_extract(body,'$.source_mode'),'serial')=?"
                params.append(source_mode)
            values = self.db.execute('SELECT body FROM '+table+clause+' ORDER BY id DESC LIMIT ?',
                                     params+[limit]).fetchall()
        return [json.loads(x[0]) for x in reversed(values)]

    def close(self):
        with self.lock:
            self.db.close()
