"""Authenticated loopback bridge. Serial remains owned by continuous_c."""
import json
import os
from pathlib import Path
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import time


def start(service):
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_POST(self):
            if self.headers.get('Host')!='127.0.0.1:8091' or not secrets.compare_digest(self.headers.get('X-Bridge-Token',''),token):
                self.send_error(403)
                return
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=512:
                    raise ValueError()
                data=json.loads(self.rfile.read(size))
                request_id=data['id']
                if not isinstance(request_id,str) or len(request_id)!=32 or any(c not in '0123456789abcdef' for c in request_id):
                    raise ValueError()
                with service.command_lock:
                    if self.path=='/command':
                        command=data['command']
                        if command not in ('f','r','s'):
                            raise ValueError()
                        if request_id not in service.command_results:
                            accepted=service.submit_command(command,request_id=request_id)
                            if not accepted:
                                service.command_results[request_id]={'state':'rejected','command':command}
                        if len(service.command_results)>200:
                            for key in list(service.command_results)[:-100]:
                                if key!=service.pending_web_id:
                                    del service.command_results[key]
                    elif self.path!='/status':
                        raise ValueError()
                    result=dict(service.command_results.get(request_id,{'state':'unknown'}))
                    if result['state']=='queued' and service.pending_web_id!=request_id:
                        result['state']='cancelled'
                    result.update(id=request_id,serial_connected=service.serial_connected)
            except (ValueError,KeyError,TypeError,UnicodeDecodeError):
                self.send_error(400)
                return
            body=json.dumps(result).encode()
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    server=ThreadingHTTPServer(('127.0.0.1',8091),Handler)
    server.timeout=1
    path=Path(os.environ['LOCALAPPDATA'])/'IIoT_AAS_Demo'/'control_bridge.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps({'token':token}),encoding='utf-8')
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    return server
