import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, Path(__file__).parents[1].as_posix())
import launcher

class LauncherTests(unittest.TestCase):
    def test_assign07_command_uses_configured_rpc_endpoint(self):
        with patch.dict(os.environ, {'LAMBDA3_URL':'http://127.0.0.1:8123/rpc'}, clear=False):
            command=launcher._lambda_command()
        self.assertEqual(command[-4:], ['--host','127.0.0.1','--port','8123'])
        self.assertTrue(command[1].endswith('/07/MySolution/server.py'))

    def test_start_orders_dependency_before_studio(self):
        started=[]
        with patch.object(launcher, '_ensure_lambda_dependencies', return_value='python-test'), \
             patch.object(launcher, 'lambda_ready', return_value=False), \
             patch.object(launcher, 'studio_ready', return_value=False), \
             patch.object(launcher, '_alive', return_value=False), \
             patch.object(launcher, '_start', side_effect=lambda name, command, log: started.append(name)), \
             patch.object(launcher, '_wait'):
            launcher.start()
        self.assertEqual(started, ['lambda3','server'])

    def test_missing_assign07_dependencies_are_installed_from_declared_file(self):
        completed=type('Completed', (), {'returncode': 1})()
        with patch.dict(os.environ, {'PYTHON_BIN':'python-test'}, clear=False), \
             patch.object(launcher.subprocess, 'run', return_value=completed) as run:
            launcher._ensure_lambda_dependencies()
        self.assertTrue(any(call.args[0][0:3] == ['python-test','-m','venv'] for call in run.call_args_list))
        self.assertTrue(any(call.args[0][1:3] == ['-m','pip'] for call in run.call_args_list))

    def test_makefile_delegates_start_and_stop_to_launcher(self):
        makefile=(Path(__file__).parents[1]/'Makefile').read_text()
        self.assertIn('launcher.py start',makefile)
        self.assertIn('launcher.py stop',makefile)
        self.assertIn('LAMBDA3_URL', (Path(__file__).parents[1]/'README.md').read_text())

    def test_failed_second_start_cleans_new_dependency(self):
        stopped=[]
        with patch.object(launcher, 'lambda_ready', return_value=False), \
             patch.object(launcher, '_ensure_lambda_dependencies', return_value='python-test'), \
             patch.object(launcher, 'studio_ready', return_value=False), \
             patch.object(launcher, '_alive', return_value=False), \
             patch.object(launcher, '_start'), \
             patch.object(launcher, '_wait', side_effect=RuntimeError('studio unavailable')), \
             patch.object(launcher, '_stop', side_effect=lambda name: stopped.append(name)):
            with self.assertRaises(RuntimeError): launcher.start()
        self.assertEqual(stopped, ['lambda3'])

if __name__=='__main__': unittest.main()
