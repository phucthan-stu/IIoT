"""Offline bridge handler tests: no sockets or physical commands."""
import json
import os
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from continuous_c import Service
from test_continuous_c import Sink
import web_control


class BridgeTests(unittest.TestCase):
    def test_auth_deduplication_and_stop(self):
        service=Service('FAKE_COM',Sink(),control=True)
        service.serial_connected=True
        with tempfile.TemporaryDirectory() as folder:
            with patch.dict(os.environ,{'LOCALAPPDATA':folder}), patch.object(web_control,'ThreadingHTTPServer') as server, patch.object(web_control.threading,'Thread'):
                web_control.start(service)
                handler=server.call_args.args[1]
                token=json.loads((Path(folder)/'IIoT_AAS_Demo/control_bridge.json').read_text())['token']
            def request(path,data,credential=token):
                h=object.__new__(handler)
                body=json.dumps(data).encode()
                h.path=path
                h.headers={'Host':'127.0.0.1:8091','X-Bridge-Token':credential,'Content-Length':str(len(body))}
                h.rfile=BytesIO(body);h.wfile=BytesIO()
                codes=[]
                h.send_error=lambda code,*args:codes.append(code)
                h.send_response=lambda code:codes.append(code)
                h.send_header=lambda *args:None
                h.end_headers=lambda:None
                h.do_POST()
                return codes[0],json.loads(h.wfile.getvalue()) if h.wfile.getvalue() else None
            first={'id':'a'*32,'command':'f'}
            self.assertEqual(request('/command',first,'invalid')[0],403)
            self.assertIsNone(service.pending_command)
            self.assertEqual(request('/command',first)[1]['state'],'queued')
            pending=service.pending_command
            self.assertEqual(request('/command',first)[1]['state'],'queued')
            self.assertEqual(service.pending_command,pending)
            request('/command',{'id':'b'*32,'command':'s'})
            self.assertEqual(request('/status',{'id':'a'*32})[1]['state'],'cancelled')
            self.assertEqual(service.pending_command[0],'s')
