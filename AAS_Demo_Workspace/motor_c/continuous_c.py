"""Continuous C hardware telemetry with optional local keyboard control.

One local process contains Serial publisher, MQTT subscriber, and two AAS writers.
Existing models must already exist. Use --control for explicit F/R/S commands.
"""
import argparse
from collections import deque
import copy
from contextlib import contextmanager
import json
import logging
from logging.handlers import RotatingFileHandler
import msvcrt
from pathlib import Path
import queue
import threading
import time
import uuid
import urllib.error

import environment_model
from environment_tracker import EnvironmentTracker, validate_combined
import hardware_model
from serial_logger import Lines, utc_now
from serial_mqtt_check import envelope
from mqtt_credentials import configure as configure_mqtt_credentials

ROOT = Path(__file__).resolve().parent


class State:
    """Only the locally active bridge session can replace the current tracker."""
    def __init__(self):
        self.lock = threading.RLock()
        self.active = None
        self.accepted_session = None
        self.env = EnvironmentTracker()

    def new_session(self):
        with self.lock:
            self.active = uuid.uuid4().hex
            return self.active

    def accept(self, observed, now=None, mono=None):
        with self.lock:
            session = observed['payload']['bridge_run_id']
            if session != self.active:
                raise ValueError('inactive bridge session')
            candidate = EnvironmentTracker() if session != self.accepted_session else self.env
            candidate.accept(observed, now=now, mono=mono)
            self.env, self.accepted_session = candidate, session

    def values(self, kind, mono=None):
        with self.lock:
            self.env.tick(mono=mono)
            if kind == 'motor':
                return hardware_model.values_for(self.env.transport.snapshot())
            return environment_model.values_for(self.env.snapshot())


