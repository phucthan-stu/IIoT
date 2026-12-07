"""OFFLINE tests with synthetic models. No physical or live BaSyx evidence."""
from datetime import datetime, timezone
from io import BytesIO
import unittest
from unittest.mock import patch
import server

NOW = datetime.now(timezone.utc).timestamp()


def sample(age=0, **changes):
    v = dict(HasSample='true', Freshness='fresh', StaleAfterSeconds='2',
             LastReceivedAt=datetime.fromtimestamp(NOW-age, timezone.utc).isoformat(),
             BridgeRunId='synthetic-test-session', SourceKind='esp32_serial', SensorType='DHT11')
    v.update(changes)
    return v


class FakeBaSyx(server.BaSyx):
    def __init__(self, changes=None, fail=None):
        super().__init__('http://127.0.0.1:8082')
        self.changes = changes or {}
        self.fail = fail

    def get(self, collection, identifier):
        if collection == 'shells':
            return {'id': identifier, 'submodels': [
                {'keys': [{'type': 'Submodel', 'value': sm}]} for shell, sm in server.MODELS.values()
                if shell == identifier]}
        key = next(k for k, (_, sm) in server.MODELS.items() if sm == identifier)
        if self.fail == key:
            raise OSError('synthetic API failure')
        values = sample(**self.changes.get(key, {}))
        return {'id': identifier, 'submodelElements': [
            {'modelType': 'Property', 'idShort': name, 'value': value} for name, value in values.items()]}


