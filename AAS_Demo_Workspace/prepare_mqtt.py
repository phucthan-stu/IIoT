"""Create local broker credentials once, without printing any passwords."""
import json
from pathlib import Path
import secrets

FOLDER = Path(__file__).resolve().parent.parent / 'simulation' / '.mqtt'
ROLES = ('gateway_ab', 'gateway_c', 'aas_adapter', 'dashboard')


def prepare():
    FOLDER.mkdir(parents=True, exist_ok=True)
    clients = FOLDER / 'clients.json'
    users = FOLDER / 'users'
    if clients.exists() or users.exists():
        if not clients.is_file() or not users.is_file():
            raise RuntimeError('Incomplete local MQTT credentials; restore both clients.json and users')
        data = json.loads(clients.read_text(encoding='utf-8'))
        expected = ''.join(role + ':' + data[role] + '\n' for role in ROLES)
        if users.read_text(encoding='utf-8') != expected:
            raise RuntimeError('Local MQTT credential files differ; restore the matching pair')
        return
    data = {role: secrets.token_urlsafe(32) for role in ROLES}
    clients.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    users.write_text(''.join(role + ':' + data[role] + '\n' for role in ROLES), encoding='utf-8')


if __name__ == '__main__':
    prepare()
    print('Local MQTT credentials ready in simulation/.mqtt (ignored by Git).')
