from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import control
import model_catalog as catalog


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.control = MagicMock()
        self.control.unit_state.side_effect = lambda kind: 'active' if kind == 'gateway' else 'inactive'
        self.control.config.return_value = {'model': 'flash-halogen'}
        self.control.inflight.return_value = 0
        self.control.containers.return_value = []
        self.value = {'available': True}

    def test_unsupported_selection_rejected_before_io(self):
        for selection in (['gufo'], ['laya'], ['halogen', 'laya'], ['halogen', 'halogen']):
            with self.assertRaises(ValueError):
                catalog.preflight(self.control, selection, self.value)
        self.control.http.assert_not_called()
        self.control.unit_state.assert_not_called()

    def test_preflight_rejects_busy_unknown_and_other_stacks(self):
        for names in (None, ['halostrix-comfyui-manual'], ['foreign']):
            self.control.containers.return_value = names
            with self.assertRaises(ValueError):
                catalog.preflight(self.control, ['halogen'], self.value)
        self.control.containers.return_value = []
        self.control.inflight.return_value = 1
        with self.assertRaises(ValueError):
            catalog.preflight(self.control, ['halogen'], self.value)
        self.control.inflight.return_value = 0
        self.control.unit_state.side_effect = lambda kind: 'active'
        with self.assertRaises(ValueError):
            catalog.preflight(self.control, ['halogen'], self.value)
        self.control.http.assert_not_called()
        self.control.unit.assert_not_called()

    def test_retired_gufo_and_laya_selections_are_rejected(self):
        for action in ('catalog-gufo', 'catalog-laya', 'catalog-halogen-laya', 'catalog-gufo-laya'):
            with self.assertRaises(ValueError):
                catalog.launch(self.control, action)

    def test_halogen_load_confirms_inference_before_reporting_success(self):
        self.control.http.side_effect = [{'choices': [{}]}]
        with patch.object(catalog, 'snapshot', return_value=self.value):
            catalog.launch(self.control, 'catalog-halogen')
        self.assertEqual(self.control.http.call_args_list[0].args[0], '/v1/chat/completions')
        self.control.unit.assert_not_called()

    def test_halogen_failure_is_explicit(self):
        self.control.http.side_effect = OSError('private origin')
        with patch.object(catalog, 'snapshot', return_value=self.value):
            with self.assertRaisesRegex(RuntimeError, 'puede quedar un modelo cargado') as caught:
                catalog.launch(self.control, 'catalog-halogen')
        self.assertNotIn('private origin', str(caught.exception))
        self.control.unit.assert_not_called()

    def test_local_profiles_require_compatible_router_groups(self):
        gateway = {
            'models': {
                'gufo-qwen4': {'cmd': 'gufo --context 32768', 'concurrencyLimit': 1},
                'gufo-inkling': {'cmd': 'gufo --context 65536', 'concurrencyLimit': 1},
                'code-fim': {'cmd': 'llama-server --ctx-size 4096', 'concurrencyLimit': 1},
            },
            'routing': {'router': {'use': 'group', 'settings': {'groups': {
                'gpu': {'swap': True, 'exclusive': True, 'members': ['flash-halogen', 'gufo-qwen4', 'gufo-inkling']},
                'code-fim': {'swap': False, 'exclusive': False, 'persistent': True, 'members': ['code-fim']},
            }}}},
        }
        models = list(catalog.local_models(gateway, 'flash-halogen'))
        self.assertEqual([(model['id'], model['context']) for model in models],
                         [('gufo-qwen4', 32768), ('gufo-inkling', 65536), ('code-fim', 4096)])
        gateway['routing']['router']['settings']['groups']['gpu']['exclusive'] = False
        self.assertEqual([model['id'] for model in catalog.local_models(gateway, 'flash-halogen')], ['code-fim'])
        groups = gateway['routing']['router']['settings']['groups']
        groups['gpu'] = {'swap': False, 'exclusive': True, 'members': ['gufo-qwen4', 'gufo-inkling']}
        groups['gpu-halogen'] = {'exclusive': True, 'members': ['flash-halogen']}
        self.assertTrue(catalog.gufo_shared_gpu(gateway, 'flash-halogen'))
        self.assertEqual([model['id'] for model in catalog.local_models(gateway, 'flash-halogen')],
                         ['gufo-qwen4', 'gufo-inkling', 'code-fim'])
        groups['gpu-halogen']['persistent'] = True
        self.assertFalse(catalog.gufo_shared_gpu(gateway, 'flash-halogen'))
        self.assertEqual([model['id'] for model in catalog.local_models(gateway, 'flash-halogen')], ['code-fim'])
        gateway['models']['flash-halogen'] = {'cmd': 'runtime start flash-halogen --manual'}
        groups['gpu']['swap'] = True
        groups['gpu-halogen'] = {'exclusive': False, 'members': ['flash-halogen']}
        self.assertTrue(catalog.separate_halogen(gateway, 'flash-halogen'))
        self.assertEqual([model['id'] for model in catalog.local_models(gateway, 'flash-halogen')],
                         ['gufo-qwen4', 'gufo-inkling', 'code-fim'])

    def test_manual_halogen_releases_gufo_and_authorizes_the_inference_probe(self):
        payload = {'model': 'flash-halogen'}
        self.control.http.side_effect = [
            {'running': [{'model': 'gufo-qwen4', 'state': 'ready'}]},
            {},
            {'choices': [{}]},
        ]
        with patch.object(catalog.runtime, 'permit_halogen_start') as permit:
            self.assertEqual(catalog.load_manual_halogen(self.control, payload), {'choices': [{}]})
        permit.assert_called_once_with()
        self.assertEqual([call.args[0] for call in self.control.http.call_args_list],
                         ['/running', '/api/models/unload/gufo-qwen4', '/v1/chat/completions'])

    def test_new_models_use_fixed_inference_and_unload_routes(self):
        self.value['models'] = [{'id': alias} for alias in catalog.LOCAL_MODELS]
        with patch.object(catalog, 'snapshot', return_value=self.value):
            for alias, route, response in (
                ('gufo-qwen4', '/v1/chat/completions', {'choices': [{}]}),
                ('gufo-inkling', '/v1/chat/completions', {'choices': [{}]}),
                ('code-fim', '/infill', {'content': 'a + b'}),
            ):
                with self.subTest(alias=alias):
                    self.control.http.return_value = response
                    catalog.launch(self.control, 'catalog-' + alias)
                    self.assertEqual(self.control.http.call_args.args[0], route)
                    self.assertEqual(self.control.http.call_args.args[1]['model'], alias)
                    self.control.http.reset_mock()
                    self.control.http.side_effect = [{}, {'running': [{'model': 'flash-halogen', 'state': 'ready'}]}]
                    catalog.launch(self.control, 'catalog-' + alias + '-unload')
                    self.assertEqual(self.control.http.call_args_list[0].args[0], '/api/models/unload/' + alias)
                    self.control.http.side_effect = None

    def test_unknown_catalog_fails_closed(self):
        with patch.object(catalog.engine_details, 'gateway_source', side_effect=ValueError('private path')):
            value = catalog.snapshot(self.control)
        self.assertFalse(value['available'])
        self.assertEqual(value['models'], [])
        self.assertNotIn('private path', value['reason'])

    def test_worker_dispatches_only_allowlisted_combinations(self):
        for action in catalog.SELECTIONS:
            self.assertIn(action, control.ACTIONS)
            with patch.object(catalog, 'launch') as launch:
                control.execute(action)
                launch.assert_called_once_with(control, action)
        with self.assertRaises(ValueError):
            control.execute('catalog-halogen-gufo')


if __name__ == '__main__':
    unittest.main()
