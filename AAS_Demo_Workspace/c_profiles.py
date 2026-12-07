"""Explicit C source identities. Simulation never publishes to the hardware namespace."""
from dataclasses import dataclass


@dataclass(frozen=True)
class CProfile:
    mode: str
    motor: str
    environment: str
    source_kind: str
    sensor_type: str
    topic_root: str

    @property
    def telemetry(self):
        return self.topic_root + '/telemetry'

    @property
    def command(self):
        return self.topic_root + '/command'

    @property
    def result(self):
        return self.topic_root + '/command-result'


PROFILES = {
    'serial': CProfile('serial','C','DHT','esp32_serial','DHT11','iiot/v1/motor-c'),
    'sim': CProfile('sim','C_SIM','DHT_SIM','simulator','DHT11_SIMULATED','iiot/v1/motor-c-sim'),
}


def profile(mode):
    if mode not in PROFILES:
        raise ValueError('C mode must be sim or serial')
    return PROFILES[mode]
