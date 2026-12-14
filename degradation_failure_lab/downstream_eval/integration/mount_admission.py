"""Host-mount admission; legacy callers retain the original logs-only allowlist."""
from pathlib import Path
import json
import shlex

SKILLS_TARGET = '/harbor/skills'


def validate_mounts(mounts, allowed, readonly_skill=None):
    seen_skill = 0
    for mount in mounts:
        destination = mount['Destination']
        if readonly_skill is not None and destination == SKILLS_TARGET:
            seen_skill += 1
            if (mount.get('Type') != 'bind' or mount.get('RW') is not False
                    or mount.get('Source') != str(Path(readonly_skill).resolve())
                    or mount.get('Propagation') not in ('rprivate', 'private')):
                raise RuntimeError('P1 readonly Skill mount differs from admitted source/permissions')
        elif destination not in allowed or str(allowed[destination].resolve()) != mount['Source']:
            raise RuntimeError('P1 agent has an unexpected host mount')
    if readonly_skill is not None and seen_skill != 1:
        raise RuntimeError('P1 requires exactly one readonly Skill mount')


async def verify_readonly_filesystem(environment, files):
    # O_WRONLY alone does not truncate/write: even a failed policy check leaves bytes intact.
    probe = """import errno,json,os,pathlib
root=pathlib.Path('/harbor/skills')
denials={}
for rel in sorted(%s):
    try:
        fd=os.open(str(root/rel),os.O_WRONLY)
    except OSError as e:
        denials[rel]=e.errno
    else:
        os.close(fd)
        denials[rel]=None
print(json.dumps({'readonly_filesystem':bool(os.statvfs(root).f_flag & os.ST_RDONLY),'write_open_errno':denials}))
""" % repr(list(files))
    result = await environment.exec('python -B -c ' + shlex.quote(probe), timeout_sec=10)
    if result.return_code or result.stderr:
        raise RuntimeError('P1 readonly Skill probe failed')
    report = json.loads(result.stdout)
    if (report.get('readonly_filesystem') is not True
            or report.get('write_open_errno') != {name:30 for name in files}):
        raise RuntimeError('P1 Skill filesystem does not reject writes with EROFS')
    return dict(report, status='PASS', content_mutations=0)
