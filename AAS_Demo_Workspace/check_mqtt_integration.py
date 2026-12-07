"""Opt-in live test on dedicated MQTT/BaSyx ports. C uses a fake Serial writer."""
import argparse
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import uuid
import socket

ROOT = Path(__file__).resolve().parent


def wait(label, predicate, seconds=45):
    until = time.monotonic()+seconds
    last = None
    while time.monotonic()<until:
        try:
            if predicate():
                print('PASS: '+label,flush=True)
                return
        except Exception as exc:
            last = exc
        time.sleep(.2)
    raise RuntimeError(label+' timed out: '+str(last))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='Create/start isolated test containers')
    args = parser.parse_args()
    if not args.run:
        parser.print_help()
        return
    # Set origins before importing the A/B HTTP transport or MQTT client.
    os.environ.update(AAS_BASE_URL='http://127.0.0.1:18082', AAS_SECURITY_MODE='local', IIOT_MQTT_PORT='1886')
    from workspace_config import configuration
    sys.path.insert(0,configuration()['source'])
    sys.path.insert(0,str(ROOT/'motor_c'))
    import aas_bootstrap
    import requests
    import hardware_model, environment_model
    from mqtt_aas_adapter import Adapter, Sink
    from mqtt_bus import Bus, TELEMETRY, TWINS
    from mqtt_dashboard import MQTTDashboard
    from mqtt_gateway_c import Gateway
    from c_simulator import SimulatedGateway
    import c_sim_models
    from serial_mqtt_check import envelope
    from serial_logger import utc_now
    from prepare_mqtt import prepare
    from demo import docker_executable, Job
    # demo configures the normal local origin on import; fence all test HTTP again.
    os.environ.update(AAS_BASE_URL='http://127.0.0.1:18082', IIOT_MQTT_PORT='1886')

    prepare()
    command=[docker_executable(),'compose','-p','iiot-mqtt-validation','-f',
             str(ROOT.parent/'simulation'/'compose.yaml'),'-f',str(ROOT.parent/'simulation'/'compose.test.yaml')]
    gateway_process = None
    gateway_job = None
    adapter = None
    api = None
    c_bus = None
    adapter_thread = None
    c_thread = None
    stop_c = threading.Event()
    sim_api = None
    sim_gateway = None
    sim_thread = None
    owned_sources=[]
    session = requests.Session()
    session.trust_env = False
    def start_child(target):
        job=Job()
        process=subprocess.Popen([sys.executable,'-B',str(ROOT/'demo.py'),'_child','validation',str(target)],
            stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        job.assign(process)
        process.stdin.write(b'GO\n')
        process.stdin.close()
        return process,job
    def start_gateway():
        return start_child(ROOT/'mqtt_gateway_ab.py')
    try:
        subprocess.run(command+['up','-d'],check=True,timeout=240)
        wait('isolated BaSyx healthy',lambda:session.get('http://127.0.0.1:18082/health',timeout=2).json().get('status')=='UP',90)
        import paho.mqtt.client as mqtt
        connected=threading.Event()
        refusal=[]
        anonymous=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,protocol=mqtt.MQTTv5)
        anonymous.on_connect=lambda c,u,f,r,p:(refusal.append(r.is_failure),connected.set())
        try:
            anonymous.connect('127.0.0.1',1886)
            anonymous.loop_start()
            assert connected.wait(5) and refusal==[True], 'Anonymous CONNACK was not an explicit refusal'
            print('PASS: broker explicitly refuses anonymous clients',flush=True)
        finally:
            anonymous.disconnect()
            anonymous.loop_stop()
        credentials=json.loads((ROOT.parent/'simulation'/'.mqtt'/'clients.json').read_text())
        granted=threading.Event()
        published=threading.Event()
        denial=[]
        restricted=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,protocol=mqtt.MQTTv5)
        restricted.username_pw_set('gateway_ab',credentials['gateway_ab'])
        restricted.on_connect=lambda c,u,f,r,p:granted.set() if not r.is_failure else None
        restricted.on_publish=lambda c,u,mid,r,p:(denial.append(r.is_failure),published.set())
        try:
            restricted.connect('127.0.0.1',1886)
            restricted.loop_start()
            assert granted.wait(5),'Gateway auth failed'
            restricted.publish('iiot/v1/motor-c/command','{}',qos=1,retain=False)
            assert published.wait(5) and denial==[True], 'No explicit MQTT5 PUBACK refusal for out-of-ACL publish'
            print('PASS: A/B account explicitly denied command publish by broker ACL',flush=True)
        finally:
            restricted.disconnect()
            restricted.loop_stop()
        aas_bootstrap.main()
        hardware_model.bootstrap(hardware_model.API(Sink(),base='http://127.0.0.1:18082'))
        environment_model.bootstrap(environment_model.API(Sink(),base='http://127.0.0.1:18082'))
        c_sim_models.bootstrap('http://127.0.0.1:18082')
        adapter=Adapter()
        adapter_thread=threading.Thread(target=adapter.run,daemon=True)
        adapter_thread.start()
        api=MQTTDashboard()
        api.start()
        for port,name in ((15020,'motor_a_modbus.py'),(4840,'motor_b_opcua.py')):
            with socket.socket() as probe:
                probe.settimeout(.3)
                listening=probe.connect_ex(('127.0.0.1',port))==0
            if not listening:
                owned_sources.append(start_child(Path(configuration()['source'])/name))
        # Existing A/B protocol servers may be used read-only; no source is stopped by this test.
        gateway_process,gateway_job=start_gateway()
        def items():
            return api.evaluate({key:api.read(key) for key in TWINS})['items']
        wait('A and B via real protocols -> MQTT -> BaSyx HTTP -> dashboard MQTT',
             lambda:all(items()[key]['ok'] and items()[key]['quality']['state']=='fresh' for key in ('A','B')))
        wait('initial MQTT samples',lambda:api.read('A')['values'].get('Sequence',0)>=2)
        identifier=base64.urlsafe_b64encode(b'urn:university:aas-demo:submodel:motor-a:operational').decode().rstrip('=')
        model=session.get('http://127.0.0.1:18082/submodels/'+identifier,timeout=3).json()
        assert len(model['submodelElements'])==4
        print('PASS: real BaSyx contains normalized A properties',flush=True)

        # Simulated C telemetry and Serial writes only. No serial.Serial is constructed.
        writes=[]
        fake_serial=type('FakeSerial',(),{'write':lambda self, data:(writes.append(data) or len(data))})()
        c_bus=Bus('gateway_c',('iiot/v1/motor-c/command',))
        gateway=Gateway('FAKE_COM',Sink(),True,c_bus)
        c_bus.receive=gateway.command
        gateway.serial_connected=True
        source_session=gateway.state.new_session()
        c_bus.start()
        def c_source():
            sequence=0
            while not stop_c.wait(.25):
                sequence+=1
                raw=dict(sequence=sequence,uptime_ms=sequence*500,controller_state='idle',direction='none',
                    commanded_steps=0,remaining_steps=0,coils_energized=False,reason='boot',
                    environment=dict(attempt=sequence,valid=True,read_uptime_ms=sequence*500,temperature_c=26.,humidity_pct=60.))
                body=envelope(raw,utc_now(),source_session,sequence)
                c_bus.publish(TELEMETRY['C'],dict(schema_version=1,device='C',session=source_session,
                    sequence=sequence,sampled_at=time.time(),envelope=body))
                gateway.send_pending(fake_serial)
        c_thread=threading.Thread(target=c_source,daemon=True)
        c_thread.start()
        wait('C and DHT synthetic telemetry -> real MQTT/AAS -> dashboard',
             lambda:all(items()[key]['ok'] and items()[key]['quality']['state']=='fresh' for key in ('C','DHT')))
        request=dict(id=uuid.uuid4().hex,command='f')
        api.control(request)
        wait('MQTT command/result with fake Serial',lambda:api.control(request,True)['state']=='sent')
        api.control(request)
        time.sleep(.3)
        assert writes==[b'f'],writes
        print('PASS: duplicate command did not repeat Serial write',flush=True)
        sim_gateway=SimulatedGateway(Sink(),control=True)
        sim_thread=threading.Thread(target=sim_gateway.run,daemon=True)
        sim_thread.start()
        sim_api=MQTTDashboard('sim')
        sim_api.start()
        def sim_items():
            return sim_api.evaluate({key:sim_api.read(key) for key in ('A','B','C','DHT')})['items']
        wait('C simulation and virtual DHT use separate AAS/MQTT identities',
             lambda:all(sim_items()[key]['ok'] and sim_items()[key]['quality']['state']=='fresh' for key in ('C','DHT')))
        assert sim_api.read('C')['values']['SourceKind']=='simulator'
        assert api.read('C')['values']['SourceKind']=='esp32_serial'
        assert sim_api.read('C')['submodel_id']!=api.read('C')['submodel_id']
        forward=dict(id=uuid.uuid4().hex,command='f')
        sim_api.control(forward)
        wait('simulated F command accepted',lambda:sim_api.control(forward,True)['state']=='sent')
        wait('predicted/observed comparison is correlated with simulated command',
             lambda:(sim_api.read('C').get('comparison') or {}).get('command_id')==forward['id'])
        wait('virtual C completes 512 issued steps',lambda:sim_api.read('C')['values'].get('CommandedSteps')==512
             and sim_api.read('C')['values'].get('ControllerState')=='idle',15)
        reverse=dict(id=uuid.uuid4().hex,command='r')
        sim_api.control(reverse)
        wait('simulated reverse command accepted',lambda:sim_api.control(reverse,True)['state']=='sent')
        wait('virtual C reports reverse stepping',lambda:sim_api.read('C')['values'].get('Direction')=='reverse'
             and sim_api.read('C')['values'].get('ControllerState')=='stepping')
        stop=dict(id=uuid.uuid4().hex,command='s')
        sim_api.control(stop)
        wait('simulated stop command accepted',lambda:sim_api.control(stop,True)['state']=='sent')
        wait('virtual C stops mid-command',lambda:sim_api.read('C')['values'].get('Reason')=='stop_command'
             and sim_api.read('C')['values'].get('RemainingSteps')==0)
        before=sim_gateway.controller.motor.commanded_steps
        sim_api.control(forward)
        time.sleep(.3)
        assert sim_gateway.controller.motor.commanded_steps==before
        assert writes==[b'f'],'Simulation command reached physical fake Serial'
        print('PASS: mode isolation, F/R/S, comparison and command deduplication; no COM opened',flush=True)
        gateway_job.close()
        gateway_process.wait(timeout=10)
        gateway_process=None
        gateway_job=None
        wait('A/B go stale when their gateway stops',lambda:all(items()[k]['quality']['state']=='stale' for k in ('A','B')),15)
        assert items()['C']['quality']['state']=='fresh'
        gateway_process,gateway_job=start_gateway()
        wait('new A/B gateway sessions recover without restarting adapter',lambda:all(items()[k]['quality']['state']=='fresh' for k in ('A','B')))
        # A subscriber does not retain a green state after the broker disappears.
        subprocess.run(command+['stop','mqtt'],check=True,timeout=30)
        wait('broker loss marks dashboard data stale',lambda:items()['C']['quality']['state']=='stale',15)
        subprocess.run(command+['start','mqtt'],check=True,timeout=30)
        wait('broker reconnect restores fresh A/B/C',lambda:all(items()[k]['quality']['state']=='fresh' for k in ('A','B','C')),45)
        print('LIVE MQTT INTEGRATION PASS. Existing demo sources/dashboard and production AAS were not changed.',flush=True)
    finally:
        if sim_gateway:sim_gateway.stop.set()
        if sim_thread:sim_thread.join(5)
        if sim_api:sim_api.close()
        stop_c.set()
        if c_thread:c_thread.join(5)
        if gateway_process:
            gateway_job.close()
            gateway_process.wait(timeout=10)
        if adapter:
            adapter.stop.set()
        if adapter_thread:adapter_thread.join(35)
        if api:api.close()
        if c_bus:c_bus.close()
        for process,job in owned_sources:
            job.close()
            process.wait(timeout=10)
        session.close()
        # Stop only this test project. Keep its volumes for inspection/re-runs.
        subprocess.run(command+['stop'],timeout=60,check=False)


if __name__=='__main__':
    main()
