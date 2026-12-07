"""Virtual ESP32 controller and DHT11; no Serial port is opened."""
import json
import math
from pathlib import Path
import time

from c_motor_model import MotorModel
from mqtt_gateway_c import Gateway
from continuous_c import Log
from serial_mqtt_check import envelope
from serial_logger import utc_now


class SimulatedController:
    def __init__(self,now=None):
        self.started=time.monotonic() if now is None else now
        self.motor=MotorModel(self.started)
        self.sequence=0
        self.attempt=0
        self.read_at=0
        self.last_attempt=self.started
        self.temperature=None
        self.humidity=None

    def write(self,data):
        # Same single-byte command interface as the physical gateway's Serial writer.
        command=data.decode('ascii')
        self.motor.command(command,time.monotonic())
        return len(data)

    def telemetry(self,now=None):
        now=time.monotonic() if now is None else now
        values=self.motor.values(now)
        uptime=int(max(0,now-self.started)*1000)%2**32
        if not self.motor.running and now-self.last_attempt>=2.5:
            self.attempt=(self.attempt+1)%2**32
            self.last_attempt=now
            self.read_at=uptime
            self.temperature=round(26+2*math.sin((now-self.started)/60),1)
            self.humidity=round(60+5*math.sin((now-self.started)/90),1)
        self.sequence=(self.sequence+1)%2**32
        return dict(values,sequence=self.sequence,uptime_ms=uptime,environment=dict(
            attempt=self.attempt,valid=self.temperature is not None,read_uptime_ms=self.read_at,
            temperature_c=self.temperature,humidity_pct=self.humidity))


class SimulatedGateway(Gateway):
    def __init__(self,log,control=True,bus=None):
        super().__init__('SIMULATED',log,control,bus,mode='sim')
        self.command_target='C simulation'
        self.controller=SimulatedController()
        self.index=0
        self.state.new_session()
        self.serial_connected=True  # Shared command gate means the simulated endpoint is available.

    def emit(self):
        raw=self.controller.telemetry()
        self.index+=1
        body=envelope(raw,utc_now(),self.state.active,self.index)
        body['source_kind']='simulator'
        return self.telemetry(self.profile.telemetry,json.dumps(body))

    def run(self):
        self.bus.start()
        last_report=0
        print('C SIMULATION: no COM port, motor or physical sensor is accessed.',flush=True)
        try:
            while not self.stop.wait(.002):
                self.send_pending(self.controller)
                self.controller.motor.advance(time.monotonic())
                if self.ready.is_set() and time.monotonic()-last_report>=.5:
                    self.emit()
                    last_report=time.monotonic()
        except KeyboardInterrupt:
            pass
        finally:
            self.stop.set()
            self.serial_connected=False
            self.bus.close()


def run(control=True):
    import demo
    lock=demo.Lock('c-simulator')
    log=Log(Path(__file__).resolve().parent/'motor_c'/'runtime_continuous')
    try:
        SimulatedGateway(log,control).run()
    finally:
        log.close()
        lock.close()
