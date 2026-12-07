"""Local dashboard: verified MQTT snapshots by default; optional legacy HTTP reader."""
import argparse
import base64
import copy
import csv
import io
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from history_store import HistoryStore
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import secrets
import os
from http.cookies import SimpleCookie
from operator_auth import OperatorAuth
import threading
import time
from pathlib import Path
import urllib.request
import urllib.parse

ROOT = Path(__file__).resolve().parent
PREFIX = 'urn:university:aas-demo:'
MODELS = {
    'A': (PREFIX+'shell:motor-a', PREFIX+'submodel:motor-a:operational'),
    'B': (PREFIX+'shell:motor-b', PREFIX+'submodel:motor-b:operational'),
    'C': (PREFIX+'shell:motor-c-stepper-hardware', PREFIX+'submodel:motor-c-stepper:hardware-telemetry'),
    'DHT': (PREFIX+'shell:motor-c-stepper-hardware', PREFIX+'submodel:motor-c-stepper:environment-telemetry'),
}


def utc():
    return datetime.now(timezone.utc).isoformat()


def boolean(value):
    if value is True or value == 'true':
        return True
    if value is False or value == 'false':
        return False
    return None


def quality(values, now):
    """Conservative receipt freshness; polling the API never renews a sample."""
    age = None
    try:
        stamp = datetime.fromisoformat(values['LastReceivedAt'].replace('Z', '+00:00'))
        if stamp.tzinfo is None:
            raise ValueError('Timestamp needs timezone')
        age = now - stamp.timestamp()
        threshold = float(values['StaleAfterSeconds'])
        if not math.isfinite(threshold) or threshold <= 0 or age < 0:
            raise ValueError('Invalid age/threshold')
    except (KeyError, TypeError, ValueError, OverflowError):
        return {'state': 'unknown', 'age_seconds': None}
    has_sample = boolean(values.get('HasSample'))
    if has_sample is False:
        state = 'waiting'
    elif has_sample is not True:
        state = 'unknown'
    elif age >= threshold or values.get('Freshness') == 'stale':
        state = 'stale'
    elif values.get('Freshness') == 'error' or boolean(values.get('LatestAttemptValid')) is False:
        state = 'error'
    elif values.get('Freshness') == 'fresh':
        state = 'fresh'
    else:
        state = 'unknown'
    return {'state': state, 'age_seconds': round(age, 3)}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class BaSyx:
    def __init__(self, base):
        url = urllib.parse.urlsplit(base)
        if (url.scheme != 'http' or url.hostname not in ('127.0.0.1', 'localhost')
                or url.username or url.password or url.path not in ('', '/') or url.query or url.fragment):
            raise ValueError('BaSyx must be an HTTP loopback origin')
        self.base = base.rstrip('/')
        self.shell_cache = {}
        self.shell_locks = {shell: threading.Lock() for shell, _ in MODELS.values()}

    def shell(self, identifier):
        # Cache only identity/link metadata, never live telemetry or freshness.
        with self.shell_locks[identifier]:
            cached = self.shell_cache.get(identifier)
            if cached and time.monotonic() - cached[0] < 30:
                return cached[1]
            self.shell_cache.pop(identifier, None)
            result = self.get('shells', identifier)
            if result.get('id') != identifier:
                raise ValueError('Shell identity differs')
            self.shell_cache[identifier] = (time.monotonic(), result)
            return result

    def get(self, collection, identifier):
        encoded = base64.urlsafe_b64encode(identifier.encode()).decode().rstrip('=')
        request = urllib.request.Request(self.base+'/'+collection+'/'+encoded, method='GET')
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(request, timeout=3) as response:
            return json.load(response)

    def read(self, key):
        shell_id, submodel_id = MODELS[key]
        result = {'key': key, 'shell_id': shell_id, 'submodel_id': submodel_id,
                  'ok': False, 'values': {}, 'quality': {'state': 'unavailable', 'age_seconds': None}}
        try:
            shell = self.shell(shell_id)
            refs = [k.get('value') for r in shell.get('submodels', []) for k in r.get('keys', [])
                    if k.get('type') == 'Submodel']
            if shell.get('id') != shell_id or submodel_id not in refs:
                raise ValueError('Shell identity or submodel link differs')
            model = self.get('submodels', submodel_id)
            if model.get('id') != submodel_id:
                raise ValueError('Submodel identity differs')
            values = {p['idShort']: p.get('value') for p in model['submodelElements']
                      if p.get('modelType') == 'Property'}
            if key == 'C' and values.get('SourceKind') != 'esp32_serial':
                raise ValueError('C source is not esp32_serial')
            if key == 'DHT' and values.get('SensorType') != 'DHT11':
                raise ValueError('Environment sensor is not DHT11')
            result.update(ok=True, values=values, read_at=utc())
        except Exception as exc:
            result['error'] = str(exc)
        return result

    def snapshot(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            items = dict(zip(MODELS, pool.map(self.read, MODELS)))
        return self.evaluate(items)

    def evaluate(self, items):
        now = datetime.now(timezone.utc).timestamp()
        for key, item in items.items():
            if item['ok']:
                item['quality'] = ({'state': 'unknown', 'age_seconds': None} if key in ('A', 'B')
                                   else quality(item['values'], now))
        env, motor = items['DHT'], items['C']
        if env['ok']:
            # The two submodels are not atomic. Never claim fresh across bridge sessions.
            if not motor['ok'] or motor['quality']['state'] in ('unknown', 'unavailable', 'waiting'):
                env['quality']['state'] = 'unknown'
            elif motor['quality']['state'] == 'stale':
                env['quality']['state'] = 'stale'
            elif env['values'].get('BridgeRunId') != motor['values'].get('BridgeRunId'):
                env['quality']['state'] = 'unknown'
        return {'read_at': utc(), 'base_url': self.base, 'items': items}


class LiveDashboard:
    """Shared bounded cache. Browsers never trigger additional BaSyx reads."""
    def __init__(self, api, store=None):
        self.api = api
        self.store = store
        self.storage_error = None
        self.settings_token = secrets.token_urlsafe(32)
        self.auth = OperatorAuth()

        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.threads = []
        self.items = {key: {'key': key, 'ok': False, 'values': {},
                     'quality': {'state': 'unavailable', 'age_seconds': None},
                     'error': 'Waiting for first API read'} for key in MODELS}
        self.history = deque(maxlen=1200)
        self.last_history_token = None

    def update(self, key):
        started = time.monotonic()
        item = self.api.read(key)
        item['read_duration_s'] = round(time.monotonic() - started, 3)
        with self.lock:
            self.items[key] = item

    def fast_loop(self):
        while not self.stop.is_set():
            for key in MODELS if hasattr(self.api, 'control') else ('C',):
                self.update(key)
            self.stop.wait(.1)

    def slow_loop(self):
        due = {'DHT': 0, 'A': 0, 'B': 0}
        periods = {'DHT': 3, 'A': 10, 'B': 10}
        while not self.stop.is_set():
            key = min(due, key=due.get)
            if due[key] > time.monotonic():
                self.stop.wait(min(.2, due[key] - time.monotonic()))
                continue
            self.update(key)
            due[key] = time.monotonic() + periods[key]

    def start(self):
        if hasattr(self.api, 'start'):
            self.api.start()
        targets = ((self.fast_loop, self.history_loop) if hasattr(self.api, 'control')
                   else (self.fast_loop, self.slow_loop, self.history_loop))
        for target in targets:
            worker = threading.Thread(target=target, daemon=True)
            worker.start()
            self.threads.append(worker)

    def close(self):
        self.stop.set()
        for worker in self.threads:
            worker.join(8)
        if hasattr(self.api, 'close'):
            self.api.close()

    def snapshot(self):
        with self.lock:
            items = copy.deepcopy(self.items)
        # Recompute age on every response; cached samples never gain freshness.
        result = self.api.evaluate(items)
        result['polling'] = 'shared-cache'
        result['transport'] = 'mqtt' if hasattr(self.api, 'control') else 'http'
        result['storage'] = {'persistent': self.store is not None, 'error': self.storage_error}
        return result

    def record_history(self):
        snap = self.snapshot()
        env = snap['items']['DHT']
        values, state = env['values'], env['quality']['state']
        token = (values.get('BridgeRunId'), values.get('Sequence'),
                 values.get('LastReceivedAt'), state)
        if self.store:
            try:
                self.store.append(None, snap)
            except Exception as exc:
                self.storage_error = type(exc).__name__
        with self.lock:
            if token == self.last_history_token:
                return
            self.last_history_token = token
            row = dict(observed_at=snap['read_at'], received_at=values.get('LastReceivedAt'),
                       session=values.get('BridgeRunId'), sequence=values.get('Sequence'),
                       quality=state, temperature_c=None, humidity_pct=None,source_mode=env.get('mode','serial'))
            if state == 'fresh':
                try:
                    temp, humidity = float(values['AmbientTemperatureC']), float(values['RelativeHumidityPct'])
                    if math.isfinite(temp) and math.isfinite(humidity):
                        row.update(temperature_c=temp, humidity_pct=humidity)
                except (ValueError, KeyError, TypeError):
                    pass
            self.history.append(row)
        if self.store:
            try:
                self.store.append(row, snap)
                self.storage_error = None
            except Exception as exc:
                self.storage_error = type(exc).__name__

    def history_loop(self):
        while not self.stop.is_set():
            self.record_history()
            self.stop.wait(.5)

    def history_rows(self, since=None, limit=1200):
        if self.store:
            return self.store.rows(since=since, limit=limit,source_mode=getattr(getattr(self.api,'profile',None),'mode','serial'))
        with self.lock:
            return [r for r in self.history if not since or r['observed_at'] >= since][-limit:]

    def event_rows(self, since=None):
        return self.store.rows('events', since, 200) if self.store else []

    def device_rows(self, device, since=None, limit=1200):
        source=self.api.source_key(device) if hasattr(self.api,'source_key') else device
        return self.store.device_rows(source,since,limit) if self.store else []

    def device_csv(self, device, since=None):
        rows = self.device_rows(device,since,200000)
        fields = sorted({k for row in rows for k in row['values']})
        output = io.StringIO(newline='')
        writer = csv.DictWriter(output,fieldnames=['observed_at','read_at','device','quality']+fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({**row['values'], **{k:row[k] for k in ('observed_at','read_at','device','quality')}})
        return ('\ufeff'+output.getvalue()).encode('utf-8')

    def history_csv(self, since=None):
        output = io.StringIO(newline='')
        writer = csv.DictWriter(output, fieldnames=['observed_at', 'received_at', 'session',
                       'sequence', 'quality', 'temperature_c', 'humidity_pct','source_mode'])
        writer.writeheader()
        writer.writerows(self.history_rows(since, 100000))
        return ('\ufeff' + output.getvalue()).encode('utf-8')


def handler_for(api):
    class Handler(BaseHTTPRequestHandler):
        def session(self):
            cookie=SimpleCookie()
            try:
                cookie.load(self.headers.get('Cookie',''))
                return cookie['operator_session'].value if 'operator_session' in cookie else ''
            except Exception:
                return ''

        def json_response(self, value, cookie=None):
            body=json.dumps(value).encode()
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store')
            if cookie is not None:
                self.send_header('Set-Cookie','operator_session='+cookie+'; HttpOnly; SameSite=Strict; Path=/; Max-Age='+('3600' if cookie else '0'))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            parsed = urllib.parse.urlsplit(self.path)
            route = parsed.path
            since = None
            if route in ('/api/history', '/api/events', '/history.csv', '/api/device-history', '/device.csv', '/api/alerts'):
                try:
                    hours = float(urllib.parse.parse_qs(parsed.query).get('hours', ['0'])[0])
                    if not math.isfinite(hours) or not 0 <= hours <= 8760:
                        raise ValueError()
                    if hours:
                        since = (datetime.now(timezone.utc)-timedelta(hours=hours)).isoformat()
                except (ValueError, OverflowError):
                    self.send_error(400, 'Invalid hours')
                    return
            if self.path == '/api/session':
                self.json_response({'role':'operator' if api.auth.valid(self.session()) else 'viewer',
                                    'configured':api.auth.path.exists(),'csrf':api.settings_token,
                                    'c_mode':getattr(getattr(getattr(api,'api',None),'profile',None),'mode','serial')})
                return
            if self.path == '/api/snapshot':
                body = json.dumps(api.snapshot(), ensure_ascii=False, allow_nan=False).encode('utf-8')
                content_type = 'application/json; charset=utf-8'
            elif route in ('/api/device-history','/device.csv'):
                device = urllib.parse.parse_qs(parsed.query).get('device',['DHT'])[0]
                if device not in MODELS:
                    self.send_error(400,'Invalid device')
                    return
                body = api.device_csv(device,since) if route == '/device.csv' else json.dumps(api.device_rows(device,since),allow_nan=False).encode('utf-8')
                content_type = 'text/csv; charset=utf-8' if route == '/device.csv' else 'application/json; charset=utf-8'
            elif route == '/api/alerts' and getattr(api,'store',None):
                body = json.dumps({'current':api.store.alert_status(), 'events':api.store.rows('alerts',since,200,
                                   source_mode=getattr(getattr(getattr(api,'api',None),'profile',None),'mode','serial')),
                                   'settings_token':api.settings_token},allow_nan=False).encode('utf-8')
                content_type = 'application/json; charset=utf-8'
            elif route == '/api/history' and hasattr(api, 'history_rows'):
                body = json.dumps(api.history_rows(since), allow_nan=False).encode('utf-8')
                content_type = 'application/json; charset=utf-8'
            elif route == '/api/events' and hasattr(api, 'event_rows'):
                body = json.dumps(api.event_rows(since), allow_nan=False).encode('utf-8')
                content_type = 'application/json; charset=utf-8'
            elif route == '/history.csv' and hasattr(api, 'history_csv'):
                body = api.history_csv(since)
                content_type = 'text/csv; charset=utf-8'
            elif self.path in ('/', '/index.html', '/app.js', '/workspace.js', '/control.js', '/style.css'):
                name = 'index.html' if self.path == '/' else self.path[1:]
                body = (ROOT / name).read_bytes()
                content_type = {'html': 'text/html', 'js': 'text/javascript', 'css': 'text/css'}[name.split('.')[-1]]+'; charset=utf-8'
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            if route in ('/history.csv','/device.csv'):
                filename = 'motor_c_history.csv' if route == '/history.csv' else 'device_'+device+'.csv'
                self.send_header('Content-Disposition', 'attachment; filename="'+filename+'"')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if self.path not in ('/api/thresholds','/api/login','/api/logout','/api/control','/api/control-status') or not getattr(api,'store',None):
                self.send_error(405, 'Unsupported write')
                return
            host = self.headers.get('Host','')
            allowed_hosts = {'127.0.0.1:'+str(self.server.server_port), 'localhost:'+str(self.server.server_port)}
            if (host not in allowed_hosts or self.headers.get('Origin') != 'http://'+host
                    or not secrets.compare_digest(self.headers.get('X-Settings-Token',''),api.settings_token)):
                self.send_error(403)
                return
            try:
                size = int(self.headers.get('Content-Length','0'))
                if not 0 < size <= 1024 or self.headers.get('Content-Type') != 'application/json':
                    raise ValueError()
                data=json.loads(self.rfile.read(size))
                if not isinstance(data,dict):
                    raise ValueError()
                if self.path=='/api/login':
                    password=data.get('password')
                    if not isinstance(password,str):
                        raise ValueError()
                    token=api.auth.login(password)
                    if token is None:
                        self.send_error(401,'Login failed')
                        return
                    self.json_response({'role':'operator'},cookie=token)
                    return
                if self.path=='/api/logout':
                    api.auth.logout(self.session())
                    self.json_response({'role':'viewer'},cookie='')
                    return
                if not api.auth.valid(self.session()):
                    self.send_error(403,'Operator login required')
                    return
                if self.path in ('/api/control','/api/control-status'):
                    request_id=data.get('id','')
                    if not isinstance(request_id,str) or len(request_id)!=32 or any(c not in '0123456789abcdef' for c in request_id):
                        raise ValueError()
                    if self.path=='/api/control' and data.get('command') not in ('f','r','s'):
                        raise ValueError()
                    if hasattr(getattr(api, 'api', None), 'control'):
                        result=api.api.control(data, status=self.path=='/api/control-status')
                        api.store.record_command(data.get('command'),request_id,result['state'],source_mode=api.api.profile.mode)
                        self.json_response(result)
                        return
                    try:
                        path=Path(os.environ['LOCALAPPDATA'])/'IIoT_AAS_Demo'/'control_bridge.json'
                        token=json.loads(path.read_text(encoding='utf-8'))['token']
                        route='/command' if self.path=='/api/control' else '/status'
                        request=urllib.request.Request('http://127.0.0.1:8091'+route,
                            data=json.dumps(data).encode(),headers={'Content-Type':'application/json','X-Bridge-Token':token},method='POST')
                        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
                        with opener.open(request,timeout=3) as response:
                            result=json.load(response)
                    except (OSError,ValueError,KeyError):
                        result={'id':request_id,'state':'unknown','detail':'Bridge unavailable or response lost; command not retried'}
                    api.store.record_command(data.get('command'),request_id,result['state'])
                    self.json_response(result)
                    return
                api.store.set_thresholds(data)
            except (ValueError, TypeError, UnicodeDecodeError):
                self.send_error(400,'Invalid request or login temporarily limited')
                return
            self.send_response(204)
            self.send_header('Cache-Control','no-store')
            self.end_headers()

        def do_PUT(self):
            self.send_error(405)

        do_PATCH = do_DELETE = do_PUT
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--basyx', default='http://127.0.0.1:8082')
    parser.add_argument('--port', type=int, default=8090)
    parser.add_argument('--transport', choices=('mqtt','http'), default='mqtt')
    parser.add_argument('--c-mode', choices=('sim','serial'),help='C source: MQTT defaults to sim; legacy HTTP uses serial')
    parser.add_argument('--check', action='store_true', help='Print one real GET snapshot; no server')
    args = parser.parse_args()
    args.c_mode=args.c_mode or ('sim' if args.transport=='mqtt' else 'serial')
    if args.transport=='http' and args.c_mode!='serial':
        parser.error('C simulation is available through MQTT only; use --transport mqtt --c-mode sim')
    if args.transport == 'mqtt':
        import sys
        sys.path.insert(0, str(ROOT.parent))
        from mqtt_dashboard import MQTTDashboard
        api = MQTTDashboard(c_mode=args.c_mode)
    else:
        api = BaSyx(args.basyx)
    if args.check:
        if args.transport == 'mqtt':
            api.start()
            try:
                time.sleep(2)
                result = api.evaluate({key:api.read(key) for key in MODELS})
            finally:
                api.close()
        else:
            result = api.snapshot()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if all(x['ok'] for x in result['items'].values()) else 1
    store = HistoryStore(ROOT / 'data' / 'history.sqlite3')
    live = LiveDashboard(api, store)
    server = ThreadingHTTPServer(('127.0.0.1', args.port), handler_for(live))
    try:
        live.start()
        print(f'Dashboard: http://127.0.0.1:{args.port} | Source: {api.base} | Viewer / operator control', flush=True)
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        live.close()
        store.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
