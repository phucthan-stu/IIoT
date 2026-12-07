"""MQTT telemetry -> verified HTTP AAS updates -> MQTT dashboard snapshots."""
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
import threading
import time
import uuid
import math
import os

from workspace_config import configuration
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, configuration()['source'])
sys.path.insert(0, str(ROOT / 'motor_c'))
import aas_sync
import environment_model
from environment_tracker import EnvironmentTracker, validate_combined
import hardware_model
from mqtt_bus import Bus, TELEMETRY, TWINS, OrderedSamples
import json
from c_profiles import PROFILES
from c_motor_model import comparison
import c_sim_models


def iso(stamp):
    return datetime.fromtimestamp(stamp, timezone.utc).isoformat()


def write_ab(key, values):
    """Update a complete operational sample, then verify one submodel readback."""
    path='/submodels/'+aas_sync.encoded_submodel_id(key)
    response=aas_sync.request('PATCH',path+'/$value',json=values,timeout=3)
    response.raise_for_status()
    response=aas_sync.request('GET',path,timeout=3)
    response.raise_for_status()
    model=response.json()
    expected_id='urn:university:aas-demo:submodel:motor-'+key.lower()+':operational'
    if model.get('id')!=expected_id:
        raise ValueError('A/B readback identity mismatch')
    observed={prop['idShort']:prop.get('value') for prop in model['submodelElements']}
    for name,wanted in values.items():
        actual=observed[name]
        matches=(str(actual).lower()==str(wanted).lower() if type(wanted) is bool
                 else math.isclose(float(actual),wanted,rel_tol=0,abs_tol=.005))
        if not matches:
            raise ValueError('A/B readback value mismatch: '+name)


class Sink:
    def event(self, *args):
        pass

    def save(self, *args):
        pass


class Samples:
    def __init__(self):
        self.lock = threading.RLock()
        self.order = OrderedSamples()
        self.ab = {}
        self.environments = {}
        self.c_sessions = {}
        self.comparisons = {}

    def receive(self, topic, message):
        key = next((k for k, value in TELEMETRY.items() if value == topic), None)
        if not key or message.get('device') != key:
            raise ValueError('Topic/device mismatch')
        with self.lock:
            if key in ('A', 'B'):
                values = message['values']
                if not isinstance(values, dict) or set(values) != {'MotorTemperature','MotorSpeed','MotorCurrent','OperatingState'}:
                    raise ValueError('Unexpected A/B properties')
                if type(values['OperatingState']) is not bool or any(
                    type(values[name]) not in (int, float) or not math.isfinite(values[name])
                    for name in ('MotorTemperature','MotorSpeed','MotorCurrent')):
                    raise ValueError('Invalid A/B values')
                self.order.accept(key, message)
                self.ab[key] = copy.deepcopy(message)
            else:
                selected=PROFILES['sim' if key=='C_SIM' else 'serial']
                if message.get('mode',selected.mode)!=selected.mode:
                    raise ValueError('C topic/mode mismatch')
                body = message['envelope']
                validate_combined(json.dumps(body['telemetry']).encode())
                if body.get('source_kind')!=selected.source_kind:
                    raise ValueError('C source kind does not match its namespace')
                if body['bridge_run_id'] != message['session'] or body['bridge_index'] != message['sequence']:
                    raise ValueError('C envelope identity mismatch')
                reference=comparison(message.get('prediction'),body['telemetry'])
                old = dict(self.order.latest)
                try:
                    self.order.accept(key, message)
                    tracker = (self.environments[key] if self.c_sessions.get(key)==message['session']
                               else EnvironmentTracker(source_kind=selected.source_kind))
                    tracker.accept({'payload': body, 'qos': 1, 'retain': False})
                except Exception:
                    self.order.latest = old
                    raise
                self.environments[key], self.c_sessions[key] = tracker, message['session']
                self.comparisons[key]=reference

    def snapshot(self, key):
        with self.lock:
            if key in ('A', 'B'):
                message = self.ab.get(key)
                if message is None:
                    return None
                age = max(0, time.time() - message['sampled_at'])
                values = copy.deepcopy(message['values'])
                fresh = 'fresh' if age < 3 else 'stale'
                return values, message['sampled_at'], message['session'], message['sequence'], fresh, message['sampled_at'] + 3, None
            simulation=key in ('C_SIM','DHT_SIM')
            motor_key='C_SIM' if simulation else 'C'
            tracker=self.environments.get(motor_key)
            if tracker is None:
                return None
            tracker.tick()
            state = tracker.snapshot()
            if key in ('C','C_SIM'):
                model=c_sim_models.MOTOR if simulation else hardware_model
                values = model.values_for(tracker.transport.snapshot())
                stamp = datetime.fromisoformat(state['sample']['pc_received_at']).timestamp()
                deadline = stamp + hardware_model.STALE_SECONDS
            else:
                model=c_sim_models.ENVIRONMENT if simulation else environment_model
                values = model.values_for(state)
                stamp = (datetime.fromisoformat(state['last_received_at']).timestamp()
                         if state['last_received_at'] else datetime.fromisoformat(state['sample']['pc_received_at']).timestamp())
                remaining = (tracker.good_mono + environment_model.STALE_SECONDS - time.monotonic()
                             if tracker.good_mono is not None else 0)
                transport_stamp = datetime.fromisoformat(state['sample']['pc_received_at']).timestamp()
                deadline = min(time.time() + remaining, transport_stamp + hardware_model.STALE_SECONDS)
            reference=copy.deepcopy(self.comparisons.get(motor_key)) if key in ('C','C_SIM') else None
            return values, stamp, self.c_sessions[motor_key], state['sample']['bridge_index'], values['Freshness'], deadline, reference


