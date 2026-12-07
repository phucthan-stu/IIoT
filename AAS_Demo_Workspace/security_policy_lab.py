"""Section 7 educational policy model. No sockets, BaSyx writes or real credentials.

Based on the user's AAS_Bao_cao_Windows_Bao_mat.docx, section 7.4, and its
bao_mat/security_lab.py. Numeric status codes here belong to this model only.
"""
import copy
import hashlib
import hmac
import json
import secrets

NAMES = {
    1: 'Unauthenticated write',
    2: 'Viewer attempts a write',
    3: 'Telemetry changed after HMAC',
    4: 'Replay of an older sample',
    5: 'Request limit (bounded model)',
}


def require(condition,message):
    # Demo verification must also run under python -O.
    if not condition:
        raise RuntimeError(message)


class PolicyModel:
    def __init__(self,protected):
        self.protected=protected
        self.temperature=69.5
        self.key=secrets.token_bytes(32)
        self.tokens={role:secrets.token_hex(16) for role in ('viewer','sync','other')}
        self.sequences={}
        self.counts={}

    def signature(self,body):
        raw=json.dumps(body,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        return hmac.new(self.key,raw,hashlib.sha256).hexdigest()

    def packet(self,sequence=1,temperature=25.,stamp=100):
        body=dict(device='MotorA',seq=sequence,timestamp=stamp,temperature=temperature)
        return body,self.signature(body)

    def request(self,token,body,mac,now=100,method='PATCH'):
        if self.protected:
            role=next((role for role,value in self.tokens.items() if value==token),None)
            if role is None:
                return 401,'UNAUTHENTICATED'
            if method!='GET' and role!='sync':
                return 403,'FORBIDDEN'
            bucket=(token,int(now//10))
            self.counts[bucket]=self.counts.get(bucket,0)+1
            if self.counts[bucket]>5:
                return 429,'RATE_LIMITED'
        if method=='GET':
            return 200,self.temperature
        if self.protected:
            if not hmac.compare_digest(self.signature(body),mac):
                return 400,'INTEGRITY_REJECTED'
            if abs(now-body['timestamp'])>5 or body['seq']<=self.sequences.get(body['device'],0):
                return 409,'REPLAY_OR_STALE'
            self.sequences[body['device']]=body['seq']
        self.temperature=body['temperature']
        return 204,'ACCEPTED'


def experiment(number,protected):
    model=PolicyModel(protected)
    body,mac=model.packet()
    before=model.temperature
    if number==1:
        response=model.request(None,body,mac)
    elif number==2:
        response=model.request(model.tokens['viewer'],body,mac)
    elif number==3:
        body,mac=model.packet(temperature=95.)
        body=copy.deepcopy(body)
        body['temperature']=25.
        response=model.request(model.tokens['sync'],body,mac)
    elif number==4:
        model.request(model.tokens['sync'],body,mac)
        hot,hot_mac=model.packet(sequence=2,temperature=95.)
        model.request(model.tokens['sync'],hot,hot_mac)
        before=model.temperature
        response=model.request(model.tokens['sync'],body,mac)
    elif number==5:
        responses=[model.request(model.tokens['viewer'],body,mac,method='GET') for _ in range(12)]
        return dict(requests=12,accepted=sum(code==200 for code,_ in responses),
            rejected=sum(code==429 for code,_ in responses),
            other_client=model.request(model.tokens['other'],body,mac,method='GET')[0],
            next_window=model.request(model.tokens['viewer'],body,mac,now=110,method='GET')[0])
    else:
        raise ValueError('Case must be 1..5')
    return dict(code=response[0],reason=response[1],before=before,after=model.temperature)


def run_case(number):
    before,after=experiment(number,False),experiment(number,True)
    if number<5:
        require(before['code']==204 and before['after']==25.,'Unprotected demonstration differs')
        require(after['code']=={1:401,2:403,3:400,4:409}[number],'Protected code differs')
        require(after['after']==(95. if number==4 else 69.5),'Protected value was altered')
    else:
        require(before['accepted']==12 and before['rejected']==0,'Unprotected count differs')
        require(after==dict(requests=12,accepted=5,rejected=7,other_client=200,next_window=200),
                'Limiter or legitimate-client/window recovery differs')
    return dict(case=number,name=NAMES[number],scope='MODEL_OFFLINE',status='PASS',
                unprotected=before,protected=after)


def positive_control():
    model=PolicyModel(True)
    body,mac=model.packet(temperature=72.)
    require(model.request(model.tokens['sync'],body,mac)[0]==204,'Valid sync write failed')
    require(model.request(model.tokens['viewer'],body,mac,method='GET')==(200,72.),'Valid viewer read failed')
    return dict(write=204,read=200,temperature=72.,status='PASS')
