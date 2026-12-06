"""Controlled delivery test: independent witness plus positive controls."""
import getpass
import json
import queue
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from test_mqtt_security_live import Probe


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def subscribe(probe, topic):
    probe.client.subscribe(topic, qos=1)
    return probe.sub.get(timeout=8)


def publish(probe, topic, payload):
    probe.client.publish(topic, payload, qos=1, retain=False)
    require(probe.pub.get(timeout=8) < 128, 'Publish rejected')


def main():
    password = getpass.getpass('Password for security_probe (not motorc_live): ')
    reader, witness = Probe(), Probe('anonymous')
    witness.client.username_pw_set('security_probe', password)
    token = uuid.uuid4().hex
    allowed = 'university/aas-demo/motor-c-stepper/v1/live/read-check-' + token
    forbidden = 'university/aas-demo/security-denied/' + token
    result = {'case':'forbidden_read_delivery', 'status':'INCONCLUSIVE',
              'utc':datetime.now(timezone.utc).isoformat(), 'window_seconds':5,
              'witness_messages':0, 'positive_controls':0}
    try:
        require(reader.connect() == 0 and witness.connect() == 0, 'Login failed')
        require(subscribe(reader, allowed) == [1], 'Positive-control subscription failed')
        codes = subscribe(reader, forbidden)
        require(codes in ([1], [135]), 'Unexpected SUBACK')
        result['reader_suback'] = codes
        require(subscribe(witness, forbidden) == [1], 'Witness subscription failed')
        publish(reader, allowed, b'before')
        require(reader.messages.get(timeout=8) == (allowed,b'before'), 'Before control missing')
        result['positive_controls'] += 1
        for index in range(3):
            payload = (token + '-' + str(index)).encode()
            publish(witness, forbidden, payload)
            require(witness.messages.get(timeout=8) == (forbidden,payload), 'Witness did not receive payload')
            result['witness_messages'] += 1
        leaked = False
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            try:
                topic, body = reader.messages.get(timeout=min(.25, max(.001, deadline-time.monotonic())))
                if topic == forbidden:
                    leaked = True
            except queue.Empty:
                pass
        publish(reader, allowed, b'after')
        deadline = time.monotonic() + 8
        while True:
            topic, body = reader.messages.get(timeout=max(.001, deadline-time.monotonic()))
            if topic == forbidden:
                leaked = True
            if (topic,body) == (allowed,b'after'):
                break
            require(time.monotonic() < deadline, 'After control missing')
        result['positive_controls'] += 1
        result['status'] = 'FAIL' if leaked else 'PASS'
        result['detail'] = 'Unauthorized delivery observed' if leaked else '3 witnessed messages withheld from live client; before/after controls received'
    except (OSError, queue.Empty, RuntimeError) as exc:
        result['detail'] = 'Incomplete test: ' + type(exc).__name__
    finally:
        reader.close()
        witness.close()
    folder = Path(__file__).resolve().parent / 'security_results'
    folder.mkdir(exist_ok=True)
    path = folder / ('read-acl-' + token + '.json')
    path.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))
    print('Evidence:', path)
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
