"""Shared local MQTT transport. Network callbacks never perform HTTP or Serial I/O."""
import json
import math
import os
from pathlib import Path
import threading
import time
import uuid
from c_profiles import PROFILES

PREFIX = 'iiot/v1/'
TELEMETRY = {key: PREFIX + 'motor-' + key.lower() + '/telemetry' for key in ('A', 'B', 'C')}
TWINS = {key: PREFIX + 'twin/' + key for key in ('A', 'B', 'C', 'DHT')}
TELEMETRY['C_SIM'] = PROFILES['sim'].telemetry
TWINS.update({key:PREFIX+'twin/'+key for key in ('C_SIM','DHT_SIM')})
COMMAND = PREFIX + 'motor-c/command'
RESULT = PREFIX + 'motor-c/command-result'


def decode(raw):
    def number(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError('Nonfinite JSON')
        return parsed
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('Duplicate JSON field')
            result[key] = value
        return result
    if len(raw) > 16384:
        raise ValueError('MQTT payload too large')
    return json.loads(raw, object_pairs_hook=pairs, parse_float=number,
                      parse_constant=lambda text: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


class Bus:
    def __init__(self, role, subscriptions=(), receive=None):
        import paho.mqtt.client as mqtt
        path = Path(os.environ.get('IIOT_MQTT_CONFIG', str(
            Path(__file__).resolve().parent.parent / 'simulation' / '.mqtt' / 'clients.json')))
        credentials = json.loads(path.read_text(encoding='utf-8'))
        self.role, self.receive = role, receive
        self.ready = threading.Event()
        self.error = None
        self.invalid = 0
        self.subscriptions = tuple(subscriptions)
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id='iiot-' + role + '-' + uuid.uuid4().hex[:12],
                                  clean_session=True)
        self.client.username_pw_set(role, credentials[role])
        self.client.max_queued_messages_set(32)
        self.client.max_inflight_messages_set(8)
        self.client.reconnect_delay_set(1, 5)
        self.client.on_connect = self._connected
        self.client.on_disconnect = self._disconnected
        self.client.on_subscribe = self._subscribed
        self.client.on_message = self._message

    def _connected(self, client, userdata, flags, reason, properties):
        self.ready.clear()
        if reason.is_failure:
            self.error = str(reason)
        elif self.subscriptions:
            client.subscribe([(topic, 1) for topic in self.subscriptions])
        else:
            self.error = None
            self.ready.set()

    def _subscribed(self, client, userdata, mid, reasons, properties):
        if not reasons or any(reason.is_failure for reason in reasons):
            self.error = 'MQTT subscription refused'
        else:
            self.error = None
            self.ready.set()

    def _disconnected(self, client, userdata, flags, reason, properties):
        self.ready.clear()

    def _message(self, client, userdata, message):
        if message.retain or message.qos != 1:
            self.invalid += 1
            return
        try:
            value = decode(message.payload)
            if not isinstance(value, dict):
                raise ValueError('MQTT object required')
            if self.receive:
                self.receive(message.topic, value)
        except (ValueError, KeyError, TypeError, AttributeError, UnicodeError, OverflowError):
            self.invalid += 1

    def start(self, timeout=15):
        self.client.connect_async('127.0.0.1', int(os.environ.get('IIOT_MQTT_PORT', '1885')), 15)
        self.client.loop_start()
        if not self.ready.wait(timeout):
            self.close()
            raise RuntimeError('MQTT not ready: ' + (self.error or 'check broker/credentials'))

    def publish(self, topic, value):
        # Do not queue new traffic while disconnected, especially motion commands.
        if not self.ready.is_set():
            return False
        return self.client.publish(topic, json.dumps(value, allow_nan=False), qos=1, retain=False).rc == 0

    def close(self):
        self.ready.clear()
        self.client.disconnect()
        self.client.loop_stop()


def valid_id(value):
    return isinstance(value, str) and len(value) == 32 and all(c in '0123456789abcdef' for c in value)


class OrderedSamples:
    """Reject duplicates/replays without treating a repeated message as a new sample."""
    def __init__(self):
        self.latest = {}

    def accept(self, key, message, now=None):
        now = time.time() if now is None else now
        if not isinstance(message, dict) or type(message.get('schema_version')) is not int or message['schema_version'] != 1:
            raise ValueError('Invalid telemetry schema')
        session, sequence, stamp = message['session'], message['sequence'], message['sampled_at']
        if not valid_id(session) or type(sequence) is not int or sequence < 1:
            raise ValueError('Invalid telemetry identity')
        if type(stamp) not in (int, float) or not now - 3 <= stamp <= now + .5:
            raise ValueError('Expired or future telemetry')
        old = self.latest.get(key)
        if old:
            if session == old[0] and (sequence <= old[1] or stamp <= old[2]):
                raise ValueError('Duplicate or old sample')
            if session != old[0] and stamp <= old[2]:
                raise ValueError('Old source session')
        self.latest[key] = (session, sequence, stamp)

