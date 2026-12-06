"""Synthetic OFFLINE tests; no real COM, MQTT, HTTP or motor operations."""
import copy
import json
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
from pathlib import Path

from continuous_c import State, Service, Log, reset_detected
from test_environment import reading


class Sink:
    def event(self,*args):
        pass


def received(state,index=1,now=100,**kwargs):
    message=reading(index=index,now=now,**kwargs)
    message['payload']['bridge_run_id']=state.active
    return message


class Tests(unittest.TestCase):
    def test_web_command_stop_replacement_and_uncertain_no_retry(self):
        from unittest.mock import MagicMock
        service=Service('FAKE_COM',Sink(),control=True)
        service.serial_connected=True
        device=MagicMock();device.write.return_value=1
        service.submit_command('f',request_id='a'*32)
        service.submit_command('s',request_id='b'*32)
        self.assertEqual(service.command_results['a'*32]['state'],'cancelled')
        service.send_pending(device)
        self.assertEqual(service.command_results['b'*32]['state'],'sent')
        service.submit_command('r',request_id='c'*32)
        device.write.side_effect=OSError('synthetic disconnect')
        with self.assertRaises(OSError):
            service.send_pending(device)
        self.assertEqual(service.command_results['c'*32]['state'],'uncertain')
        service.send_pending(device)
        self.assertEqual(device.write.call_count,2)

    def test_control_normalizes_and_stop_replaces_motion(self):
        from unittest.mock import MagicMock
        service=Service('FAKE_COM',Sink(),control=True)
        service.serial_connected=True
        device=MagicMock(); device.write.return_value=1
        self.assertTrue(service.submit_command(' F '))
        self.assertFalse(service.submit_command('R'))
        self.assertTrue(service.submit_command('S'))
        service.send_pending(device)
        device.write.assert_called_once_with(b's')
        for command in ('F','R'):
            self.assertTrue(service.submit_command(command))
            service.send_pending(device)
        self.assertEqual([c.args[0] for c in device.write.call_args_list],[b's',b'f',b'r'])

    def test_control_rejects_invalid_offline_and_readonly(self):
        for enabled, connected in ((False,True),(True,False)):
            service=Service('FAKE_COM',Sink(),control=enabled)
            service.serial_connected=connected
            self.assertFalse(service.submit_command('F'))
        service=Service('FAKE_COM',Sink(),control=True)
        service.serial_connected=True
        self.assertFalse(service.submit_command('forward'))
        self.assertFalse(service.submit_command('FR'))
        service.stop.set()
        self.assertFalse(service.submit_command('S'))

    def test_expired_and_failed_commands_never_replayed(self):
        from unittest.mock import MagicMock
        service=Service('FAKE_COM',Sink(),control=True)
        service.serial_connected=True
        device=MagicMock()
        service.pending_command=('f',0)
        service.send_pending(device)
        device.write.assert_not_called()
        service.submit_command('R')
        device.write.side_effect=OSError('unplug')
        with self.assertRaises(OSError):service.send_pending(device)
        service.send_pending(device)
        self.assertEqual(device.write.call_count,1)

    def test_control_serial_loop_still_publishes_telemetry(self):
        service=Service('FAKE_COM',Sink(),control=True)
        service.ready.set()
        payload=reading()['payload']['telemetry']
        writes=[]
        class Device:
            reads=0
            def __init__(self,*a,**kw):pass
            def __enter__(self):return self
            def __exit__(self,*a):pass
            def reset_input_buffer(self):pass
            def write(self,data):writes.append(data);return len(data)
            def read(self,size):
                self.reads+=1
                if self.reads==1:service.submit_command('F')
                else:service.stop.set()
                return json.dumps(payload).encode()+b'\n'
        from unittest.mock import MagicMock
        service.client=MagicMock()
        service.client.publish.return_value.rc=0
        fake=types.SimpleNamespace(Serial=Device,SerialException=OSError)
        with patch.dict(sys.modules,{'serial':fake}):service.serial_loop()
        self.assertEqual(writes,[b'f'])
        self.assertEqual(service.client.publish.call_count,2)
        self.assertFalse(service.serial_connected)
        self.assertIsNone(service.pending_command)

    def test_preflight_retries_timeout_restores_runtime_timeout(self):
        from unittest.mock import MagicMock
        api=MagicMock(timeout=4,base='http://127.0.0.1:8082')
        api.get.side_effect=[TimeoutError('synthetic timeout'), {'id':'synthetic'}]
        with patch('continuous_c.time.sleep'):
            result=Service('FAKE_COM',Sink()).preflight_get(api,'/test','test')
        self.assertEqual(result,{'id':'synthetic'})
        self.assertEqual(api.get.call_count,2)
        self.assertEqual(api.timeout,4)

    def test_preflight_failure_is_bounded(self):
        from unittest.mock import MagicMock
        api=MagicMock(timeout=4,base='http://127.0.0.1:8082')
        api.get.side_effect=TimeoutError('synthetic timeout')
        with patch('continuous_c.time.sleep'), self.assertRaisesRegex(RuntimeError,'after 3 attempts'):
            Service('FAKE_COM',Sink()).preflight_get(api,'/test','test')
        self.assertEqual(api.get.call_count,3)
        self.assertEqual(api.timeout,4)

    def test_preflight_does_not_retry_http_or_metadata_errors(self):
        from unittest.mock import MagicMock
        for error in (RuntimeError('GET failed 404'), ValueError('metadata differs')):
            api=MagicMock(timeout=4,base='http://127.0.0.1:8082')
            api.get.side_effect=error
            with self.assertRaises(type(error)):
                Service('FAKE_COM',Sink()).preflight_get(api,'/test','test')
            self.assertEqual(api.get.call_count,1)

    def test_silence_and_resume_same_session(self):
        state=State(); state.new_session()
        state.accept(received(state),now=100,mono=0)
        self.assertEqual(state.values('motor',mono=0)['Freshness'],'fresh')
        self.assertEqual(state.values('motor',mono=2.9)['Freshness'],'fresh')
        self.assertEqual(state.values('motor',mono=2.9)['StaleAfterSeconds'],3.0)
        self.assertEqual(state.values('environment',mono=3)['Freshness'],'stale')
        self.assertEqual(state.values('motor',mono=3)['Freshness'],'stale')
        state.accept(received(state,2,103,attempt=2,uptime=5500,read_at=5500),now=103,mono=3)
        self.assertEqual(state.values('motor',mono=3)['Freshness'],'fresh')
        self.assertEqual(state.values('environment',mono=3)['Freshness'],'fresh')

    def test_session_recovery_rejects_previous_session(self):
        state=State(); state.new_session()
        old=received(state)
        state.accept(old,now=100,mono=0)
        state.new_session()
        with self.assertRaises(ValueError):state.accept(old,now=100,mono=0)
        state.accept(received(state,now=101),now=101,mono=1)
        self.assertEqual(state.values('motor',mono=1)['BridgeRunId'],state.active)

    def test_bad_new_session_does_not_erase_last_good_reading(self):
        state=State(); state.new_session()
        state.accept(received(state),now=100,mono=0)
        original=state.values('environment',mono=0)
        state.new_session()
        bad=received(state,now=100); bad['retain']=True
        with self.assertRaises(ValueError):state.accept(bad,now=100,mono=0)
        self.assertEqual(state.values('environment',mono=0),original)

    def test_duplicate_and_delayed_mqtt_rejected(self):
        state=State(); state.new_session()
        m=received(state); state.accept(m,now=100,mono=0)
        with self.assertRaises(ValueError):state.accept(m,now=100,mono=0)
        with self.assertRaises(ValueError):state.accept(received(state,2),now=103,mono=3)

    def test_repeated_dht_not_renewed(self):
        state=State(); state.new_session()
        state.accept(received(state),now=100,mono=0)
        for i in range(1,15):
            state.accept(received(state,i+1,100+i*.5,uptime=2500+i*500),now=100+i*.5,mono=i*.5)
        self.assertEqual(state.values('motor',mono=7)['Freshness'],'fresh')
        self.assertEqual(state.values('environment',mono=7)['Freshness'],'stale')

    def test_dht_error_preserves_good_value(self):
        state=State(); state.new_session()
        state.accept(received(state),now=100,mono=0)
        state.accept(received(state,2,101,attempt=2,valid=False,uptime=3500,read_at=3500),now=101,mono=1)
        values=state.values('environment',mono=1)
        self.assertEqual(values['Freshness'],'error')
        self.assertEqual(values['AmbientTemperatureC'],31.9)

    def test_counter_wrap_is_not_reset(self):
        self.assertFalse(reset_detected({'sequence':2**32-1,'uptime_ms':2**32-1},{'sequence':0,'uptime_ms':0}))
        self.assertTrue(reset_detected({'sequence':500,'uptime_ms':10000},{'sequence':1,'uptime_ms':500}))

    def test_mqtt_disconnect_reconnect_requires_new_suback(self):
        import paho.mqtt.client as mqtt
        from unittest.mock import MagicMock
        service=Service('FAKE_COM',Sink())
        client=MagicMock()
        success=types.SimpleNamespace(is_failure=False)
        with patch.object(mqtt,'Client',return_value=client):
            service.mqtt_start()
        client.on_connect(client,None,None,success,None)
        self.assertFalse(service.ready.is_set())
        client.on_subscribe(client,None,1,[success],None)
        self.assertTrue(service.ready.is_set())
        client.on_disconnect(client,None,None,success,None)
        self.assertFalse(service.ready.is_set())
        client.on_connect(client,None,None,success,None)
        self.assertFalse(service.ready.is_set())
        client.on_subscribe(client,None,2,[success],None)
        self.assertTrue(service.ready.is_set())
        self.assertEqual(client.subscribe.call_count,2)

    def test_serial_reopens_without_write(self):
        service=Service('FAKE_COM',Sink())
        service.ready.set()
        payload=reading()['payload']['telemetry']
        counts={'opens':0,'publish':0}
        class FakeDevice:
            def __init__(self,*args,**kwargs):counts['opens']+=1
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def reset_input_buffer(self):pass
            def read(self,size):
                if counts['opens']==1:raise OSError('synthetic unplug')
                service.stop.set()
                return json.dumps(payload).encode()+b'\n'
            def write(self,*args):raise AssertionError('Serial write forbidden')
        class Publisher:
            def publish(self,*args,**kwargs):
                self.kwargs=kwargs
                counts['publish']+=1
                return types.SimpleNamespace(rc=0)
        service.client=Publisher()
        fake=types.SimpleNamespace(Serial=FakeDevice,SerialException=OSError)
        with patch.dict(sys.modules,{'serial':fake}), patch.object(service.stop,'wait',return_value=False):
            service.serial_loop()
        self.assertEqual(counts['opens'],2)
        self.assertEqual(counts['publish'],1)
        self.assertEqual(service.client.kwargs,{'qos':1,'retain':False})

    def test_writer_retries_http_failure_and_verifies(self):
        import hardware_model
        service=Service('FAKE_COM',Sink())
        service.state.new_session()
        service.state.accept(received(service.state,now=__import__('time').time()))
        class API:
            calls=0
            def request(self,method,path,values):
                self.calls+=1
                if self.calls==1:raise OSError('synthetic HTTP outage')
                self.values=copy.deepcopy(values)
                service.stop.set()
                return 204,None
            def get(self,path):
                model=hardware_model.models()['submodels']
                for p in model['submodelElements']:
                    v=self.values[p['idShort']]
                    p['value']=str(v).lower() if isinstance(v,bool) else str(v)
                service.stop.set()
                return model
        api=API(); service.apis['motor']=api
        with patch.object(service.stop,'wait',return_value=False):service.writer('motor',hardware_model)
        self.assertEqual(api.calls,2)
        service.stop.clear()
        service.verifier('motor',hardware_model)

    def test_blocked_readback_does_not_block_new_patches(self):
        import hardware_model
        import threading
        import time
        service=Service('FAKE_COM',Sink())
        service.state.new_session()
        now=time.time()
        service.state.accept(received(service.state,now=now))
        entered,release,patched_again=threading.Event(),threading.Event(),threading.Event()
        class API:
            calls=0
            def request(self,method,path,values):
                self.calls+=1
                self.values=copy.deepcopy(values)
                if self.calls>=2:patched_again.set()
                return 204,None
            def get(self,path):
                values=copy.deepcopy(self.values)
                entered.set()
                if not release.wait(3):raise TimeoutError('synthetic blocked GET')
                model=hardware_model.models()['submodels']
                for p in model['submodelElements']:
                    v=values[p['idShort']]
                    p['value']=str(v).lower() if isinstance(v,bool) else str(v)
                return model
        api=API(); service.apis['motor']=api
        threads=[threading.Thread(target=service.writer,args=('motor',hardware_model)),
                 threading.Thread(target=service.verifier,args=('motor',hardware_model))]
        try:
            for t in threads:t.start()
            self.assertTrue(entered.wait(2))
            service.state.accept(received(service.state,2,max(time.time(),now+.01),uptime=3000))
            self.assertTrue(patched_again.wait(1),'PATCH must progress before blocked GET is released')
        finally:
            service.stop.set();release.set()
            for t in threads:t.join(4)
        self.assertTrue(all(not t.is_alive() for t in threads))

    def test_unmatched_readback_is_reported_not_verified(self):
        import hardware_model
        from unittest.mock import MagicMock
        log=MagicMock();service=Service('FAKE_COM',log)
        service.history['motor'].append({'Sequence':999})
        api=MagicMock()
        def get(path):
            service.stop.set()
            return hardware_model.models()['submodels']
        api.get.side_effect=get;service.apis['motor']=api
        service.verifier('motor',hardware_model)
        self.assertEqual(log.event.call_args.args[1]['kind'],'readback_error')

    def test_log_rotates_and_memory_queue_bounded(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as folder:
            log=Log(Path(folder)); handler=log.logger.handlers[0]; handler.maxBytes=200
            for i in range(30):log.event('test',{'i':i,'text':'x'*100})
            log.close()
            self.assertEqual(len(list(Path(folder).iterdir())),3)
            self.assertTrue(all(p.stat().st_size < 400 for p in Path(folder).iterdir()))
        self.assertEqual(Service('FAKE_COM',Sink()).incoming.maxsize,32)


if __name__=='__main__':unittest.main(verbosity=2)
