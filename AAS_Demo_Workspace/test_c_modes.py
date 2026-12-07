"""C model/mode isolation tests. Never opens a real COM port."""
import copy
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from c_motor_model import MotorModel, comparison
from c_profiles import PROFILES
import c_sim_models
from c_simulator import SimulatedController, SimulatedGateway
from mqtt_aas_adapter import Samples, Sink
from mqtt_bus import TELEMETRY, TWINS
from mqtt_dashboard import MQTTDashboard
from test_mqtt_pipeline import FakeBus


def sim_message():
    bus=FakeBus()
    gateway=SimulatedGateway(Sink(),bus=bus)
    gateway.emit()
    return bus.sent[-1][1]


class ModelTests(unittest.TestCase):
    def test_forward_finishes_512_steps_then_releases_coils(self):
        model=MotorModel(0)
        model.command('f',0,'a'*32)
        self.assertEqual(model.values(1)['commanded_steps'],250)
        final=model.values(2.048)
        self.assertEqual((final['remaining_steps'],final['controller_state'],final['coils_energized']),(0,'stepping',True))
        final=model.values(2.052)
        self.assertEqual((final['commanded_steps'],final['controller_state'],final['coils_energized']),(512,'idle',False))

    def test_stop_midway_and_reverse_replace_remaining_steps(self):
        model=MotorModel(0)
        model.command('f',0)
        model.command('s',.4)
        self.assertEqual(model.values(1)['commanded_steps'],100)
        model.command('r',1)
        self.assertEqual(model.values(1.4)['direction'],'reverse')
        self.assertEqual(model.values(1.4)['commanded_steps'],200)
        model.command('f',1.4)
        self.assertEqual(model.values(1.4)['remaining_steps'],512)

    def test_counter_wrap_and_comparison_are_not_measured_position(self):
        model=MotorModel(0)
        model.commanded_steps=2**32-2
        model.command('f',0,'a'*32)
        observed=model.values(.012)
        self.assertEqual(observed['commanded_steps'],1)
        result=comparison(model.prediction(.012),dict(observed,sequence=7))
        self.assertEqual(result['steps_delta'],0)
        self.assertTrue(result['reference_only'])
        self.assertEqual(result['status'],'command_reference')

    def test_dht_is_simulated_and_deferred_while_stepping(self):
        source=SimulatedController(0)
        source.motor.command('f',2.4)
        self.assertFalse(source.telemetry(3)['environment']['valid'])
        sample=source.telemetry(4.5)['environment']
        self.assertTrue(sample['valid'])
        self.assertGreaterEqual(sample['temperature_c'],0)
        self.assertLessEqual(sample['humidity_pct'],100)


