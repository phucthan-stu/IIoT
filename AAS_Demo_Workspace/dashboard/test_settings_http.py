import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from server import LiveDashboard, handler_for
from history_store import HistoryStore


class SettingsTests(unittest.TestCase):
    def test_settings_write_requires_local_origin_and_token(self):
        with tempfile.TemporaryDirectory() as folder:
            store=HistoryStore(Path(folder)/'db')
            api=LiveDashboard(None,store)
            api.auth.valid=lambda token: token == "test-session"
            handler_class=handler_for(api)
            payload=json.dumps({'temperature_c':32,'humidity_pct':80}).encode()
            for origin, token, cookie, status in [('https://example.org',api.settings_token,'test-session',403),
                                          ('http://127.0.0.1:8090','bad','test-session',403),
                                          ('http://127.0.0.1:8090',api.settings_token,'',403),
                                          ('http://127.0.0.1:8090',api.settings_token,'test-session',204)]:
                h=object.__new__(handler_class)
                h.path='/api/thresholds'
                h.server=SimpleNamespace(server_port=8090)
                h.headers={'Cookie':'operator_session='+cookie,'Host':'127.0.0.1:8090','Origin':origin,'X-Settings-Token':token,
                           'Content-Type':'application/json','Content-Length':str(len(payload))}
                h.rfile=BytesIO(payload)
                codes=[]
                h.send_error=lambda c,*a:codes.append(c)
                h.send_response=lambda c:codes.append(c)
                h.send_header=lambda *a:None
                h.end_headers=lambda:None
                h.do_POST()
                self.assertEqual(codes,[status])
            self.assertEqual(store.alert_status()['thresholds']['temperature_c'],32)
            store.close()
