"""Prepare/check are offline. Authorization and launch require separate explicit actions."""
import argparse
import json
from pathlib import Path

from .contract import (prepare, validate_plan, require_authorized, authorize, initialize_ledger,
                       output_path, record_acceptance, LAUNCH_BLOCKERS)
from downstream_eval.integration.request_budget import BudgetStop

ROOT=Path(__file__).resolve().parents[3]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['prepare','check','record-acceptance','authorize','init-ledger','run'])
    parser.add_argument('--experiment',required=True)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--approval-evidence',type=Path)
    parser.add_argument('--approve',action='store_true')
    parser.add_argument('--evidence',type=Path)
    args=parser.parse_args()
    output=output_path(ROOT,args.experiment)
    try:
        if args.phase=='prepare':
            if not args.source: parser.error('prepare requires --source containing A_OriginalSkill/B_CorrectedSkill')
            result=prepare(ROOT,args.source,args.experiment)
        elif args.phase=='check':
            p=validate_plan(ROOT,output)
            result={'status':'PASS_STATIC_ONLY','authorization':'NOT_AUTHORIZED',
                    'model_calls':0,'authorization_id':p['authorization_id'],
                    'launch_status':'BLOCKED_PROTOCOL_GAPS' if LAUNCH_BLOCKERS else 'AWAITING_AUTHORIZATION',
                    'launch_blockers':LAUNCH_BLOCKERS}
            if (output/'authorization.json').exists():
                require_authorized(ROOT,output); result['authorization']='AUTHORIZED'
        elif args.phase=='record-acceptance':
            if not args.evidence: parser.error('record-acceptance requires --evidence')
            result=record_acceptance(ROOT,output,args.evidence)
        elif args.phase=='authorize':
            if not args.approve or not args.approval_evidence:
                parser.error('authorize requires explicit --approve and exact --approval-evidence')
            result=authorize(ROOT,output,args.approval_evidence)
        elif args.phase=='init-ledger':
            result=initialize_ledger(ROOT,output)
        else:
            from .runtime import run
            result=run(ROOT,output)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (BudgetStop,FileExistsError) as error:
        print(json.dumps({'status':'BLOCKED','reason':str(error),'execution_status':'BLOCKED_OR_STOPPED'},ensure_ascii=False))
        return 2
    return 0


if __name__=='__main__':
    raise SystemExit(main())
