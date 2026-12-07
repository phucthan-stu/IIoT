"""MQTT snapshot cache and non-retrying C command client for the web server."""
import copy
import threading
import time
import math

from mqtt_bus import Bus, TWINS, COMMAND, RESULT, OrderedSamples, valid_id
from c_profiles import profile


class MQTTDashboard:
    base = 'MQTT 127.0.0.1:1885 / AAS verified'

    def __init__(self,c_mode='serial'):
        self.profile=profile(c_mode)
        self.lock = threading.RLock()
        self.order = OrderedSamples()
        self.items = {}
        self.envelopes = {}
        self.commands = {}
        self.selected_keys=('A','B',self.profile.motor,self.profile.environment)
        self.bus = Bus('dashboard', (*(TWINS[key] for key in self.selected_keys), self.profile.result), self.receive)

    def source_key(self,key):
        return {'C':self.profile.motor,'DHT':self.profile.environment}.get(key,key)

    def receive(self, topic, message):
        with self.lock:
            if topic == self.profile.result:
                request_id = message.get('id')
                # Ignore unsolicited results, including results from another server run.
                if request_id in self.commands and message.get('state') in (
                    'queued','sent','rejected','expired','cancelled','uncertain'):
                    pending = self.commands[request_id]
                    if (message.get('target_session') == pending['target_session']
                            and message.get('mode',self.profile.mode)==self.profile.mode):
                        if pending['state'] in ('queued','unknown') or message['state'] != 'queued':
                            pending.update(state=message['state'])
                return
            key = next((key for key, value in TWINS.items() if value == topic), None)
            if key not in self.selected_keys:
                raise ValueError('Snapshot is outside the selected C mode')
            item = message['item']
            if not isinstance(item,dict) or key is None or message.get('device') != key or item.get('key') != key:
                raise ValueError('Snapshot topic/key mismatch')
            if not isinstance(item.get('values'), dict) or type(item.get('ok')) is not bool:
                raise ValueError('Invalid snapshot')
            if key in (self.profile.motor,self.profile.environment):
                if item.get('mode', 'serial')!=self.profile.mode:
                    raise ValueError('Snapshot source mode mismatch')
            deadline = message['fresh_until']
            if type(deadline) not in (int, float) or not math.isfinite(deadline):
                raise ValueError('Invalid snapshot freshness')
            self.order.accept(key, message)
            self.items[key] = copy.deepcopy(item)
            self.items[key]['mqtt_heartbeat'] = message['sampled_at']
            self.items[key]['mqtt_deadline'] = deadline
            self.envelopes[key] = copy.deepcopy(message)

    def read(self, key):
        with self.lock:
            source=self.source_key(key)
            item=copy.deepcopy(self.items.get(source, dict(key=key, ok=False, values={},
                quality={'state':'unavailable','age_seconds':None}, error='Waiting for verified MQTT snapshot')))
            item.update(key=key,source_key=source)
            if key in ('C','DHT'):
                item['mode']=self.profile.mode
            return item

    def evaluate(self, items):
        from datetime import datetime, timezone
        now = time.time()
        with self.lock:
            for key, item in items.items():
                message = self.envelopes.get(self.source_key(key))
                if not message or not item['ok']:
                    continue
                heartbeat = item.get('mqtt_heartbeat', message['sampled_at'])
                try:
                    source_stamp=datetime.fromisoformat(item['read_at']).timestamp()
                    item['quality']['age_seconds']=round(max(0,now-source_stamp),3)
                except (KeyError,TypeError,ValueError):
                    item['quality']['age_seconds']=None
                if not self.bus.ready.is_set() or now - heartbeat >= 3:
                    item['quality']['state']='stale'
                elif now >= item.get('mqtt_deadline',message['fresh_until']) and item['quality']['state'] != 'waiting':
                    item['quality']['state'] = 'stale'
                item['transport'] = 'mqtt'
            if items['C']['quality']['state'] == 'stale' and items['DHT']['ok']:
                items['DHT']['quality']['state'] = 'stale'
        return dict(read_at=datetime.now(timezone.utc).isoformat(), base_url=self.base, items=items,c_mode=self.profile.mode)

    def control(self, data, status=False):
        request_id = data['id']
        if not valid_id(request_id):
            raise ValueError('Invalid command ID')
        with self.lock:
            if request_id in self.commands:
                pending=self.commands[request_id]
                if pending['state']=='queued' and time.time()>pending['expires_at']+1:
                    pending['state']='unknown'
                return dict(self.commands[request_id])
            if status:
                return dict(id=request_id, state='unknown',mode=self.profile.mode)
            command = data.get('command')
            if command not in ('f','r','s'):
                raise ValueError('Invalid command')
            current = self.evaluate({key:self.read(key) for key in TWINS})['items']['C']
            session = current['values'].get('BridgeRunId')
            if current['quality']['state'] != 'fresh' or not valid_id(session):
                return dict(id=request_id, state='rejected',mode=self.profile.mode, detail='No fresh C session in selected mode')
            # No command is stored by the broker; TTL/session fencing also rejects retransmissions after restart.
            message = dict(id=request_id, command=command, target_session=session,mode=self.profile.mode,
                           created_at=time.time(), expires_at=time.time()+1)
            self.commands[request_id] = dict(message, state='queued')
            if not self.bus.publish(self.profile.command, message):
                self.commands[request_id]['state'] = 'rejected'
            if len(self.commands) > 200:
                del self.commands[next(iter(self.commands))]
            return dict(self.commands[request_id])

    def start(self):
        self.bus.start()

    def close(self):
        self.bus.close()
