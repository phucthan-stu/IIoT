"""Generate portable VS Code tasks; does not start any services."""
import json
import os
from pathlib import Path
from workspace_config import configuration

ROOT = Path(__file__).resolve().parent
FOLDER = '${workspaceFolder:Dieu khien demo}'
try:
    PYTHON = FOLDER + '/' + os.path.relpath(configuration()['python'], ROOT).replace('\\', '/')
except ValueError:
    PYTHON = configuration()['python']
INFRA = '15 - Chuan bi Docker BaSyx'

def task(label, arguments, infra=False, command=PYTHON):
    result = {'label': label, 'type': 'process', 'command': command, 'args': arguments,
              'options': {'cwd': FOLDER, 'env': {'PYTHONDONTWRITEBYTECODE':'1', 'PYTHONUNBUFFERED':'1', 'PYTHONPATH':''}},
              'presentation': {'reveal':'always', 'panel':'dedicated', 'clear':False},
              'runOptions': {'instanceLimit':1}, 'problemMatcher':[]}
    if infra: result['dependsOn'] = [INFRA]
    return result

def build_workspace():
    tasks = []
    for label, action, infra in [
        ('01 - Kiem tra moi truong','check',False),
        ('02 - Khoi dong BaSyx mo phong','basyx',False),
        ('03 - Simulator A - Modbus','a',True),
        ('04 - Simulator B - OPC UA','b',True),
        ('05 - Gateway A B - MQTT','gateway',True),
        ('07 - MQTT sang AAS','adapter',True),
        ('06 - Mo dashboard','viewer',False),
        ('08 - Dung mo phong MQTT','stop',False),
        ('17 - Dashboard A B C','dashboard',True),
        ('18 - Chuan bi mo hinh C that','models-c',False),
    ]:
        tasks.append(task(label,['-B',FOLDER+'/demo.py',action],infra))
    tasks.append(task(INFRA,['-NoProfile','-ExecutionPolicy','Bypass','-File',FOLDER+'/start_infra.ps1'],command='powershell.exe'))
    # Optional C tasks require separately prepared MQTT/models/hardware.
    for label, args in [
        ('09 - Motor C - Kiem tra MQTT local',['mqtt_local_check.py']),
        ('10 - Motor C - Receiver',['run_c.py','receiver']),
        ('11 - Motor C - Simulator MQTT',['run_c.py','simulator']),
        ('12 - Motor C - Dung rieng C',['run_c.py','stop']),
        ('13 - Motor C - Tao mo hinh mo phong',['basyx_c.py']),
        ('14 - Motor C - Adapter MQTT',['run_c.py','adapter']),
    ]:
        tasks.append(task(label,['-B',FOLDER+'/motor_c/'+args[0],*args[1:]]))
    tasks.append(task('16 - Gateway C that - MQTT COM3',['-B',FOLDER+'/mqtt_gateway_c.py','--port','COM3','--control']))
    tasks.append({'label':'00 - Bat dau mo phong A B - MQTT',
                  'dependsOn':['03 - Simulator A - Modbus','04 - Simulator B - OPC UA','05 - Gateway A B - MQTT','07 - MQTT sang AAS','17 - Dashboard A B C'],
                  'dependsOrder':'parallel','problemMatcher':[], 'group':{'kind':'build','isDefault':True}})
    return {'folders':[{'name':'Dieu khien demo','path':'.'}],
            'settings':{'python.defaultInterpreterPath':PYTHON,'task.allowAutomaticTasks':'off',
                        'files.exclude':{'**/__pycache__':True},'search.exclude':{'**/state/**':True,'**/runs/**':True}},
            'tasks':{'version':'2.0.0','tasks':tasks}}

if __name__ == '__main__':
    (ROOT/'AAS-Demo.code-workspace').write_text(json.dumps(build_workspace(),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Portable workspace generated. No service started.')
