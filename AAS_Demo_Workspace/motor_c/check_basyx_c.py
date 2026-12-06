"""Bounded C integration test, including real delayed HTTP forwarded to BaSyx."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
import urllib.request
import uuid

from adapter_c import Adapter
from basyx_c import API, ROOT, SM_PATH, SHELL_ID, SUBMODEL_ID, bootstrap, new_evidence
from freshness import utc_now
from mqtt_local_check import Probe
from telemetry import make_sample

def main():
    sys.path.insert(0, str(ROOT.parent))
    import demo
    guard = demo.Lock('motor-c-admission')
    try:
        assert not any(demo.busy('motor-c-'+s) for s in ('receiver', 'simulator', 'adapter'))
        assert not any(demo.busy(s) for s in ('a','b','sync','recovery')), 'Run test with A/B idle for exact snapshot comparison'
        lock = demo.Lock('motor-c-adapter')
    finally:
        guard.close()
    evidence = new_evidence('basyx-c-test')
    api = API(evidence)
    publisher = Probe('c-integration')
    adapter = None
    proxy = None
    phase = {'method': None, 'started': threading.Event(), 'released': threading.Event()}
    checks = []
    report = {'passed': False}
    baseline = None

    def snapshot(label):
        result = {}
        for collection, own_id in [('shells', SHELL_ID), ('submodels', SUBMODEL_ID)]:
            body = api.get('/'+collection)
            assert not body.get('paging_metadata', {}).get('cursor')
            result[collection] = {r['id']:r for r in body['result'] if r['id'] != own_id}
        evidence.save(label+'.json', result)
        return result

    def passed(name, **details):
        checks.append({'name': name, 'passed': True, **details})
        print('PASS', name, details, flush=True)

    def wait_verified(sample, freshness, limit=25):
        deadline = time.monotonic()+limit
        while time.monotonic()<deadline:
            try:
                row = adapter.verified.get(timeout=.2)
            except queue.Empty:
                continue
            values = row['expected']
            if values['SessionId']==sample['session_id'] and values['Sequence']==sample['sequence'] and values['Freshness']==freshness:
                return row
        raise TimeoutError('Missing verified '+freshness)

    class Forwarder(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def forward(self):
            data = self.rfile.read(int(self.headers.get('Content-Length', 0))) or None
            delay = phase['method'] == self.command
            if delay:
                phase['method'] = None
                phase['started'].set()
                evidence.event('slow-http.jsonl', {'kind': 'delay_started', 'method': self.command})
                time.sleep(7)
            req = urllib.request.Request('http://127.0.0.1:8082'+self.path, data=data,
                                         method=self.command, headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req, timeout=5) as response:
                body, status = response.read(), response.status
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            if delay:
                evidence.event('slow-http.jsonl', {'kind': 'delay_completed', 'method': self.command})
                phase['released'].set()

        do_GET = forward
        do_PATCH = forward

    try:
        demo.paths()
        source = Path(demo.C['source'])
        source_hashes = {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in source.glob('*.py')}
        baseline = snapshot('unrelated-before')
        bootstrap(api)
        passed('bootstrap_C_IDs_and_metadata')
        topic = 'university/aas-demo/motor-c-stepper/v1/integration-test/'+uuid.uuid4().hex
        proxy = ThreadingHTTPServer(('127.0.0.1',0), Forwarder)
        proxy.daemon_threads = True
        proxy_thread = threading.Thread(target=proxy.serve_forever, daemon=True)
        proxy_thread.start()
        delayed_api = API(evidence, base='http://127.0.0.1:'+str(proxy.server_port), timeout=12)
        adapter = Adapter(evidence, topic=topic, checkpoint=evidence.output/'checkpoint.json', api=delayed_api)
        adapter.start()
        publisher.start()
        session, started = str(uuid.uuid4()), utc_now()
        sample = make_sample(session, started, 1)
        sample.update(setpoint_speed_rpm=7.5, commanded_steps=1234, direction='reverse')
        publisher.publish(topic, sample)
        row = wait_verified(sample,'fresh')
        assert row['observed']['SetpointSpeedRPM']=='7.5' and row['observed']['CommandedSteps']=='1234'
        passed('known_payload_types_values_and_exact_C_ID')
        last_received = row['expected']['LastReceivedAt']
        for invalid in [sample, dict(sample, sequence=0), dict(sample, sequence=1, sampled_at=utc_now())]:
            publisher.publish(topic, invalid)
        stale = wait_verified(sample,'stale')
        assert stale['expected']['LastReceivedAt']==last_received
        current = api.get(SM_PATH)
        evidence.save('stale-readback.json', current)
        passed('source_silent_stale_and_GET_does_not_renew')
        new_session, new_started = str(uuid.uuid4()), utc_now()
        for sequence in range(1,4):
            recovered = make_sample(new_session,new_started,sequence)
            publisher.publish(topic,recovered)
            wait_verified(recovered,'fresh')
        passed('new_session_recovery_three_verified_without_adapter_restart')

        for method in ('PATCH','GET'):
            phase['started'].clear(); phase['released'].clear(); phase['method']=method
            current_sample = make_sample(str(uuid.uuid4()),utc_now(),1)
            publisher.publish(topic,current_sample)
            assert phase['started'].wait(5), 'HTTP delay did not start'
            deadline=time.monotonic()+6
            while adapter.receiver.tracker.snapshot()['freshness']!='stale':
                assert time.monotonic()<deadline, 'watchdog blocked by HTTP'
                time.sleep(.02)
            detected=time.monotonic()
            state=adapter.receiver.tracker.snapshot()
            elapsed=detected-state['last_received_mono']
            assert 5 <= elapsed <= 5.35, elapsed
            assert not phase['released'].is_set(), 'HTTP was not still blocked'
            stale_written=wait_verified(current_sample,'stale',20)
            assert stale_written['expected']['LastReceivedAt']==state['last_received_at']
            passed('watchdog_during_slow_'+method, detected_after_s=elapsed,
                   basyx_stale_verified_after_s=stale_written['completed_mono']-state['last_received_mono'])
        report['passed']=True
    except Exception as error:
        report['error']=repr(error)
        raise
    finally:
        publisher.close()
        if adapter:
            adapter.close()
        if proxy:
            proxy.shutdown(); proxy.server_close()
        if baseline is not None:
            report['all_unrelated_resources_unchanged']=baseline==snapshot('unrelated-after')
            report['source_unchanged']=all(hashlib.sha256((Path(demo.C['source'])/n).read_bytes()).hexdigest()==h for n,h in source_hashes.items())
            report['passed']=report['passed'] and report['all_unrelated_resources_unchanged'] and report['source_unchanged']
        report['checks']=checks
        report['created_clients_and_proxy_closed']=True
        evidence.save('verification.json',report)
        lock.close()
        print('EVIDENCE:',evidence.output,flush=True)
        print(json.dumps(report,indent=2),flush=True)

if __name__ == '__main__':
    main()
