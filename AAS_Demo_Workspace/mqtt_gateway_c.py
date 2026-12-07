"""C simulation or existing ESP32 Serial firmware <-> shared MQTT, with explicit source isolation."""
import argparse
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent / 'motor_c'))
from continuous_c import Service, Log, owner_lock
from mqtt_bus import Bus, TELEMETRY, COMMAND, RESULT, valid_id
from freshness import timestamp
from c_profiles import profile
from c_motor_model import MotorModel


class Gateway(Service):
    def __init__(self, port, log, control=False, bus=None, mode='serial'):
        super().__init__(port, log, control=control)
        self.profile=profile(mode)
        self.bus = bus or Bus('gateway_c', (self.profile.command,), self.command)
        self.ready = self.bus.ready
        self.topic = self.profile.telemetry
        # Reuse Serial framing/reset detection. The legacy serial loop publishes through this shim.
        self.client = SimpleNamespace(publish=self.telemetry)
        self.command_deadlines = {}
        self.predictor=None
        self.prediction_session=None

    def telemetry(self, topic, body, qos=1, retain=False):
        from mqtt_bus import decode
        envelope = decode(body)
        if envelope.get('source_kind')!=self.profile.source_kind:
            raise ValueError('Gateway source kind does not match selected mode')
        from environment_tracker import validate_combined
        import json
        raw=validate_combined(json.dumps(envelope['telemetry']).encode())
        with self.command_lock:
            if self.prediction_session!=envelope['bridge_run_id']:
                self.predictor=MotorModel()
                self.predictor.seed(raw,time.monotonic())
                self.prediction_session=envelope['bridge_run_id']
            prediction=self.predictor.prediction(time.monotonic())
        message = dict(schema_version=1, device=self.profile.motor, mode=self.profile.mode,
                       session=envelope['bridge_run_id'], prediction=prediction,
                       sequence=envelope['bridge_index'], sampled_at=timestamp(envelope['pc_received_at']),
                       envelope=envelope)
        return SimpleNamespace(rc=0 if self.bus.publish(self.profile.telemetry, message) else 4)

    def report(self, request_id):
        result = self.command_results[request_id]
        self.bus.publish(self.profile.result, dict(id=request_id, state=result['state'],mode=self.profile.mode,
            target_session=result.get('target_session'), command=result.get('command')))

    def command(self, topic, data):
        if topic != self.profile.command or not isinstance(data, dict) or not valid_id(data.get('id')):
            raise ValueError('Invalid MQTT command')
        request_id, now = data['id'], time.time()
        with self.command_lock:
            if request_id in self.command_results:
                self.report(request_id)
                return
            # Only evict expired IDs; a burst cannot evict a still-executable command ID.
            for old in list(self.command_results):
                if self.command_deadlines.get(old, now) < now - 10 and old != self.pending_web_id:
                    self.command_results.pop(old)
                    self.command_deadlines.pop(old, None)
            if len(self.command_results) >= 200:
                self.bus.publish(self.profile.result, dict(id=request_id, target_session=data.get('target_session'), state='rejected',mode=self.profile.mode))
                return
            created, expires = data.get('created_at'), data.get('expires_at')
            if type(created) not in (int,float) or type(expires) not in (int,float):
                raise ValueError('Command requires timestamps')
            valid_time = now-.1 < expires <= created+1.01 and now-1.1 <= created <= now+.5
            state = 'expired' if not valid_time or expires <= now else 'rejected'
            previous = self.pending_web_id
            if (valid_time and expires > now and data.get('target_session') == self.state.active
                    and data.get('mode',self.profile.mode)==self.profile.mode
                    and data.get('command') in ('f','r','s')
                    and self.submit_command(data['command'], request_id=request_id)):
                state = 'queued'
                # Preserve the original network deadline in the existing one-second Serial queue.
                self.pending_command = (data['command'], time.monotonic()-(1-min(1,expires-now)))
            result = self.command_results.setdefault(request_id, {'command':data.get('command')})
            result.update(state=state, target_session=data.get('target_session'))
            self.command_deadlines[request_id] = expires
            if previous and previous != request_id:
                self.report(previous)
            self.report(request_id)

    def send_pending(self, device):
        with self.command_lock:
            request_id = self.pending_web_id
            pending=self.pending_command
            if request_id and self.command_results[request_id].get('target_session') != self.state.active:
                self.pending_command = None
            try:
                super().send_pending(device)
                if (pending and request_id and self.command_results[request_id]['state']=='sent'
                        and self.predictor is not None):
                    self.predictor.command(pending[0],time.monotonic(),request_id)
            finally:
                if request_id:
                    self.report(request_id)

    def run(self):
        self.bus.start()
        thread = threading.Thread(target=self.guarded, args=(self.serial_loop,), daemon=True)
        thread.start()
        try:
            print('C MQTT gateway started; no AAS writes. Ctrl+C stops telemetry only.', flush=True)
            while not self.stop.wait(.2):
                pass
        except KeyboardInterrupt:
            pass
        finally:
            self.stop.set()
            thread.join(5)
            self.bus.close()
        if self.failure:
            raise RuntimeError(self.failure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default='COM3')
    parser.add_argument('--mode', choices=('sim','serial'), default='serial')
    parser.add_argument('--control', action='store_true', help='Allow authenticated MQTT F/R/S commands')
    args = parser.parse_args()
    if args.mode=='sim':
        from c_simulator import run
        run(args.control)
        return
    log = Log(Path(__file__).resolve().parent/'motor_c'/'runtime_continuous')
    try:
        with owner_lock():
            Gateway(args.port, log, args.control).run()
    finally:
        log.close()


if __name__ == '__main__':
    main()
