"""Offline MQTT pipeline tests. No real broker, HTTP writes, Serial or motion."""
import copy
import json
import threading
import time
import tempfile
from pathlib import Path
import sys
from io import BytesIO
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from mqtt_bus import Bus, OrderedSamples, TELEMETRY, TWINS, COMMAND, RESULT, decode
from mqtt_aas_adapter import Samples, Adapter
from mqtt_dashboard import MQTTDashboard
from mqtt_gateway_c import Gateway


class FakeBus:
    def __init__(self, *args, **kwargs):
        self.ready = threading.Event()
        self.ready.set()
        self.sent = []
        self.on_publish = None

    def publish(self, topic, value):
        self.sent.append((topic, copy.deepcopy(value)))
        if self.on_publish:
            self.on_publish(topic, value)
        return self.ready.is_set()

    def start(self):
        pass

    def close(self):
        self.ready.clear()


def ab(sequence=1, stamp=None, session='a'*32):
    return dict(schema_version=1, device='A', session=session, sequence=sequence,
                sampled_at=time.time() if stamp is None else stamp,
                values=dict(MotorTemperature=65.5, MotorSpeed=1400, MotorCurrent=3.2, OperatingState=True))


def twin(key='A', deadline=None):
    return dict(schema_version=1, device=key, session='b'*32, sequence=1, sampled_at=time.time(),
        fresh_until=time.time()+3 if deadline is None else deadline,
        item=dict(key=key, ok=True, values={'BridgeRunId':'c'*32},
                  quality={'state':'fresh','age_seconds':0}, aas_verified=True))


def dashboard():
    with patch('mqtt_dashboard.Bus', FakeBus):
        return MQTTDashboard()


