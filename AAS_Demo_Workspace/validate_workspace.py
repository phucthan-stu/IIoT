"""Offline migration validation: no API writes, Docker changes or hardware access."""
import ast
import json
from pathlib import Path
from workspace_config import configuration
from make_workspace import build_workspace

ROOT = Path(__file__).resolve().parent

def validate():
    config = configuration()
    for key in ('python','source','compose'):
        if not Path(config[key]).exists(): raise RuntimeError('Missing '+key+': '+config[key])
    workspace = json.loads((ROOT/'AAS-Demo.code-workspace').read_text(encoding='utf-8-sig'))
    if workspace != build_workspace(): raise RuntimeError('Regenerate tasks with make_workspace.py')
    tasks = workspace['tasks']['tasks']
    labels = {task['label'] for task in tasks}
    if len(labels) != len(tasks): raise RuntimeError('Duplicate task labels')
    default = [t for t in tasks if t.get('group',{}).get('isDefault')]
    if len(default)!=1 or any('16 -' in label for label in default[0]['dependsOn']):
        raise RuntimeError('Default task must start simulation only')
    for task in tasks:
        if not set(task.get('dependsOn',[])) <= labels: raise RuntimeError('Unknown task dependency')
    count = 0
    for path in ROOT.rglob('*.py'):
        if any(part in ('__pycache__','runs','evidence','backups','data') for part in path.relative_to(ROOT).parts): continue
        ast.parse(path.read_text(encoding='utf-8-sig'),filename=str(path)); count += 1
    report = {'workspace_tasks':len(tasks),'python_files_parsed':count,'paths':'PASS',
              'default_task':'A/B/C software simulation via MQTT, isolated C AAS and dashboard','hardware_started':False,
              'docker_or_api_accessed':False}
    (ROOT/'static-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__ == '__main__': validate()
