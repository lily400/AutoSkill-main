"""Zero-model CLI routing checks: every Docker call is a local fake."""
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

LAB = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LAB), str(LAB / 'src')]


class PilotControlContainer(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('pilot_control_fixture', LAB / 'scripts/sgb/pilot.py')
        self.cli = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.cli)
        self.runtime = {'control_container':'historical-control', 'project_mount':'/fixture/lab',
                        'python_executable':'/fixture/python'}
        self.task = {'approval_environment_variable':'FIXTURE_APPROVAL'}
        self.profile = {'model':{'api_key_environment_variable':'FIXTURE_KEY'}}
        self.calls = []
        self.running = 'true'
        self.environ = {'FIXTURE_KEY':'never-sent-as-argument'}
        self.fake_os = SimpleNamespace(name='nt', environ=self.environ)
        for target in ('socket.socket.connect','socket.socket.connect_ex','socket.create_connection','subprocess.Popen'):
            guard=patch(target, side_effect=AssertionError('No network or subprocess'))
            guard.start(); self.addCleanup(guard.stop)

    def invoke(self, phase='prepare'):
        def docker(command, **kwargs):
            self.calls.append((command,kwargs))
            return SimpleNamespace(stdout=self.running, returncode=17)
        args=['pilot.py',phase,'--task','fixture-task','--generator-run','fixture-gen',
              '--experiment','fixture-pair','--bank-binding','fixture-binding']
        with patch.object(self.cli,'os',self.fake_os), patch.object(self.cli,'read',
                side_effect=lambda path:self.runtime if path.name=='downstream_runtime.json' else self.profile),              patch.object(self.cli.pilot,'load_binding',return_value=self.task),              patch.object(self.cli.pilot,'output_path',return_value=LAB/'unused-fixture'),              patch.object(self.cli,'subprocess',SimpleNamespace(run=docker)), patch.object(sys,'argv',args):
            return self.cli.main()

    def test_default_container_and_runtime_are_preserved(self):
        before=dict(self.runtime)
        self.assertEqual(self.invoke(),17)
        self.assertEqual(self.calls[0][0],['docker','inspect','historical-control','--format','{{.State.Running}}'])
        self.assertIn('historical-control',self.calls[-1][0])
        self.assertEqual(self.runtime,before)

    def test_prepare_uses_override_and_preserves_binding(self):
        self.environ['SGB_CONTROL_CONTAINER']='b1-control_20261029.v1'
        self.assertEqual(self.invoke(),17)
        for command,_ in self.calls:self.assertIn('b1-control_20261029.v1',command)
        command=self.calls[-1][0]
        self.assertIn('--bank-binding',command);self.assertIn('fixture-binding',command)
        self.assertNotIn('FIXTURE_KEY',command);self.assertNotIn('FIXTURE_APPROVAL=1',command)

    def test_run_uses_override_and_preserves_explicit_credential_and_approval(self):
        self.environ['SGB_CONTROL_CONTAINER']='b1-control'
        self.assertEqual(self.invoke('run'),17)
        command=self.calls[-1][0]
        self.assertIn('b1-control',command)
        self.assertIn('FIXTURE_KEY',command);self.assertIn('FIXTURE_APPROVAL=1',command)
        self.assertNotIn(self.environ['FIXTURE_KEY'],command)
        self.assertIn('/fixture/python',command)
        self.assertIn('PYTHONPATH=/fixture/lab:/fixture/lab/src',command)

    def test_missing_credential_still_blocks_run(self):
        self.environ={'SGB_CONTROL_CONTAINER':'b1-control'};self.fake_os.environ=self.environ
        with self.assertRaisesRegex(RuntimeError,'Invoke-Pilot'):self.invoke('run')
        self.assertEqual(len(self.calls),1)

    def test_override_is_also_used_when_starting_container(self):
        self.environ['SGB_CONTROL_CONTAINER']='b1-control';self.running='false'
        self.assertEqual(self.invoke(),17)
        self.assertEqual(self.calls[1][0],['docker','start','b1-control'])

    def test_invalid_names_block_before_any_docker_call(self):
        for value in ('','--privileged','a/b','a b','a;run','a\n'):
            self.environ['SGB_CONTROL_CONTAINER']=value
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,'container name'):self.invoke()
        self.assertEqual(self.calls,[])


if __name__=='__main__':unittest.main()