class Log:
    """Bounded logs: at most three 2 MiB files, no growing readback lists."""
    def __init__(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger('continuous-c-'+uuid.uuid4().hex)
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        handler = RotatingFileHandler(folder/'runtime.jsonl', maxBytes=2*1024*1024,
                                      backupCount=2, encoding='utf-8')
        self.logger.addHandler(handler)

    def event(self, filename, event):
        self.logger.info(json.dumps(dict(utc=utc_now(), stream=filename, **event), ensure_ascii=False))

    def close(self):
        for handler in self.logger.handlers[:]:
            handler.close()
            self.logger.removeHandler(handler)


def reset_detected(previous, current):
    if previous is None:
        return False
    # Modular wrap is forward progress. Backward source sequence/uptime starts a new bridge session.
    return any((current[k]-previous[k]) % 2**32 >= 2**31 for k in ('sequence', 'uptime_ms'))


@contextmanager
def owner_lock():
    with (ROOT/'hardware-basyx.lock').open('a+b') as handle:
        if handle.tell() == 0:
            handle.write(b'0')
            handle.flush()
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


class Service:
    def __init__(self, port, log, control=False):
        self.port, self.log = port, log
        self.control = control
        self.command_lock = threading.RLock()
        self.pending_web_id = None
        self.command_results = {}
        self.serial_connected = False
        self.pending_command = None
        self.state = State()
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.incoming = queue.Queue(maxsize=32)
        self.topic = 'university/aas-demo/motor-c-stepper/v1/live/'+uuid.uuid4().hex
        self.threads = []
        self.failure = None
        self.history_lock = threading.Lock()
        self.history = {'motor': deque(maxlen=32), 'environment': deque(maxlen=32)}
        self.client = None
        self.apis = {'motor': hardware_model.API(log), 'environment': environment_model.API(log)}

    def preflight_get(self, api, path, label):
        original_timeout = api.timeout
        try:
            api.timeout = 10
            for attempt in range(1, 4):
                print(f'CHECK {label}: GET (attempt {attempt}/3, timeout 10 s)', flush=True)
                try:
                    return api.get(path)
                except (OSError, urllib.error.URLError) as exc:
                    self.log.event('preflight', {'kind':'connection_error', 'label':label,
                                                'attempt':attempt, 'error':str(exc)})
                    if attempt == 3:
                        raise RuntimeError(f'{label}: BaSyx did not respond successfully after 3 attempts. '
                                           f'Endpoint: {api.base}{path}. Error: {exc}') from exc
                    time.sleep(1)
        finally:
            api.timeout = original_timeout

    def preflight(self):
        # GET only. Do not create or change metadata while starting this service.
        for kind, model in (('motor', hardware_model), ('environment', environment_model)):
            api = self.apis[kind]
            model.verify_shell(self.preflight_get(api, model.SHELL_PATH, kind+' shell'))
            model.verify_metadata(self.preflight_get(api, model.SM_PATH, kind+' submodel'))
            print('CHECK '+kind+': metadata OK', flush=True)

    def mqtt_start(self):
        import paho.mqtt.client as mqtt
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='motor-c-live-'+uuid.uuid4().hex[:12])
        self.client = client
        configure_mqtt_credentials(client)
        client.max_queued_messages_set(8)
        client.max_inflight_messages_set(4)
        client.reconnect_delay_set(min_delay=1, max_delay=10)

        def connected(c, userdata, flags, reason, properties):
            self.ready.clear()
            if not reason.is_failure:
                c.subscribe(self.topic, qos=1)
            self.log.event('mqtt', {'kind':'connect', 'reason':str(reason)})

        def subscribed(c, userdata, mid, reasons, properties):
            if reasons and all(not r.is_failure for r in reasons):
                self.ready.set()

        def disconnected(c, userdata, flags, reason, properties):
            self.ready.clear()
            self.log.event('mqtt', {'kind':'disconnect', 'reason':str(reason)})

        def received(c, userdata, message):
            if message.topic != self.topic or len(message.payload)>8192:
                return
            try:
                self.incoming.put_nowait(dict(payload=json.loads(message.payload),
                                             qos=message.qos, retain=message.retain))
            except (ValueError, queue.Full):
                self.log.event('mqtt', {'kind':'discard_invalid_or_queue_full'})

        client.on_connect, client.on_subscribe = connected, subscribed
        client.on_disconnect, client.on_message = disconnected, received
        client.connect_async('127.0.0.1', 1883, keepalive=15)
        client.loop_start()

    def submit_command(self, text, request_id=None):
        command = text.strip().lower()
        if command not in ('f', 'r', 's'):
            print('Use F, R or S then Enter.', flush=True)
            return False
        with self.command_lock:
            if not self.control or not self.serial_connected or self.stop.is_set():
                print('Command rejected: control disabled or Serial disconnected.', flush=True)
                return False
            # One pending command; Stop always replaces pending motion.
            if self.pending_command is not None and command != 's':
                print('Command pending; try again after sent, or use S.', flush=True)
                return False
            if self.pending_web_id:
                self.command_results[self.pending_web_id]['state']='cancelled'
            self.pending_web_id=request_id
            if request_id:
                self.command_results[request_id]={'state':'queued','command':command}
            self.pending_command = (command, time.monotonic())
        return True

    def send_pending(self, device):
        with self.command_lock:
            pending, self.pending_command = self.pending_command, None
            request_id, self.pending_web_id = self.pending_web_id, None
            if pending is None or self.stop.is_set():
                if request_id:
                    self.command_results[request_id]['state']='cancelled'
                return
            command, created = pending
            if time.monotonic() - created > 1:
                if request_id:
                    self.command_results[request_id]['state']='expired'
                print('Command expired; enter it again.', flush=True)
                return
            # Firmware accepts lowercase single bytes. Never retry a failed write.
            try:
                if device.write(command.encode('ascii')) != 1:
                    raise OSError('Incomplete Serial command write')
            except OSError:
                if request_id:
                    self.command_results[request_id]['state']='uncertain'
                raise
            if request_id:
                self.command_results[request_id]['state']='sent'
            self.log.event('command', {'kind':'sent', 'command':command})
            target=getattr(self,'command_target','Serial')
            print('Sent '+command.upper()+' to '+target+'; check telemetry for result.', flush=True)

    def serial_loop(self):
        import serial
        while not self.stop.is_set():
            try:
                with serial.Serial(self.port, 115200, timeout=.25, write_timeout=.5) as device:
                    device.reset_input_buffer()
                    session = self.state.new_session()
                    framing, previous, index = Lines(), None, 0
                    self.log.event('serial', {'kind':'opened', 'session':session})
                    with self.command_lock:
                        self.serial_connected = True
                    while not self.stop.is_set():
                        self.send_pending(device)
                        for raw, overflow in framing.feed(device.read(1024)):
                            try:
                                if overflow:
                                    raise ValueError('line too long')
                                payload = validate_combined(raw)
                            except (ValueError, UnicodeError) as exc:
                                self.log.event('serial', {'kind':'invalid', 'error':str(exc)})
                                continue
                            if reset_detected(previous, payload):
                                session, index = self.state.new_session(), 0
                                self.log.event('serial', {'kind':'source_counter_reset', 'session':session})
                            previous = payload
                            index += 1
                            if self.ready.is_set():
                                body = envelope(payload, utc_now(), session, index)
                                info = self.client.publish(self.topic, json.dumps(body), qos=1, retain=False)
                                if info.rc != 0:
                                    self.log.event('mqtt', {'kind':'publish_rejected', 'rc':info.rc})
            except (serial.SerialException, OSError) as exc:
                self.log.event('serial', {'kind':'disconnected', 'error':str(exc)})
                with self.command_lock:
                    self.serial_connected = False
                    self.pending_command = None
                    if self.pending_web_id:
                        self.command_results[self.pending_web_id]['state']='cancelled'
                        self.pending_web_id=None
                self.stop.wait(2)
            finally:
                with self.command_lock:
                    self.serial_connected = False
                    self.pending_command = None
                    if self.pending_web_id:
                        self.command_results[self.pending_web_id]['state']='cancelled'
                        self.pending_web_id=None

    def receive_loop(self):
        while not self.stop.is_set():
            try:
                message = self.incoming.get(timeout=.2)
            except queue.Empty:
                continue
            try:
                self.state.accept(message)
                self.log.event('receiver', {'kind':'accepted', 'message':message})
            except (ValueError, KeyError, TypeError) as exc:
                self.log.event('receiver', {'kind':'rejected', 'error':str(exc)})

    def writer(self, kind, model):
        last = None
        api = self.apis[kind]
        while not self.stop.is_set():
            values = self.state.values(kind)
            # Keep existing AAS values until an actual MQTT sample has arrived.
            if self.state.accepted_session is None or values == last:
                self.stop.wait(.1)
                continue
            try:
                # Record before PATCH: a concurrent read may see the change before
                # the PATCH response arrives. Readback, not HTTP status, verifies it.
                with self.history_lock:
                    self.history[kind].append(copy.deepcopy(values))
                code, _ = api.request('PATCH', model.SM_PATH+'/$value', values)
                if code not in (200,204):
                    raise RuntimeError('PATCH HTTP '+str(code))
                if last is None or last['Freshness'] != values['Freshness']:
                    print(kind.upper()+' PATCH: '+values['Freshness'], flush=True)
                last = values
                self.log.event(kind, {'kind':'patched', 'values':values})
            except Exception as exc:
                self.log.event(kind, {'kind':'write_error', 'error':str(exc)})
                self.stop.wait(1)

    def verifier(self, kind, model):
        """Readback cannot block the writer. Match a bounded submitted snapshot.

        Latest-state storage may skip intermediate samples. A match proves only
        the observed snapshot, never that every published sample was read back.
        """
        api = self.apis[kind]
        while not self.stop.is_set():
            with self.history_lock:
                pending = bool(self.history[kind])
            if not pending:
                self.stop.wait(.2)
                continue
            try:
                observed = api.get(model.SM_PATH)
                with self.history_lock:
                    candidates = list(self.history[kind])
                matched = None
                for values in reversed(candidates):
                    try:
                        model.verify_values(observed, values)
                        matched = values
                        break
                    except (ValueError, KeyError, TypeError):
                        continue
                if matched is None:
                    raise ValueError('Readback matches none of the last 32 submitted snapshots')
                self.log.event(kind, {'kind':'verified', 'values':matched,
                                     'latest_submitted':matched == candidates[-1]})
            except Exception as exc:
                self.log.event(kind, {'kind':'readback_error', 'error':str(exc)})
            self.stop.wait(10)

    def guarded(self, target, *args):
        try:
            target(*args)
        except Exception as exc:
            self.failure = repr(exc)
            self.log.event('service', {'kind':'worker_failed', 'worker':target.__name__, 'error':repr(exc)})
            print('Worker failed: '+repr(exc), flush=True)
            self.stop.set()

    def run(self):
        self.preflight()
        bridge = None
        try:
            if self.control:
                from web_control import start
                bridge = start(self)
            self.mqtt_start()
            for target, args in ((self.serial_loop,()), (self.receive_loop,()),
                                 (self.writer,('motor',hardware_model)),
                                 (self.writer,('environment',environment_model)),
                                 (self.verifier,('motor',hardware_model)),
                                 (self.verifier,('environment',environment_model))):
                thread=threading.Thread(target=self.guarded,args=(target,*args))
                self.threads.append(thread)
                thread.start()
            print('Continuous C started. '+('Type F/R/S then Enter. ' if self.control else 'Read-only mode. ')
                  +'Ctrl+C stops telemetry; send S first to stop motor.', flush=True)
            line = ''
            while not self.stop.wait(.05):
                if self.control and msvcrt.kbhit():
                    char = msvcrt.getwch()
                    if char == '\x03':
                        raise KeyboardInterrupt
                    if char in ('\x00', '\xe0'):
                        msvcrt.getwch()
                    elif char == '\r':
                        print('', flush=True)
                        self.submit_command(line)
                        line = ''
                    elif char == '\b':
                        if line:
                            line = line[:-1]
                            print('\b \b', end='', flush=True)
                    elif char.isprintable() and len(line) < 32:
                        line += char
                        print(char, end='', flush=True)
        except KeyboardInterrupt:
            print('Stopping telemetry; no Serial command sent.', flush=True)
        finally:
            self.stop.set()
            if bridge:
                bridge.shutdown()
                bridge.server_close()
            for thread in self.threads:
                thread.join()
            if self.client is not None:
                self.client.disconnect()
                self.client.loop_stop()
            # Dashboard computes expiry even if stored AAS Freshness remains fresh.
            self.log.event('service', {'kind':'stopped'})
        if self.failure is not None:
            raise RuntimeError('Continuous C worker failed: '+self.failure)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default='COM3')
    parser.add_argument('--control', action='store_true', help='Enable local F/R/S + Enter commands')
    parser.add_argument('--check', action='store_true', help='GET model preflight only; no Serial or MQTT')
    args=parser.parse_args()
    log=Log(ROOT/'runtime_continuous')
    try:
        with owner_lock():
            service=Service(args.port,log,control=args.control)
            if args.check:
                service.preflight()
                print('Existing hardware AAS models match. Serial/MQTT not opened.')
            else:
                service.run()
    except (OSError, RuntimeError, ValueError) as exc:
        print('ERROR: '+str(exc), flush=True)
        return 1
    finally:
        log.close()
    return 0


if __name__=='__main__':
    raise SystemExit(main())
