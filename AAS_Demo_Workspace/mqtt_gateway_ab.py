"""Read the existing Modbus/OPC UA sources and publish normalized MQTT samples."""
import asyncio
from pathlib import Path
import sys
import time
import uuid

from workspace_config import configuration
sys.path.insert(0, configuration()['source'])
import aas_sync
from mqtt_bus import Bus, TELEMETRY


async def worker(key, bus):
    session, sequence = uuid.uuid4().hex, 0
    while True:
        began = time.monotonic()
        try:
            raw = (await asyncio.to_thread(aas_sync.read_motor_a) if key == 'A'
                   else await asyncio.wait_for(aas_sync.read_motor_b(), 5))
            values = aas_sync.normalize(raw, 'modbus' if key == 'A' else 'opcua')
            sequence += 1
            message = dict(schema_version=1, device=key, session=session, sequence=sequence,
                           sampled_at=time.time(), values=values)
            if bus.publish(TELEMETRY[key], message):
                print(key + ' MQTT published seq=' + str(sequence), flush=True)
        except Exception as exc:
            print(key + ' source error: ' + str(exc), flush=True)
        await asyncio.sleep(max(.05, 1 - (time.monotonic() - began)))


async def run(bus):
    await asyncio.gather(worker('A', bus), worker('B', bus))


def main():
    bus = Bus('gateway_ab')
    try:
        bus.start()
        asyncio.run(run(bus))
    except KeyboardInterrupt:
        pass
    finally:
        bus.close()


if __name__ == '__main__':
    main()
