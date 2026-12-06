"""Explicit live MQTT5 probe; no Serial, motor commands, or AAS writes.

Run as a script, not as an offline unittest. Timeouts never prove denial.
"""
import json
import queue
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt
from mqtt_credentials import configure


class Probe:
    def __init__(self, mode='valid'):
        self.conn = queue.Queue()
        self.sub = queue.Queue()
        self.pub = queue.Queue()
        self.messages = queue.Queue()
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id='security-check-' + uuid.uuid4().hex,
                                  protocol=mqtt.MQTTv5)
        if mode == 'valid' and not configure(self.client):
            raise RuntimeError('Missing local credentials; run mqtt_credentials.py')
        if mode == 'wrong':
            self.client.username_pw_set('motorc_live', uuid.uuid4().hex + uuid.uuid4().hex)
        self.client.on_connect = lambda c,u,f,r,p: self.conn.put(r.value)
        self.client.on_subscribe = lambda c,u,m,r,p: self.sub.put([x.value for x in r])
        self.client.on_publish = lambda c,u,m,r,p: self.pub.put(r.value)
        self.client.on_message = lambda c,u,m: self.messages.put((m.topic, m.payload))

    def connect(self):
        self.client.connect('127.0.0.1', 1883, keepalive=15)
        self.client.loop_start()
        return self.conn.get(timeout=8)

    def close(self):
        self.client.disconnect()
        self.client.loop_stop()


def main():
    results = []
    def record(case, status, detail):
        results.append(dict(case=case, status=status, detail=detail))
        print(status + ': ' + case + ' - ' + detail, flush=True)

    for mode in ('anonymous', 'wrong'):
        probe = Probe(mode)
        try:
            code = probe.connect()
            record(mode + '_login', 'PASS' if code in (134,135) else 'FAIL',
                   'CONNACK=' + str(code))
        except (OSError, queue.Empty):
            record(mode + '_login', 'INCONCLUSIVE', 'No authentication response; timeout/network failure is not denial evidence')
        finally:
            probe.close()

    probe = Probe()
    try:
        code = probe.connect()
        if code != 0:
            record('valid_login', 'FAIL', 'CONNACK=' + str(code))
        else:
            record('valid_login', 'PASS', 'CONNACK=0')
            topic = 'university/aas-demo/motor-c-stepper/v1/live/security-check-' + uuid.uuid4().hex
            probe.client.subscribe(topic, qos=1)
            codes = probe.sub.get(timeout=8)
            if codes != [1]:
                raise RuntimeError('Allowed topic subscription failed: ' + str(codes))
            body = uuid.uuid4().hex.encode()
            probe.client.publish(topic, body, qos=1, retain=False)
            ack = probe.pub.get(timeout=8)
            observed = probe.messages.get(timeout=8)
            record('allowed_topic_roundtrip', 'PASS' if ack < 128 and observed == (topic,body) else 'FAIL',
                   'PUBACK=' + str(ack) + '; unique payload received=' + str(observed == (topic,body)))
            forbidden = 'university/aas-demo/security-denied/' + uuid.uuid4().hex
            probe.client.publish(forbidden, body, qos=1, retain=False)
            ack = probe.pub.get(timeout=8)
            record('forbidden_publish', 'PASS' if ack == 135 else 'FAIL', 'PUBACK=' + str(ack))
            probe.client.subscribe(forbidden, qos=1)
            codes = probe.sub.get(timeout=8)
            record('forbidden_subscribe', 'PASS' if codes == [135] else 'INCONCLUSIVE',
                   'SUBACK=' + str(codes) + '; granted subscription does not prove permission to receive; delivery ACL needs a separately authorized publisher')
    except (OSError, queue.Empty, RuntimeError) as exc:
        record('authorized_client_checks', 'INCONCLUSIVE', type(exc).__name__ + '; inspect broker availability and ACL')
    finally:
        probe.close()
    dest = Path(__file__).resolve().parent / 'security_results'
    dest.mkdir(exist_ok=True)
    path = dest / ('mqtt-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:6] + '.json')
    path.write_text(json.dumps({'utc':datetime.now(timezone.utc).isoformat(),
        'scope':'local MQTT5 authentication and topic ACL; no TLS or mechanical test',
        'results':results}, indent=2), encoding='utf-8')
    print('Evidence: ' + str(path))
    return 0 if all(x['status'] == 'PASS' for x in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
