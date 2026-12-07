"""One-time approved local broker migration, with stopped-volume backups."""
import hashlib
import json
import shutil
import socket
import subprocess
import tarfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IMAGE = 'sha256:75d6662dee52c947dc9dd9c29f1d8d7ffef78ddaf38001caa09755681e8bbc98'
OLD_ID = '4d411216215ffe11a6984e8cd59b69714fbc70b087877d3a9b538d8b466a8164'
NAME = 'motorc_mqtt-broker-1'
STAMP = datetime.now().strftime('%Y%m%d-%H%M%S')
OUT = ROOT / 'backups' / ('broker-' + STAMP)

def docker(*args):
    result = subprocess.run(['docker', *args], capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout

def inspect(name):
    return json.loads(docker('inspect', name))[0]

def safe_container(c):
    return { 'name': c['Name'], 'id': c['Id'], 'image': c['Image'],
             'mounts': c['Mounts'], 'ports': c['HostConfig']['PortBindings'],
             'status': c['State']['Status'] }

def basyx_snapshot():
    return [safe_container(inspect(n)) for n in
            ('postgres_db', 'basyx_configuration', 'aas-environment', 'aas-web-ui')]

def save(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')

def main():
    old = inspect(NAME)
    assert old['Id'] == OLD_ID and old['Image'] == IMAGE
    assert not old['State']['Running'], 'Old broker must be stopped before backup'
    volumes = [m for m in old['Mounts'] if m['Type'] == 'volume']
    volume_names = {m['Name'] for m in volumes}
    for cid in docker('ps', '-q').split():
        running = inspect(cid)
        assert not any(m.get('Name') in volume_names for m in running['Mounts']), 'Volume is in use'
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        probe.bind(('127.0.0.1', 1883))
    image = json.loads(docker('image', 'inspect', IMAGE))[0]
    assert image['Id'] == IMAGE
    OUT.mkdir(parents=True)
    # Backups include password hashes. Restrict this folder to the current user.
    user = subprocess.check_output(['whoami'], text=True).strip()
    subprocess.run(['icacls', str(OUT), '/inheritance:r', '/grant:r', user + ':(OI)(CI)F'], check=True, capture_output=True)
    before = basyx_snapshot()
    save('basyx-before.json', before)
    save('old-container.json', safe_container(old))
    save('image.json', {'id': image['Id'], 'digests': image['RepoDigests']})
    original = Path(r'E:\IIoT_AAS_Demo\MotorC_MQTT')
    for filename in ('compose.yaml', 'mosquitto.conf'):
        shutil.copy2(original / filename, OUT / filename)
    archives = []
    for mount in volumes:
        archive = OUT / (mount['Destination'].strip('/').replace('/', '-') + '.tar')
        command = ['docker', 'run', '--rm', '--pull=never', '--network=none', '--read-only',
                   '--entrypoint', 'tar', '--mount',
                   f"type=volume,src={mount['Name']},dst=/source,readonly", IMAGE,
                   '-cf', '-', '-C', '/source', '.']
        with archive.open('wb') as output:
            result = subprocess.run(command, stdout=output, stderr=subprocess.PIPE, timeout=90)
        assert result.returncode == 0, result.stderr.decode(errors='replace')
        with tarfile.open(archive) as tf:
            members = tf.getmembers()
            for member in members:
                if member.isfile():
                    data = tf.extractfile(member).read()
                    assert len(data) == member.size
        archives.append({'volume': mount['Name'], 'destination': mount['Destination'],
                         'archive': archive.name, 'bytes': archive.stat().st_size,
                         'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
                         'members': len(members)})
    save('volume-backups.json', archives)
    config = ROOT / 'mosquitto.local.conf'
    assert not config.exists(), 'Review existing local config before provisioning again'
    config.write_text('persistence false\nlistener 1883\nallow_anonymous true\n', encoding='utf-8')
    backup_name = NAME + '-backup-' + STAMP
    # Backup and preconditions have completed before changing any broker identity.
    docker('rename', NAME, backup_name)
    save('migration.json', {'status': 'OLD_RENAMED', 'backup_container': backup_name,
                            'active_name': NAME, 'image': IMAGE, 'utc': datetime.now(timezone.utc).isoformat()})
    args = ['create', '--pull=never', '--name', NAME, '--restart=no',
            '--network', 'motorc_mqtt_default', '-p', '127.0.0.1:1883:1883',
            '--label', 'iiot.workspace=motor-c-local',
            '--mount', f'type=bind,src={config},dst=/mosquitto/config/mosquitto.conf,readonly']
    for mount in volumes:
        spec = f"type=volume,src={mount['Name']},dst={mount['Destination']}"
        if not mount['RW']:
            spec += ',readonly'
        args.extend(['--mount', spec])
    args.append(IMAGE)
    new_id = docker(*args).strip()
    docker('start', NAME)
    current = inspect(NAME)
    assert current['Image'] == IMAGE and current['State']['Running']
    assert not inspect(backup_name)['State']['Running']
    after = basyx_snapshot()
    save('basyx-after.json', after)
    # Runtime statuses may change during Docker startup; identities and mounts must not.
    stable = lambda rows: [{k: v for k, v in r.items() if k != 'status'} for r in rows]
    assert stable(before) == stable(after)
    save('new-container.json', safe_container(current))
    save('migration.json', {'status': 'STARTED', 'backup_container': backup_name,
                            'active_name': NAME, 'new_id': new_id, 'image': IMAGE,
                            'basyx_identity_image_mounts_ports_unchanged': True,
                            'utc': datetime.now(timezone.utc).isoformat()})
    print(json.dumps({'backup': str(OUT), 'old_stopped_name': backup_name,
                      'new_id': new_id, 'mqtt': '127.0.0.1:1883'}, indent=2))

if __name__ == '__main__':
    main()
