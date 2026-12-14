"""Synthetic-only upstream path portability checks; no real generation or registration."""
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

LAB = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LAB), str(LAB / 'src')]
from degradation_lab.artifacts import inspect_run
from degradation_lab.io import read, write, sha256
from degradation_lab.runner import ExperimentRunner
from test_framework import fixture_catalog, fixture_artifacts


class ArtifactUpstreamPaths(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='b1-artifact-path-', dir=r'D:\ASdoc' if os.name=='nt' else None)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.upstream = self.root / 'invented-upstream'
        for name in ('AutoSkill4Doc/pipeline.py','autoskill/__init__.py'):
            path = self.upstream / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('# INVENTED ZERO-MODEL FIXTURE ONLY\n', encoding='utf-8')
        for target in ('socket.socket.connect','socket.socket.connect_ex','socket.create_connection',
                       'socket.getaddrinfo','urllib.request.urlopen','subprocess.Popen'):
            guard=patch(target, side_effect=AssertionError('No model/network/subprocess'))
            guard.start();self.addCleanup(guard.stop)
        env=patch.dict(os.environ, {'ANYTHING2SKILL_SOURCE':str(self.upstream)})
        env.start();self.addCleanup(env.stop)
        fixture_catalog(self.root)
        self.run=ExperimentRunner(self.root).prepare('case002_fixture','clean','fixture-path',fixture=True)
        fixture_artifacts(self.run)

    def recorded_path(self, value):
        environment=read(self.run/'environment.json')
        environment['upstream_path']=value
        write(self.run/'environment.json', environment)
        # Only this invented fixture inventory changes; no formal artifact is edited.
        manifest=read(self.run/'artifact_manifest.json')
        manifest['environment.json']=sha256(self.run/'environment.json')
        write(self.run/'artifact_manifest.json', manifest)

    def assert_valid_inventory(self):
        report,exports=inspect_run(self.root,self.run.name)
        self.assertEqual(report['status'],'FIXTURE')
        self.assertFalse(read(self.run/'invocation.json')['real_generation'])
        self.assertTrue(report['checks']['upstream_unchanged'])
        self.assertTrue(report['checks']['saved_artifact_hashes'])
        self.assertTrue(report['checks']['support_links'])
        self.assertTrue(all(Path(p).is_file() for p in exports['skill_files']['canonical_program_skills']))

    def test_native_recorded_path_including_windows_still_validates(self):
        self.assertEqual(Path(read(self.run/'environment.json')['upstream_path']),self.upstream)
        self.assert_valid_inventory()

    def test_windows_recorded_path_maps_to_identical_current_source(self):
        self.recorded_path(r'Z:\invented-unmounted-host\official-source')
        self.assert_valid_inventory()

    def test_linux_recorded_path_maps_to_identical_current_source(self):
        self.recorded_path('/invented-unmounted-other-platform/official-source')
        self.assert_valid_inventory()

    def test_current_source_modification_is_rejected(self):
        self.recorded_path(r'Z:\invented-unmounted-host\official-source')
        (self.upstream/'AutoSkill4Doc/pipeline.py').write_text('# CHANGED FIXTURE\n',encoding='utf-8')
        report,_=inspect_run(self.root,self.run.name)
        self.assertFalse(report['checks']['upstream_unchanged'])
        self.assertTrue(report['checks']['saved_artifact_hashes'])

    def test_missing_current_source_mount_blocks(self):
        self.recorded_path(r'Z:\invented-unmounted-host\official-source')
        (self.upstream/'AutoSkill4Doc/pipeline.py').unlink()
        with self.assertRaisesRegex(ValueError,'Official Anything2Skill source not found'):
            inspect_run(self.root,self.run.name)


if __name__=='__main__':unittest.main()