class Tests(unittest.TestCase):
    def test_live_cache_does_not_read_on_browser_requests_and_ages(self):
        api=FakeBaSyx()
        live=server.LiveDashboard(api)
        for key in server.MODELS:live.update(key)
        with patch.object(api,'read',side_effect=AssertionError('browser must not read upstream')):
            for _ in range(3):self.assertTrue(live.snapshot()['items']['C']['ok'])
            live.items['C']['values']['LastReceivedAt']=datetime.fromtimestamp(NOW-10,timezone.utc).isoformat()
            self.assertEqual(live.snapshot()['items']['C']['quality']['state'],'stale')
            self.assertEqual(live.snapshot()['items']['DHT']['quality']['state'],'stale')

    def test_live_failure_replaces_old_good_value(self):
        api=FakeBaSyx();live=server.LiveDashboard(api)
        live.update('C');api.fail='C';live.update('C')
        self.assertFalse(live.snapshot()['items']['C']['ok'])
        self.assertEqual(live.snapshot()['items']['C']['values'],{})

    def test_history_dedup_gap_session_and_csv(self):
        import csv,io
        api=FakeBaSyx({'DHT':{'AmbientTemperatureC':'30.5','RelativeHumidityPct':'70',
                             'Sequence':'1','StaleAfterSeconds':'6'}})
        live=server.LiveDashboard(api)
        for key in server.MODELS:live.update(key)
        live.record_history();live.record_history()
        self.assertEqual(len(live.history_rows()),1)
        self.assertEqual(live.history_rows()[0]['temperature_c'],30.5)
        live.items['C']['values']['Freshness']='stale'
        live.record_history()
        self.assertIsNone(live.history_rows()[-1]['temperature_c'])
        self.assertEqual(live.history_rows()[-1]['quality'],'stale')
        live.items['C']['values']['Freshness']='fresh'
        for key in ('C','DHT'):live.items[key]['values']['BridgeRunId']='new-session'
        live.record_history()
        self.assertEqual(len(live.history_rows()),3)
        rows=list(csv.DictReader(io.StringIO(live.history_csv().decode('utf-8-sig'))))
        self.assertEqual(rows[1]['temperature_c'],'')
        self.assertEqual(rows[2]['session'],'new-session')
        self.assertEqual(live.history.maxlen,1200)

    def test_history_endpoints_readonly(self):
        live=server.LiveDashboard(FakeBaSyx())
        cls=server.handler_for(live)
        for path in ('/api/history','/history.csv'):
            h=object.__new__(cls);h.path=path;h.wfile=BytesIO()
            codes=[];h.send_response=codes.append;h.send_header=lambda *args:None
            h.end_headers=lambda:None;h.send_error=lambda code,*args:codes.append(code)
            h.do_GET();self.assertEqual(codes,[200])

    def test_shell_cache_does_not_cache_telemetry(self):
        api=FakeBaSyx()
        with patch.object(api,'get',wraps=api.get) as get:
            api.read('C'); api.read('DHT'); api.read('C')
            shells=[c for c in get.call_args_list if c.args[0]=='shells']
            submodels=[c for c in get.call_args_list if c.args[0]=='submodels']
            self.assertEqual(len(shells),1)
            self.assertEqual(len(submodels),3)

    def test_expired_shell_cache_failure_is_not_silently_reused(self):
        api=FakeBaSyx()
        api.read('C')
        identifier=server.MODELS['C'][0]
        api.shell_cache[identifier]=(server.time.monotonic()-31,api.shell_cache[identifier][1])
        with patch.object(api,'get',side_effect=OSError('synthetic failure')):
            self.assertFalse(api.read('C')['ok'])
        self.assertNotIn(identifier,api.shell_cache)

    def test_age_expires_even_when_stored_fresh(self):
        self.assertEqual(server.quality(sample(age=3), NOW)['state'], 'stale')

    def test_exact_timeout(self):
        self.assertEqual(server.quality(sample(age=2), NOW)['state'], 'stale')

    def test_recent_receipt(self):
        self.assertEqual(server.quality(sample(age=.2), NOW)['state'], 'fresh')

    def test_waiting_placeholders(self):
        self.assertEqual(server.quality(sample(HasSample='false'), NOW)['state'], 'waiting')

    def test_invalid_timestamp_threshold_future(self):
        for change in ({'LastReceivedAt':'bad'}, {'LastReceivedAt':'2026-01-01T00:00:00'},
                       {'StaleAfterSeconds':'nan'}, {'StaleAfterSeconds':'0'},
                       {'LastReceivedAt':datetime.fromtimestamp(NOW+5,timezone.utc).isoformat()}):
            with self.subTest(change=change):
                self.assertEqual(server.quality(sample(**change), NOW)['state'], 'unknown')

    def test_dht_invalid_attempt_retains_error(self):
        self.assertEqual(server.quality(sample(LatestAttemptValid='false'), NOW)['state'], 'error')

    def test_stored_stale_is_never_promoted(self):
        self.assertEqual(server.quality(sample(Freshness='stale'), NOW)['state'], 'stale')

    def test_ab_remain_unknown_even_with_synthetic_fresh_flag(self):
        items=FakeBaSyx().snapshot()['items']
        for key in ('A','B'):
            self.assertTrue(items[key]['ok'])
            self.assertEqual(items[key]['quality']['state'],'unknown')

    def test_transport_stale_overrides_recent_environment(self):
        items=FakeBaSyx({'C':{'Freshness':'stale'}}).snapshot()['items']
        self.assertEqual(items['DHT']['quality']['state'],'stale')

    def test_environment_session_mismatch(self):
        items=FakeBaSyx({'DHT':{'BridgeRunId':'another-synthetic-session'}}).snapshot()['items']
        self.assertEqual(items['DHT']['quality']['state'],'unknown')

    def test_independent_failure(self):
        items=FakeBaSyx(fail='A').snapshot()['items']
        self.assertFalse(items['A']['ok'])
        self.assertTrue(items['B']['ok'])
        self.assertTrue(items['C']['ok'])

    def test_missing_motor_c_blocks_environment_fresh(self):
        items=FakeBaSyx(fail='C').snapshot()['items']
        self.assertEqual(items['DHT']['quality']['state'],'unknown')

    def test_hardware_source_mismatch(self):
        self.assertFalse(FakeBaSyx({'C':{'SourceKind':'simulator'}}).read('C')['ok'])

    def test_shell_link_mismatch(self):
        api=FakeBaSyx()
        with patch.object(api,'get',return_value={'id':server.MODELS['C'][0],'submodels':[]}):
            self.assertFalse(api.read('C')['ok'])

    def test_fixed_ids_exclude_simulated_c(self):
        self.assertTrue(server.MODELS['C'][0].endswith('-hardware'))
        self.assertTrue(server.MODELS['C'][1].endswith(':hardware-telemetry'))

    def test_loopback_only(self):
        for url in ('https://example.com','http://10.0.0.1:8082','http://user@localhost:8082','http://localhost/x'):
            with self.assertRaises(ValueError):server.BaSyx(url)

    def test_http_routes_without_network(self):
        # Exercise actual handler methods using in-memory output, not a live socket.
        cls=server.handler_for(FakeBaSyx())
        for path in ('/','/app.js','/style.css','/api/snapshot','/../server.py'):
            handler=object.__new__(cls)
            handler.path=path
            handler.wfile=BytesIO()
            handler.send_response=lambda code: statuses.append(code)
            handler.send_header=lambda *args: None
            handler.end_headers=lambda: None
            handler.send_error=lambda code,*args: statuses.append(code)
            statuses=[]
            handler.do_GET()
            self.assertEqual(statuses,[404 if path.startswith('/..') else 200])
        for method in ('do_POST','do_PATCH','do_PUT','do_DELETE'):
            statuses=[]
            getattr(handler,method)()
            self.assertEqual(statuses,[405])


if __name__=='__main__':
    unittest.main(verbosity=2)
