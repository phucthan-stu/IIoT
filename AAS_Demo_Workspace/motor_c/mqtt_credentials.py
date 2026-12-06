"""Local credentials outside the source tree; never print the password."""
import getpass
import json
import os
from pathlib import Path


def credential_path():
    return Path(os.environ['LOCALAPPDATA']) / 'IIoT_AAS_Demo' / 'mqtt.json'


def configure(client):
    path = credential_path()
    if not path.exists():
        return False  # Existing anonymous local demo until migration.
    data = json.loads(path.read_text(encoding='utf-8'))
    if (not isinstance(data, dict) or data.get('username') != 'motorc_live'
            or not isinstance(data.get('password'), str) or not data['password']):
        raise ValueError('Invalid local MQTT credential file; run mqtt_credentials.py')
    client.username_pw_set(data['username'], data['password'])
    return True


if __name__ == '__main__':
    password = getpass.getpass('MQTT password for motorc_live: ')
    if len(password) < 16 or any(c in password for c in '\r\n\x00'):
        raise SystemExit('Use at least 16 characters, without line breaks.')
    if password != getpass.getpass('Repeat password: '):
        raise SystemExit('Passwords do not match; nothing saved.')
    path = credential_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'username':'motorc_live', 'password':password}), encoding='utf-8')
    print('Local credentials saved outside the source tree. Broker unchanged.')
