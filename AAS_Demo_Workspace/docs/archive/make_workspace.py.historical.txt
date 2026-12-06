"""Regenerate workspace paths after explicitly editing project.json."""
import json
from pathlib import Path
R=Path(__file__).resolve().parent
c=json.loads((R/'project.json').read_text(encoding='utf-8'))
items=[('01 - Kiem tra moi truong','check'),('02 - Khoi dong BaSyx hien co','basyx'),('03 - Simulator A - Modbus','a'),('04 - Simulator B - OPC UA','b'),('05 - Sync - ghi hai Submodel Duong','sync'),('06 - Mo AAS Viewer','viewer'),('07 - Kiem thu phuc hoi - luot MOI','recovery'),('08 - Dung tien trinh demo cua project','stop')]
tasks=[]
for label,action in items:
    tasks.append({'label':label,'type':'process','command':c['python'],'args':['-B','${workspaceFolder:Dieu khien demo}/demo.py',action], 'options':{'cwd':'${workspaceFolder:Dieu khien demo}','env':{'PYTHONDONTWRITEBYTECODE':'1','PYTHONUNBUFFERED':'1','PYTHONPATH':''}},'presentation':{'reveal':'always','panel':'dedicated','clear':False,'showReuseMessage':True},'runOptions':{'instanceLimit':1},'problemMatcher':[]})
workspace={'folders':[{'name':'Dieu khien demo','path':'.'},{'name':'Ma Duong - ban goc','path':c['source']},{'name':'BaSyx - cau hinh hien co','path':c['basyx']},{'name':'Bang chung da nghiem thu','path':c['evidence']}], 'settings':{'python.defaultInterpreterPath':c['python'],'files.autoSave':'off','task.allowAutomaticTasks':'off','files.readonlyInclude':{c['source']+'/**':True,c['basyx']+'/**':True,c['evidence']+'/**':True},'files.exclude':{'**/__pycache__':True},'search.exclude':{'**/state/**':True}},'tasks':{'version':'2.0.0','tasks':tasks}}
workspace['tasks']['tasks'].append({
    'label': '09 - Motor C - Kiem tra MQTT local',
    'type': 'process',
    'command': c['python'],
    'args': ['-B', '${workspaceFolder:Dieu khien demo}/motor_c/mqtt_local_check.py'],
    'options': {'cwd': '${workspaceFolder:Dieu khien demo}',
                'env': {'PYTHONPATH': '', 'PYTHONUNBUFFERED': '1'}},
    'presentation': {'reveal': 'always', 'panel': 'dedicated', 'clear': False},
    'runOptions': {'instanceLimit': 1},
    'problemMatcher': []
})
for label, mode in [('10 - Motor C - Receiver va freshness', 'receiver'),
                    ('11 - Motor C - Simulator MQTT', 'simulator'),
                    ('12 - Motor C - Dung rieng C', 'stop')]:
    workspace['tasks']['tasks'].append({
        'label': label, 'type': 'process', 'command': c['python'],
        'args': ['-B', '${workspaceFolder:Dieu khien demo}/motor_c/run_c.py', mode],
        'options': {'cwd': '${workspaceFolder:Dieu khien demo}',
                    'env': {'PYTHONPATH': '', 'PYTHONUNBUFFERED': '1'}},
        'presentation': {'reveal': 'always', 'panel': 'dedicated', 'clear': False},
        'runOptions': {'instanceLimit': 1}, 'problemMatcher': []
    })
for label, arguments in [
    ('13 - Motor C - Kiem tra va tao mo hinh BaSyx', ['${workspaceFolder:Dieu khien demo}/motor_c/basyx_c.py']),
    ('14 - Motor C - Adapter MQTT sang BaSyx', ['${workspaceFolder:Dieu khien demo}/motor_c/run_c.py', 'adapter'])
]:
    workspace['tasks']['tasks'].append({
        'label': label, 'type': 'process', 'command': c['python'],
        'args': ['-B', *arguments],
        'options': {'cwd': '${workspaceFolder:Dieu khien demo}', 'env': {'PYTHONPATH': '', 'PYTHONUNBUFFERED': '1'}},
        'presentation': {'reveal': 'always', 'panel': 'dedicated', 'clear': False},
        'runOptions': {'instanceLimit': 1}, 'problemMatcher': []
    })
(R/'AAS-Demo.code-workspace').write_text(json.dumps(workspace,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Workspace generated. No service started.')
