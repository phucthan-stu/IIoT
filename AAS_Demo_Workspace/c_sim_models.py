"""Same C property schema, separate simulation asset/shell/submodel identities."""
import base64
import copy
import json
import math
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0,str(Path(__file__).resolve().parent/'motor_c'))
import hardware_model
import environment_model
from freshness import timestamp

SHELL_ID='urn:university:aas-demo:shell:motor-c-stepper-simulation'
ASSET_ID='urn:university:aas-demo:asset:motor-c-stepper-simulation'


def path_for(collection,identifier):
    return '/'+collection+'/'+base64.urlsafe_b64encode(identifier.encode()).decode().rstrip('=')


class SimulationModel:
    def __init__(self,environment=False):
        self.template=environment_model if environment else hardware_model
        self.environment=environment
        self.FIELDS=copy.deepcopy(self.template.FIELDS)
        name='SensorType' if environment else 'SourceKind'
        kind,_,_=self.FIELDS[name]
        self.FIELDS[name]=(kind,'DHT11_SIMULATED' if environment else 'simulator',
                          'Software simulation; not a physical sensor/controller observation.')
        self.STALE_SECONDS=self.template.STALE_SECONDS
        self.SHELL_ID=SHELL_ID
        self.SUBMODEL_ID='urn:university:aas-demo:submodel:motor-c-stepper:'+(
            'simulated-environment-telemetry' if environment else 'simulated-telemetry')
        self.SM_PATH=path_for('submodels',self.SUBMODEL_ID)
        self.SHELL_PATH=path_for('shells',SHELL_ID)

    def submodel(self):
        model=copy.deepcopy(self.template.models()['submodels'])
        model['id']=self.SUBMODEL_ID
        for prop in model['submodelElements']:
            kind,initial,description=self.FIELDS[prop['idShort']]
            prop.update(value=str(initial).lower() if type(initial) is bool else str(initial),
                        description=[{'language':'en','text':description}])
        return model

    def verify_metadata(self,model):
        expected=self.submodel()
        if any(model.get(k)!=expected[k] for k in ('id','idShort','modelType')):
            raise ValueError('Simulation submodel identity mismatch')
        props=model['submodelElements']
        if len(props)!=len(self.FIELDS) or {p['idShort'] for p in props}!=set(self.FIELDS):
            raise ValueError('Simulation property set mismatch')
        for actual in props:
            wanted=next(p for p in expected['submodelElements'] if p['idShort']==actual['idShort'])
            if any(actual.get(k)!=wanted[k] for k in ('modelType','valueType','description')):
                raise ValueError('Simulation property metadata mismatch')

    def values_for(self,state):
        values=self.template.values_for(state)
        values['SensorType' if self.environment else 'SourceKind']='DHT11_SIMULATED' if self.environment else 'simulator'
        return values

    def verify_values(self,model,expected):
        self.verify_metadata(model)
        observed={p['idShort']:p['value'] for p in model['submodelElements']}
        for key,wanted in expected.items():
            actual,kind=observed[key],self.FIELDS[key][0]
            if kind=='xs:dateTime':
                matches=abs(timestamp(actual)-timestamp(wanted))<=.000001
            elif kind=='xs:double':
                matches=math.isfinite(float(actual)) and math.isclose(float(actual),wanted,rel_tol=0,abs_tol=1e-9)
            elif kind=='xs:boolean':
                matches=str(actual).lower()==str(wanted).lower()
            else:
                matches=str(actual)==str(wanted)
            if not matches:
                raise ValueError('Simulation readback mismatch: '+key)
        return observed

    def API(self,evidence,base='http://127.0.0.1:8082'):
        return ScopedAPI(self,evidence,base)


MOTOR=SimulationModel()
ENVIRONMENT=SimulationModel(True)


def shell():
    return dict(modelType='AssetAdministrationShell',id=SHELL_ID,idShort='MotorCSimulationAAS',
        assetInformation=dict(assetKind='Instance',globalAssetId=ASSET_ID),
        submodels=[{'type':'ModelReference','keys':[{'type':'Submodel','value':m.SUBMODEL_ID}]}
                   for m in (MOTOR,ENVIRONMENT)])


class ScopedAPI:
    def __init__(self,model,evidence,base):
        url=urllib.parse.urlsplit(base)
        if (url.scheme!='http' or url.hostname!='127.0.0.1' or url.path or url.query
                or url.fragment or url.username or url.password):
            raise ValueError('Simulation AAS needs an explicit loopback HTTP origin')
        self.model,self.evidence,self.base=model,evidence,base
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),hardware_model.NoRedirect())

    def request(self,method,path,payload=None):
        resources={'/submodels':self.model.submodel(),'/shells':shell()}
        if method=='POST' and (path not in resources or payload!=resources[path]):
            raise ValueError('Simulation POST scope mismatch')
        if method=='PATCH' and (path!=self.model.SM_PATH+'/$value' or set(payload)!=set(self.model.FIELDS)):
            raise ValueError('Simulation PATCH scope mismatch')
        if method=='GET' and path not in (self.model.SM_PATH,self.model.SHELL_PATH):
            raise ValueError('Simulation GET scope mismatch')
        if method not in ('POST','PATCH','GET'):
            raise ValueError('Unsupported simulation AAS method')
        request=urllib.request.Request(self.base+path,method=method,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={'Content-Type':'application/json'})
        try:
            response=self.opener.open(request,timeout=4)
        except urllib.error.HTTPError as exc:
            response=exc
        with response:
            raw=response.read().decode('utf-8')
            try: body=json.loads(raw) if raw else None
            except ValueError: body=raw
            return response.status,body

    def get(self,path):
        code,body=self.request('GET',path)
        if code!=200:
            raise RuntimeError('Simulation AAS GET HTTP '+str(code))
        return body


def bootstrap(base='http://127.0.0.1:8082'):
    resources=[(m,m.SM_PATH,'/submodels',m.submodel()) for m in (MOTOR,ENVIRONMENT)]
    resources.append((MOTOR,MOTOR.SHELL_PATH,'/shells',shell()))
    def verify(model,collection,body):
        if collection=='/submodels': model.verify_metadata(body)
        elif any(body.get(k)!=value for k,value in shell().items()):
            raise ValueError('Simulation shell metadata mismatch')
    missing=[]
    # Validate all existing metadata before creating any missing resource.
    for model,path,collection,expected in resources:
        api=model.API(None,base)
        code,body=api.request('GET',path)
        if code==200: verify(model,collection,body)
        elif code==404: missing.append((model,path,collection,expected))
        else: raise RuntimeError('Simulation preflight HTTP '+str(code))
    for model,path,collection,expected in missing:
        api=model.API(None,base)
        code,_=api.request('POST',collection,expected)
        if code not in (200,201,409):
            raise RuntimeError('Simulation bootstrap HTTP '+str(code))
        verify(model,collection,api.get(path))
    print('C simulation AAS models ready; hardware IDs unchanged.',flush=True)
