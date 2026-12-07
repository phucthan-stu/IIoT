"""Five section-7 presentation cases, with explicit model/project evidence boundaries."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import uuid

from security_policy_lab import run_case,positive_control

ROOT=Path(__file__).resolve().parent


def run(scope='all',cases=range(1,6)):
    results=[]
    for number in cases:
        if scope in ('all','model'):
            results.append(run_case(number))
        if scope in ('all','project'):
            from security_project_checks import run_case as project_case
            results.append(project_case(number))
    return dict(generated_utc=datetime.now(timezone.utc).isoformat(),
        source=dict(document='AAS_Bao_cao_Windows_Bao_mat.docx',section='7.4: five educational scenarios'),
        scope='Offline only. No broker traffic, BaSyx writes, COM access or production credential changes.',
        production_security_complete=False,cases=results,
        model_positive_control=positive_control() if scope in ('all','model') else None)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case',choices=('all','1','2','3','4','5'),default='all')
    parser.add_argument('--scope',choices=('all','model','project'),default='all')
    args=parser.parse_args()
    cases=range(1,6) if args.case=='all' else (int(args.case),)
    print('SECURITY DEMO | OFFLINE ONLY | No network, AAS or motor operations.',flush=True)
    report=run(args.scope,cases)
    for item in report['cases']:
        print(f"CASE {item['case']} [{item['scope']}] {item['status']} | {item['name']}")
        detail={key:item[key] for key in ('unprotected','protected','evidence') if key in item}
        print('  '+json.dumps(detail,ensure_ascii=True))
    folder=ROOT/'state'/'security-demo'
    folder.mkdir(parents=True,exist_ok=True)
    output=folder/('report-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:6]+'.json')
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Positive model write/read: '+('PASS' if report['model_positive_control'] else 'not selected'))
    print('Verified expected outcomes; LIMITATION_CONFIRMED means a known production gap, not a security pass.')
    print('Report: '+str(output))


if __name__=='__main__':
    main()
