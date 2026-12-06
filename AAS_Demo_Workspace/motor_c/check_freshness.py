"""Bounded MQTT tests for stage 2; no BaSyx requests or writes."""
import json
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from freshness import FreshnessTracker, utc_now
from mqtt_local_check import Probe
from telemetry import Receiver, make_sample

ROOT = Path(__file__).resolve().parent

def main():
    run_id = uuid.uuid4().hex[:8]
    output = ROOT/'evidence'/('freshness-'+time.strftime('%Y%m%d-%H%M%S')+'-'+run_id)
    output.mkdir(parents=True)
    topic = 'university/aas-demo/motor-c-stepper/v1/freshness-test/'+run_id
    receiver = Receiver(topic, output/'checkpoint.json')
    publisher = Probe('freshness-test')
    late = None
    records = []
    checks = []
    blocked_sink = None
    result = {'passed': False, 'basyx_accessed': False, 'slow_http_tested': False}

    def receive(kind):
        event = receiver.events.get(timeout=8)
        records.append(event)
        assert event['kind'] == kind, event
        return event

    def record(name, **details):
        checks.append({'check': name, 'passed': True, **details})
        print('PASS:', name, details, flush=True)

    try:
        publisher.start()
        receiver.start()
        session, started = str(uuid.uuid4()), utc_now()
        intervals = []
        previous = None
        for sequence in range(1, 5):
            sample = make_sample(session, started, sequence)
            publisher.publish(topic, sample)
            event = receive('accepted')
            assert event['state']['sample'] == sample
            if previous is not None:
                intervals.append(event['mono']-previous)
            previous = event['mono']
            if sequence < 4:
                time.sleep(1)
        record('known_payload_and_actual_period', intervals_s=intervals)
        assert all(.9 <= gap <= 1.5 for gap in intervals), intervals
        last = receiver.tracker.snapshot()
        invalid = [
            ('duplicate', dict(sample)),
            ('out_of_order', dict(sample, sequence=3, sampled_at=utc_now())),
            ('expired', dict(sample, sequence=5, sampled_at=(datetime.now(timezone.utc)-timedelta(days=1)).isoformat(), session_started_at=(datetime.now(timezone.utc)-timedelta(days=2)).isoformat()))]
        for name, payload in invalid:
            publisher.publish(topic, payload)
            event = receive('rejected')
            assert receiver.tracker.snapshot()['last_received_at'] == last['last_received_at']
            record(name+'_does_not_renew', reason=event['reason'])
        # Represents a blocked downstream I/O worker, not a real HTTP test.
        sink_started = threading.Event()
        def slow_sink():
            sink_started.set()
            time.sleep(7)
        blocked_sink = threading.Thread(target=slow_sink)
        blocked_sink.start()
        assert sink_started.wait(1)
        stale = receive('stale')
        elapsed = stale['mono'] - last['last_received_mono']
        assert 5 <= elapsed <= 5.3, elapsed
        assert blocked_sink.is_alive()
        assert stale['state']['last_received_at'] == last['last_received_at']
        record('stale_5s_with_blocked_downstream_worker', elapsed_s=elapsed)

        receiver.tracker.save()
        reloaded = FreshnessTracker(output/'checkpoint.json')
        assert reloaded.snapshot()['freshness'] == 'stale'
        accepted, reason = reloaded.accept(sample)
        assert not accepted and reloaded.snapshot()['last_received_at'] == last['last_received_at']
        record('checkpoint_read_does_not_renew', reason=reason)

        new_session, new_started = str(uuid.uuid4()), utc_now()
        for sequence in range(1, 4):
            current = make_sample(new_session, new_started, sequence)
            publisher.publish(topic, current)
            receive('accepted')
            time.sleep(.1)
        record('source_restart_new_session_three_samples')
        publisher.publish(topic, dict(sample, sequence=99, sampled_at=utc_now()))
        event = receive('rejected')
        assert event['reason'] == 'retired_session'
        record('retired_session_rejected')

        replay_topic = topic+'/retained'
        old = dict(sample, sampled_at=(datetime.now(timezone.utc)-timedelta(days=1)).isoformat())
        publisher.publish(replay_topic, old, retain=True)
        late = Receiver(replay_topic)
        late.start()
        replay = late.events.get(timeout=8)
        records.append(replay)
        assert replay['kind'] == 'rejected' and replay['reason'] == 'retained_replay'
        assert late.tracker.snapshot()['last_received_at'] is None
        record('old_retained_replay_not_a_new_sample')
        late.close()
        late = None
        publisher.publish(replay_topic, None, retain=True)
        result['passed'] = True
    except Exception as error:
        result['error'] = repr(error)
        raise
    finally:
        if late:
            late.close()
        receiver.close()
        if publisher.client.is_connected():
            publisher.publish(topic+'/retained', None, retain=True)
        publisher.close()
        if blocked_sink:
            blocked_sink.join(timeout=8)
        result['checks'] = checks
        (output/'events.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
        (output/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        print('EVIDENCE:',output,flush=True)

if __name__ == '__main__':
    main()