class Adapter:
    def __init__(self, bus=None):
        self.samples = Samples()
        self.bus = bus or Bus('aas_adapter', TELEMETRY.values(), self.samples.receive)
        self.stop = threading.Event()
        self.session = uuid.uuid4().hex
        self.sequences = {key: 0 for key in TWINS}
        self.threads = []

    def publish(self, key, item, deadline):
        self.sequences[key] += 1
        self.bus.publish(TWINS[key], dict(schema_version=1, device=key, session=self.session,
            sequence=self.sequences[key], sampled_at=time.time(), fresh_until=deadline, item=item))

    def writer(self, key):
        last, last_item, last_deadline, heartbeat = None, None, 0, 0
        model = {'C':hardware_model,'DHT':environment_model,'C_SIM':c_sim_models.MOTOR,
                 'DHT_SIM':c_sim_models.ENVIRONMENT}.get(key)
        api = model.API(Sink(), base=os.environ.get('AAS_BASE_URL','http://127.0.0.1:8082')) if model else None
        while not self.stop.is_set():
            sample = self.samples.snapshot(key)
            if sample is None:
                self.stop.wait(.1)
                continue
            values, stamp, session, sequence, freshness, deadline, reference = sample
            identity = (values, stamp, session, freshness)
            if identity != last:
                try:
                    if key in ('A', 'B'):
                        write_ab(key, values)
                    else:
                        code, _ = api.request('PATCH', model.SM_PATH+'/$value', values)
                        if code not in (200, 204):
                            raise RuntimeError('AAS PATCH HTTP ' + str(code))
                        model.verify_values(api.get(model.SM_PATH), values)
                    # Freshness is evaluated again by the dashboard; HTTP may have taken time.
                    display = dict(values)
                    if key in ('A', 'B'):
                        display.update(HasSample=True, LastReceivedAt=iso(stamp), StaleAfterSeconds=3,
                                       Freshness=freshness, BridgeRunId=session, Sequence=sequence)
                    last_item = dict(key=key, ok=True, values=display, read_at=iso(stamp),
                                     quality={'state':freshness,'age_seconds':round(max(0,time.time()-stamp),3)},
                                     transport='mqtt', aas_verified=True)
                    if key not in ('A','B'):
                        last_item.update(mode='sim' if key.endswith('_SIM') else 'serial',
                                         source_kind='simulator' if key.endswith('_SIM') else 'esp32_serial',
                                         comparison=reference,shell_id=model.SHELL_ID,submodel_id=model.SUBMODEL_ID)
                    last, last_deadline = copy.deepcopy(identity), deadline
                    print(key + ' basyx_verified seq=' + str(sequence) + ' ' + freshness, flush=True)
                except Exception as exc:
                    self.publish(key, dict(key=key, ok=False, values={}, error='AAS update/readback failed: '+str(exc),
                        quality={'state':'unavailable','age_seconds':None}, transport='mqtt', aas_verified=False), 0)
                    self.stop.wait(1)
                    continue
            if last_item is not None and time.monotonic() - heartbeat >= 1:
                self.publish(key, last_item, last_deadline)
                heartbeat = time.monotonic()
            self.stop.wait(.1)

    def run(self):
        self.bus.start()
        try:
            for key in TWINS:
                thread = threading.Thread(target=self.writer, args=(key,), daemon=True)
                self.threads.append(thread)
                thread.start()
            while not self.stop.wait(.5):
                if any(not thread.is_alive() for thread in self.threads):
                    raise RuntimeError('AAS writer thread failed')
        except KeyboardInterrupt:
            pass
        finally:
            self.stop.set()
            for thread in self.threads:
                thread.join(30)
            self.bus.close()


def main():
    import demo
    # Shared lock also used by the old launcher sync action.
    lock = demo.Lock('aas-writer')
    try:
        demo.no_external_writer()
        Adapter().run()
    finally:
        lock.close()


if __name__ == '__main__':
    main()
