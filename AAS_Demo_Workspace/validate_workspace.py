"""Offline structural checks: no simulator, API writes, or Docker mutations."""
import ast,csv,hashlib,json,tempfile
from pathlib import Path
import demo
R=Path(__file__).resolve().parent
w=json.loads((R/'AAS-Demo.code-workspace').read_text(encoding='utf-8'))
assert len(w['tasks']['tasks'])==14
assert len({t['label'] for t in w['tasks']['tasks']})==14
for folder in w['folders']:assert (R/folder['path']).is_dir()
for task in w['tasks']['tasks']:
    assert Path(task['command']).is_file()
    assert task['presentation']['panel']=='dedicated'
    assert task['runOptions'].get('runOn') is None
for f in R.glob('*.py'):ast.parse(f.read_text(encoding='utf-8'))
demo.paths()
# Render recovery copies in temporary QA directory, parse only; never execute.
original=demo.ROOT
with tempfile.TemporaryDirectory(prefix='qa-static-',dir=R) as tmp:
    assert Path(tmp).resolve().is_relative_to(R.resolve())
    demo.ROOT=Path(tmp)
    try:
        dest=demo.prepare_recovery()
        for f in dest.glob('*.py'):ast.parse(f.read_text(encoding='utf-8'))
        assert str(Path(demo.C['evidence'])/'sync-duong-2026-11-17/source-hashes.json') in (dest/'controller.py').read_text().replace('\\\\','\\')
    finally:demo.ROOT=original
# Compare original accepted evidence with the immutable handoff manifest.
package=R.parent/'Ban_giao_Duong_Kiem_thu_tich_hop_2026-11-17'
entries=json.loads((package/'RAW_COPY_INTEGRITY.json').read_text(encoding='utf-8'))
for entry in entries:
    rel=Path(entry['path']);f=Path(demo.C['evidence'])/Path(*rel.parts[1:])
    assert hashlib.sha256(f.read_bytes()).hexdigest()==entry['source_sha256']
report={'workspace_tasks':14,'referenced_folders_exist':True,'python_syntax':'PASS','original_source_hashes':'PASS','historical_evidence_files_unchanged':len(entries),'recovery_copy_syntax':'PASS','automatic_start':False,'demo_services_launched_by_this_validation':False}
(R/'static-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
