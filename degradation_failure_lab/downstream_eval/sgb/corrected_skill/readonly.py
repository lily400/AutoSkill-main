"""Declarative read-only installation, with native upload deliberately empty."""
from pathlib import Path
from degradation_lab.io import read
from downstream_eval.integration.mount_admission import SKILLS_TARGET


def overlay(stage):
    stage = Path(stage)
    if stage.is_symlink() or not stage.is_dir():
        raise ValueError('Readonly Skill source must be an existing concrete directory')
    return {'services':{'main':{'volumes':[{
        'type':'bind', 'source':str(stage.resolve()), 'target':SKILLS_TARGET,
        'read_only':True, 'bind':{'propagation':'rprivate','create_host_path':False}
    }]}}}


def configure(raw, stage, overlay_path):
    if read(overlay_path) != overlay(stage):
        raise ValueError('Readonly Skill overlay differs from frozen installation')
    # Empty native upload avoids Harbor empty_dirs/upload_dir writing to a RO mount.
    # The normal lifecycle, discovery, setup, run and teardown are unchanged.
    raw['agent']['skills'] = []
    raw['agent']['kwargs']['skills_dir'] = SKILLS_TARGET
    raw['environment']['extra_docker_compose'].append(str(overlay_path))
    return raw
