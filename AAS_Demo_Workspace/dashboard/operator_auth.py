"""Local operator login. Anonymous users retain read-only viewer access."""
import getpass
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import threading
import time


def account_path():
    return Path(os.environ['LOCALAPPDATA'])/'IIoT_AAS_Demo'/'operator.json'


class OperatorAuth:
    def __init__(self, path=None):
        self.path=Path(path) if path else account_path()
        self.lock=threading.Lock()
        self.sessions={}
        self.failures=[]

    def login(self, password):
        with self.lock:
            now=time.monotonic()
            self.failures=[x for x in self.failures if now-x<60]
            if len(self.failures)>=5:
                raise ValueError('Too many attempts; wait 60 seconds')
            self.failures.append(now)
            if not self.path.exists():
                return None
            data=json.loads(self.path.read_text(encoding='utf-8'))
            derived=hashlib.scrypt(password.encode(),salt=bytes.fromhex(data['salt']),n=16384,r=8,p=1).hex()
            if not hmac.compare_digest(derived,data['hash']):
                return None
            self.sessions={k:v for k,v in self.sessions.items() if v>now}
            if len(self.sessions)>=20:
                self.sessions.clear()
            token=secrets.token_urlsafe(32)
            self.sessions[token]=now+3600
            self.failures=[]
            return token

    def valid(self, token):
        with self.lock:
            return self.sessions.get(token,0)>time.monotonic()

    def logout(self, token):
        with self.lock:
            self.sessions.pop(token,None)


if __name__=='__main__':
    password=getpass.getpass('New dashboard operator password (16+ characters): ')
    if len(password)<16 or password!=getpass.getpass('Repeat password: '):
        raise SystemExit('Password too short or mismatch; nothing saved.')
    salt=secrets.token_bytes(16)
    record={'salt':salt.hex(),'hash':hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1).hex()}
    path=account_path()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(record),encoding='utf-8')
    print('Operator password hash saved outside source tree. Restart dashboard to revoke old sessions.')
