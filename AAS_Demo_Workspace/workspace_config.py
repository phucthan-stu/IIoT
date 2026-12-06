"""Resolve portable workspace paths; project.json is an optional local override."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def configuration():
    values = {
        'python': '../.venv/Scripts/python.exe',
        'source': '../01_ABC_2026-11-22/01_AB_Duong/04_Ma_nguon_Duong',
        'compose': '../simulation/compose.yaml',
    }
    path = ROOT / 'project.json'
    if path.exists():
        supplied = json.loads(path.read_text(encoding='utf-8-sig'))
        if not isinstance(supplied, dict) or set(supplied) - set(values):
            raise ValueError('project.json supports only python, source and compose; see project.example.json')
        values.update(supplied)
    for key, value in values.items():
        if not isinstance(value, str) or not value:
            raise ValueError('Invalid workspace path: ' + key)
        values[key] = str((ROOT / value).resolve())
    # Compatibility for C launchers that import demo.C. No borrowed environment.
    values['borrow'] = str(Path(values['python']).parent.parent / 'Lib' / 'site-packages')
    return values