class PipelineTests(unittest.TestCase):
    def test_web_control_still_requires_operator_origin_and_csrf(self):
        sys.path.insert(0,str(Path(__file__).resolve().parent/'dashboard'))
        from server import LiveDashboard, handler_for
        from history_store import HistoryStore
        backend=dashboard()
        backend.receive(TWINS['C'],twin('C'))
        with tempfile.TemporaryDirectory() as folder:
            store=HistoryStore(Path(folder)/'history.db')
            live=LiveDashboard(backend,store)
            live.auth.valid=lambda token:token=='operator'
            handler=handler_for(live)
            for cookie,origin,csrf,expected in (
                ('','http://127.0.0.1:8090',live.settings_token,403),
                ('operator','https://example.org',live.settings_token,403),
                ('operator','http://127.0.0.1:8090','incorrect',403),
                ('operator','http://127.0.0.1:8090',live.settings_token,200)):
                h=object.__new__(handler)
                payload=json.dumps({'id':'d'*32,'command':'f'}).encode()
                h.path='/api/control'
                h.server=SimpleNamespace(server_port=8090)
                h.headers={'Host':'127.0.0.1:8090','Origin':origin,'X-Settings-Token':csrf,
                    'Cookie':'operator_session='+cookie,'Content-Type':'application/json','Content-Length':str(len(payload))}
                h.rfile,h.wfile=BytesIO(payload),BytesIO()
                codes=[]
                h.send_error=lambda code,*a:codes.append(code)
                h.send_response=lambda code:codes.append(code)
                h.send_header=lambda *a:None
                h.end_headers=lambda:None
                h.do_POST()
                self.assertEqual(codes,[expected])
                self.assertEqual(len(backend.bus.sent),1 if expected==200 else 0)
            store.close()

    def test_decode_rejects_duplicates_nonfinite_and_oversize(self):
        for value in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":1e999}', ' ' * 16385):
            with self.assertRaises(ValueError):
                decode(value)

    def test_order_rejects_duplicate_old_expired_and_future_samples(self):
        order = OrderedSamples()
        order.accept('A', ab(stamp=100), now=100)
        for value in (ab(stamp=100), ab(2,99), ab(2,96), ab(2,101), ab(1,99,'d'*32)):
            with self.assertRaises(ValueError):
                order.accept('A', value, now=100)
        order.accept('A', ab(1,100.1,'d'*32), now=100.1)

    def test_invalid_values_do_not_advance_accepted_sequence(self):
        samples = Samples()
        message = ab()
        invalid = copy.deepcopy(message)
        invalid['values']['MotorSpeed'] = True
        with self.assertRaises(ValueError):
            samples.receive(TELEMETRY['A'], invalid)
        samples.receive(TELEMETRY['A'], message)
        self.assertEqual(samples.snapshot('A')[0]['MotorSpeed'], 1400)

    def test_wrong_topic_cannot_replace_another_device(self):
        with self.assertRaises(ValueError):
            Samples().receive(TELEMETRY['B'], ab())

    def test_retained_and_qos_zero_commands_are_not_delivered(self):
        bus = object.__new__(Bus)
        bus.invalid, bus.receive = 0, MagicMock()
        for retain, qos in ((True,1),(False,0)):
            bus._message(None,None,SimpleNamespace(retain=retain,qos=qos,payload=b'{}',topic=COMMAND))
        bus.receive.assert_not_called()
        self.assertEqual(bus.invalid,2)

    def test_disconnected_bus_does_not_publish_new_commands(self):
        bus = object.__new__(Bus)
        bus.ready, bus.client = threading.Event(), MagicMock()
        self.assertFalse(bus.publish(COMMAND, {'command':'f'}))
        bus.client.publish.assert_not_called()

    def test_http_readback_must_succeed_before_snapshot_is_verified(self):
        bus = FakeBus()
        adapter = Adapter(bus)
        adapter.samples.receive(TELEMETRY['A'], ab())
        bus.on_publish = lambda *args: adapter.stop.set()
        with patch('mqtt_aas_adapter.write_ab') as update:
            adapter.writer('A')
            update.assert_called_once()
        self.assertTrue(bus.sent[-1][1]['item']['aas_verified'])
        self.assertEqual(bus.sent[-1][0],TWINS['A'])

    def test_failed_aas_write_does_not_emit_verified_values(self):
        bus = FakeBus()
        adapter = Adapter(bus)
        adapter.samples.receive(TELEMETRY['A'], ab())
        bus.on_publish = lambda *args: adapter.stop.set()
        with patch('mqtt_aas_adapter.write_ab',side_effect=OSError('synthetic')):
            adapter.writer('A')
        self.assertFalse(bus.sent[-1][1]['item']['aas_verified'])
        self.assertFalse(bus.sent[-1][1]['item']['ok'])

    def test_dashboard_recomputes_source_expiry_even_with_new_heartbeat(self):
        api = dashboard()
        message = twin(deadline=time.time()-1)
        api.receive(TWINS['A'],message)
        result = api.evaluate({key:api.read(key) for key in TWINS})
        self.assertEqual(result['items']['A']['quality']['state'],'stale')

    def test_dashboard_marks_snapshot_stale_when_broker_disconnects(self):
        api = dashboard()
        api.receive(TWINS['A'],twin())
        api.bus.ready.clear()
        result = api.evaluate({key:api.read(key) for key in TWINS})
        self.assertEqual(result['items']['A']['quality']['state'],'stale')

    def test_dashboard_does_not_send_commands_without_fresh_c(self):
        api = dashboard()
        self.assertEqual(api.control({'id':'d'*32,'command':'f'})['state'],'rejected')
        self.assertFalse(api.bus.sent)

    def test_dashboard_publishes_each_command_only_once_and_matches_results(self):
        api = dashboard()
        api.receive(TWINS['C'],twin('C'))
        data={'id':'d'*32,'command':'f'}
        api.control(data)
        api.control(data)
        self.assertEqual(len(api.bus.sent),1)
        command = api.bus.sent[0][1]
        self.assertEqual(command['target_session'],'c'*32)
        api.receive(RESULT,dict(id=data['id'],target_session='e'*32,state='sent'))
        self.assertEqual(api.control(data,True)['state'],'queued')
        api.receive(RESULT,dict(id=data['id'],target_session='c'*32,state='sent'))
        self.assertEqual(api.control(data,True)['state'],'sent')


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.bus = FakeBus()
        self.gateway = Gateway('FAKE_COM',SimpleNamespace(event=lambda *a:None),True,self.bus)
        self.gateway.serial_connected = True
        self.session = self.gateway.state.new_session()
        self.device = MagicMock()
        self.device.write.return_value = 1

    def command(self, key='f', request_id='a'*32, **changes):
        data = dict(id=request_id, command=key, target_session=self.session,
                    created_at=time.time(), expires_at=time.time()+1)
        data.update(changes)
        self.gateway.command(COMMAND,data)
        return data

    def test_duplicate_command_executes_once(self):
        data = self.command()
        self.gateway.send_pending(self.device)
        self.gateway.command(COMMAND,data)
        self.gateway.send_pending(self.device)
        self.device.write.assert_called_once_with(b'f')
        self.assertEqual(self.bus.sent[-1][1]['state'],'sent')

    def test_expired_and_wrong_session_commands_never_reach_serial(self):
        self.command(created_at=time.time()-2,expires_at=time.time()-1)
        self.command(request_id='b'*32,target_session='e'*32)
        self.gateway.send_pending(self.device)
        self.device.write.assert_not_called()

    def test_new_serial_session_cancels_queued_motion(self):
        self.command()
        self.gateway.state.new_session()
        self.gateway.send_pending(self.device)
        self.device.write.assert_not_called()
        self.assertEqual(self.bus.sent[-1][1]['state'],'cancelled')

    def test_stop_replaces_pending_forward(self):
        self.command()
        self.command('s','b'*32)
        self.gateway.send_pending(self.device)
        self.device.write.assert_called_once_with(b's')

    def test_serial_failure_is_uncertain_and_not_retried(self):
        self.command()
        self.device.write.side_effect=OSError('synthetic unplug')
        with self.assertRaises(OSError):
            self.gateway.send_pending(self.device)
        self.gateway.send_pending(self.device)
        self.assertEqual(self.device.write.call_count,1)
        self.assertEqual(self.bus.sent[-1][1]['state'],'uncertain')


if __name__ == '__main__':
    unittest.main()
