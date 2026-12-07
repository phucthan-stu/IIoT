"""Offline checks for the portable launcher; no Docker or physical device access."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import demo
import workspace_config
from make_workspace import build_workspace


class WorkspaceTests(unittest.TestCase):
    def test_defaults_do_not_require_local_project_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'workspace'
            root.mkdir()
            with patch.object(workspace_config, 'ROOT', root):
                config = workspace_config.configuration()
            self.assertEqual(Path(config['python']), (root.parent / '.venv' / 'Scripts' / 'python.exe').resolve())
            self.assertEqual(Path(config['compose']), (root.parent / 'simulation' / 'compose.yaml').resolve())

    def test_old_machine_configuration_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'project.json').write_text(json.dumps({'runtime': 'old-runtime.json'}))
            with patch.object(workspace_config, 'ROOT', root), self.assertRaises(ValueError):
                workspace_config.configuration()

    def test_default_task_contains_only_simulation_services(self):
        tasks = build_workspace()['tasks']['tasks']
        default = next(task for task in tasks if task.get('group', {}).get('isDefault'))
        actions = {task['args'][-1] for task in tasks if task['label'] in default['dependsOn']}
        self.assertEqual(actions, {'a', 'b', 'gateway', 'adapter', 'c-sim','dashboard'})
        self.assertEqual(len({task['label'] for task in tasks}), len(tasks))

    def test_basyx_prepares_current_compose_and_models_only(self):
        with patch.object(demo, 'paths'), patch.object(demo, 'Lock'), \
             patch.object(demo, 'compose') as compose, patch.object(demo, 'wait'), \
             patch.object(demo, 'models'), patch('aas_bootstrap.main') as bootstrap, \
             patch('prepare_mqtt.prepare'), patch('mqtt_bus.Bus'), \
             patch('c_sim_models.bootstrap'), \
             patch.object(demo.sys, 'argv', ['demo.py', 'basyx']):
            with contextlib.redirect_stdout(io.StringIO()):
                demo.main()
            self.assertEqual(compose.call_args_list[0].args,('up','-d'))
            self.assertEqual(compose.call_args_list[1].args,('exec','-T','mqtt','kill','-HUP','1'))
            bootstrap.assert_called_once_with()

    def test_dashboard_child_can_import_its_local_modules(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'migration_review_helper.py').write_text('value = 42\n')
            target = root / 'server.py'
            target.write_text('from migration_review_helper import value\nassert value == 42\n')
            with patch.object(demo.sys, 'stdin', io.StringIO('GO\n')), \
                 patch.object(demo.sys, 'path', list(demo.sys.path)), \
                 patch.object(demo.sys, 'argv', list(demo.sys.argv)):
                demo.child('dashboard', str(target))
            demo.sys.modules.pop('migration_review_helper', None)


if __name__ == '__main__':
    unittest.main()
