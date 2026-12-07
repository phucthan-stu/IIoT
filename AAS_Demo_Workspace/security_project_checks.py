"""Exercise production code in memory. No broker, network, COM or user-password writes."""
from contextlib import contextmanager
import copy
import hashlib
from http.cookies import SimpleCookie
from io import BytesIO
import json
from pathlib import Path
import secrets
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch

from security_policy_lab import require


class RecordingBus:
    def __init__(self,*args,**kwargs):
        self.ready=threading.Event()
        self.ready.set()
        self.sent=[]

    def publish(self,topic,value):
        self.sent.append((topic,copy.deepcopy(value)))
        return True


@contextmanager
def web_fixture():
    sys.path.insert(0,str(Path(__file__).resolve().parent/'dashboard'))
    from history_store import HistoryStore
    from operator_auth import OperatorAuth
    from server import LiveDashboard,handler_for
    from mqtt_dashboard import MQTTDashboard
    from mqtt_bus import TWINS
    with tempfile.TemporaryDirectory(prefix='iiot-security-demo-') as directory:
        folder=Path(directory)
        # A temporary educational account, unrelated to LOCALAPPDATA/operator.json.
        password=secrets.token_urlsafe(24)
        salt=secrets.token_bytes(16)
        path=folder/'operator.json'
        path.write_text(json.dumps(dict(salt=salt.hex(),hash=hashlib.scrypt(
            password.encode(),salt=salt,n=16384,r=8,p=1).hex())),encoding='utf-8')
        with patch('mqtt_dashboard.Bus',RecordingBus):
            backend=MQTTDashboard('sim')
        now=time.time()
        backend.receive(TWINS['C_SIM'],dict(schema_version=1,device='C_SIM',session='b'*32,
            sequence=1,sampled_at=now,fresh_until=now+3,
            item=dict(key='C_SIM',mode='sim',ok=True,values={'BridgeRunId':'c'*32},
                      quality={'state':'fresh','age_seconds':0})))
        store=HistoryStore(folder/'history.db')
        with patch('operator_auth.account_path',return_value=path):
            live=LiveDashboard(backend,store)
        live.auth=OperatorAuth(path)
        handler=handler_for(live)

        def request(route,payload=None,cookie='',method='POST',origin='http://127.0.0.1:8090',csrf=None):
            h=object.__new__(handler)
            raw=json.dumps(payload or {}).encode()
            h.path=route
            h.server=SimpleNamespace(server_port=8090)
            h.headers={'Host':'127.0.0.1:8090','Origin':origin,'Content-Type':'application/json',
                'Content-Length':str(len(raw)),'X-Settings-Token':live.settings_token if csrf is None else csrf,
                'Cookie':cookie}
            h.rfile,h.wfile=BytesIO(raw),BytesIO()
            codes,headers=[],{}
            h.send_error=lambda code,*args:codes.append(code)
            h.send_response=lambda code:codes.append(code)
            h.send_header=lambda key,value:headers.update({key:value})
            h.end_headers=lambda:None
            (h.do_GET if method=='GET' else h.do_POST)()
            return codes[0],headers,h.wfile.getvalue()

        def login():
            code,headers,_=request('/api/login',{'password':password})
            require(code==200,'Temporary operator could not log in')
            parsed=SimpleCookie(headers['Set-Cookie'])
            return 'operator_session='+parsed['operator_session'].value
        try:
            yield SimpleNamespace(request=request,login=login,live=live,backend=backend,store=store,password=password)
        finally:
            store.close()


def sample(sequence,temperature,stamp):
    return dict(schema_version=1,device='A',session='a'*32,sequence=sequence,sampled_at=stamp,
        values=dict(MotorTemperature=temperature,MotorSpeed=1400.,MotorCurrent=3.2,OperatingState=True))