class IsolationTests(unittest.TestCase):
    def test_simulator_emits_same_schema_with_distinct_identity(self):
        message=sim_message()
        self.assertEqual(message['device'],'C_SIM')
        self.assertEqual(message['mode'],'sim')
        self.assertEqual(message['envelope']['source_kind'],'simulator')
        self.assertEqual(set(message['envelope']['telemetry']),{
            'sequence','uptime_ms','controller_state','direction','commanded_steps',
            'remaining_steps','coils_energized','reason','environment'})
        samples=Samples()
        samples.receive(TELEMETRY['C_SIM'],message)
        self.assertEqual(samples.snapshot('C_SIM')[0]['SourceKind'],'simulator')
        self.assertEqual(samples.snapshot('DHT_SIM')[0]['SensorType'],'DHT11_SIMULATED')
        self.assertIsNone(samples.snapshot('C'))
        self.assertIsNone(samples.snapshot('DHT'))

    def test_simulated_source_cannot_overwrite_hardware_state(self):
        message=sim_message()
        message.update(device='C',mode='serial')
        with self.assertRaises(ValueError):
            Samples().receive(TELEMETRY['C'],message)

    def test_simulation_aas_api_cannot_patch_hardware_submodel(self):
        api=c_sim_models.MOTOR.API(None)
        import hardware_model
        with self.assertRaises(ValueError):
            api.request('PATCH',hardware_model.SM_PATH+'/$value',{})
        self.assertNotEqual(c_sim_models.MOTOR.SUBMODEL_ID,hardware_model.SUBMODEL_ID)
        self.assertEqual(set(c_sim_models.MOTOR.FIELDS),set(hardware_model.FIELDS))

    def test_simulated_commands_do_not_open_serial_or_reach_hardware_topics(self):
        bus=FakeBus()
        with patch('serial.Serial',side_effect=AssertionError('Real Serial must not open')):
            gateway=SimulatedGateway(Sink(),bus=bus)
            gateway.emit()
            data=dict(id='a'*32,command='f',mode='sim',target_session=gateway.state.active,
                      created_at=time.time(),expires_at=time.time()+1)
            gateway.command(PROFILES['sim'].command,data)
            gateway.send_pending(gateway.controller)
            gateway.command(PROFILES['sim'].command,data)
            gateway.send_pending(gateway.controller)
            gateway.emit()
        self.assertEqual(gateway.command_results[data['id']]['state'],'sent')
        self.assertEqual(gateway.predictor.command_id,data['id'])
        self.assertTrue(all(topic.startswith('iiot/v1/motor-c-sim/') for topic,_ in bus.sent))
        self.assertEqual(bus.sent[-1][1]['prediction']['command_id'],data['id'])

    def test_wrong_mode_command_is_rejected_without_applying_motion(self):
        bus=FakeBus()
        gateway=SimulatedGateway(Sink(),bus=bus)
        data=dict(id='a'*32,command='f',mode='serial',target_session=gateway.state.active,
                  created_at=time.time(),expires_at=time.time()+1)
        gateway.command(PROFILES['sim'].command,data)
        gateway.send_pending(gateway.controller)
        self.assertFalse(gateway.controller.motor.running)
        self.assertEqual(gateway.command_results[data['id']]['state'],'rejected')

    def test_dashboard_selects_one_mode_and_commands_only_that_namespace(self):
        with patch('mqtt_dashboard.Bus',FakeBus):
            api=MQTTDashboard(c_mode='sim')
        now=time.time()
        packet=dict(schema_version=1,device='C_SIM',session='b'*32,sequence=1,sampled_at=now,
            fresh_until=now+3,item=dict(key='C_SIM',mode='sim',ok=True,
                values={'BridgeRunId':'c'*32},quality={'state':'fresh','age_seconds':0}))
        api.receive(TWINS['C_SIM'],packet)
        self.assertEqual(api.read('C')['source_key'],'C_SIM')
        api.control(dict(id='a'*32,command='f'))
        self.assertEqual(api.bus.sent[0][0],PROFILES['sim'].command)
        self.assertEqual(api.bus.sent[0][1]['mode'],'sim')
        packet.update(device='C')
        packet['item']=dict(packet['item'],key='C',mode='serial')
        with self.assertRaises(ValueError):
            api.receive(TWINS['C'],packet)

    def test_history_and_exports_do_not_mix_simulation_with_physical_samples(self):
        sys.path.insert(0,str(Path(__file__).resolve().parent/'dashboard'))
        from history_store import HistoryStore
        from server import LiveDashboard
        with tempfile.TemporaryDirectory() as folder:
            store=HistoryStore(Path(folder)/'history.db')
            for mode in ('serial','sim'):
                source='DHT_SIM' if mode=='sim' else 'DHT'
                snap={'read_at':'2026-12-08T00:00:00+00:00','items':{'DHT':{
                    'ok':True,'source_key':source,'mode':mode,'quality':{'state':'fresh'},
                    'values':{'AmbientTemperatureC':26,'RelativeHumidityPct':60}}}}
                store.append(dict(observed_at=snap['read_at'],source_mode=mode),snap)
            self.assertEqual(len(store.device_rows('DHT')),1)
            self.assertEqual(len(store.device_rows('DHT_SIM')),1)
            with patch('mqtt_dashboard.Bus',FakeBus):
                live=LiveDashboard(MQTTDashboard('sim'),store)
            self.assertEqual(live.history_rows()[0]['source_mode'],'sim')
            self.assertEqual(live.device_rows('DHT')[0]['device'],'DHT_SIM')
            store.close()


if __name__=='__main__':
    unittest.main()
