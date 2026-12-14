"""Private process entry: call the existing Oracle unchanged, tagging owned containers."""
import argparse
import json
from pathlib import Path
import re
from types import SimpleNamespace
from unittest.mock import patch


def tag_executor(executor, token):
    if re.fullmatch('[0-9a-f]{32}',token) is None:
        raise ValueError('Invalid scoring worker token')
    original = executor.call
    def call(args,*a,**kw):
        if args[0] == 'create':
            args = [args[0],'--label','correctedskill.scoring='+token,*args[1:]]
        return original(args,*a,**kw)
    executor.call = call
    return executor


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('root','task','candidate','sha256','output','token'):
        parser.add_argument('--'+name,required=True)
    args=parser.parse_args()
    # Import the native scorer only in this Linux child, never during offline preparation.
    from degradation_lab.io import read,sha256
    from downstream_eval.sgb.task_adapters.audited import fla,json_task
    root,output=Path(args.root),Path(args.output)
    if sha256(args.candidate)!=args.sha256:
        raise ValueError('Export hash changed before scoring')
    adapter=json_task.for_task(root,read(root/'configs/tasks/sgb'/(args.task+'.json')))
    factory=fla.docker_executor
    def tagged(*a,**kw):
        return tag_executor(factory(*a,**kw),args.token)
    trial=SimpleNamespace(_scrapy041_export=(Path(args.candidate),args.sha256))
    with patch.object(fla,'docker_executor',tagged):
        result=adapter.grade_export(trial,output)
    with (output/'worker_result.json').open('x',encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