def run_case(number):
    status='PASS'
    if number==1:
        with web_fixture() as env:
            bad=env.request('/api/login',{'password':'incorrect-lab-password'})[0]
            denied=env.request('/api/control',{'id':'d'*32,'command':'f'})[0]
            require(bad==401 and denied==403 and not env.backend.bus.sent,'Anonymous control was not blocked')
            cookie=env.login()
            allowed=env.request('/api/control',{'id':'d'*32,'command':'f'},cookie=cookie)[0]
            require(allowed==200 and len(env.backend.bus.sent)==1,'Valid operator control was not accepted')
            evidence=dict(login_without_valid_password=bad,anonymous_control=denied,operator_control=allowed,
                          recorded_requests=1,physical_commands=0)
    elif number==2:
        with web_fixture() as env:
            read=env.request('/api/snapshot',method='GET')[0]
            values={'temperature_c':32,'humidity_pct':80}
            denied=env.request('/api/thresholds',values)[0]
            unchanged=env.store.alert_status()['thresholds']['temperature_c'] is None
            require(read==200 and denied==403 and unchanged,'Viewer access policy differs')
            cookie=env.login()
            allowed=env.request('/api/thresholds',values,cookie=cookie)[0]
            require(allowed==204 and env.store.alert_status()['thresholds']['temperature_c']==32,'Operator threshold update failed')
            evidence=dict(viewer_read=read,viewer_write=denied,threshold_unchanged=unchanged,operator_write=allowed)
    elif number==3:
        from mqtt_aas_adapter import Samples
        from mqtt_bus import TELEMETRY,decode
        message=sample(1,95.,time.time())
        message['values']['MotorTemperature']=25.
        receiver=Samples()
        receiver.receive(TELEMETRY['A'],message)
        accepted=receiver.snapshot('A')[0]['MotorTemperature']
        malformed_rejected=False
        try: decode('{"value":NaN}')
        except ValueError: malformed_rejected=True
        require(accepted==25. and malformed_rejected,'Current integrity/validation scope changed; re-review the demo')
        status='LIMITATION_CONFIRMED'
        evidence=dict(original_value=95.,altered_value_accepted=accepted,invalid_json_rejected=malformed_rejected,
                      finding='MQTT telemetry has validation, but no application HMAC. An in-range alteration is not detected.')
    elif number==4:
        from mqtt_aas_adapter import Samples
        from mqtt_bus import TELEMETRY
        receiver=Samples()
        now=time.time()
        old=sample(1,25.,now-.2)
        hot=sample(2,95.,now-.1)
        receiver.receive(TELEMETRY['A'],old)
        receiver.receive(TELEMETRY['A'],hot)
        rejected=False
        try: receiver.receive(TELEMETRY['A'],old)
        except ValueError: rejected=True
        retained=receiver.snapshot('A')[0]['MotorTemperature']
        require(rejected and retained==95.,'Old telemetry replaced the newer sample')
        evidence=dict(old_sequence=1,new_sequence=2,replay_rejected=rejected,retained_temperature=retained,
                      boundary='Actual Samples/OrderedSamples in memory; no AAS write attempted')
    elif number==5:
        with web_fixture() as env:
            with patch('operator_auth.time.monotonic',return_value=100):
                cookie=env.login()
                attempts=[env.request('/api/login',{'password':'incorrect-lab-password'})[0] for _ in range(6)]
                read=env.request('/api/snapshot',method='GET')[0]
                active_session=env.live.auth.valid(cookie.split('=',1)[1])
            with patch('operator_auth.time.monotonic',return_value=161):
                recovered=env.request('/api/login',{'password':env.password})[0]
            require(attempts==[401]*5+[400] and read==200 and active_session and recovered==200,
                    'Login limiter/recovery differs')
            evidence=dict(login_attempt_codes=attempts,viewer_read_during_limit=read,
                existing_operator_session_valid=active_session,login_after_window=recovered,
                boundary='5 failures/60 seconds per dashboard process; HTTP 400 is current handler behavior, not 429; no general API rate limit')
    else:
        raise ValueError('Case must be 1..5')
    names={1:'Operator login and anonymous control',2:'Viewer read versus threshold write',
           3:'In-range alteration (no pipeline HMAC)',4:'Telemetry replay rejected before AAS writer',
           5:'Login failure limiter (project code)'}
    return dict(case=number,name=names[number],scope='PROJECT_CODE_OFFLINE',status=status,evidence=evidence)
