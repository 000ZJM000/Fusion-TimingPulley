"""UI regressions using the existing Fusion input doubles."""
import csv
import math
import sys
import tempfile
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / 'lib'))
sys.path.insert(0, str(_ROOT / 'tests'))
import test_dryrun as harness


class UIRegressions(unittest.TestCase):
    def setUp(self):
        # Use the current modules after the entrypoint's reload boundary.
        import importlib
        self.UI = importlib.import_module('tpg.ui')
        self.G = importlib.import_module('tpg.geometry')
        self.dialog = self.UI.Dialog(harness.design)
        self.dialog.create(harness._FakeInputs())
        self.inputs = self.dialog.el

    def select_family(self, prefix):
        for item in self.inputs[self.UI.ID_PROFILE].listItems._l:
            item.isSelected = item.name.startswith(prefix)
        self.dialog.update()

    def test_family_change_refills_models_and_returns(self):
        self.select_family('RPP')
        self.assertTrue(self.inputs[self.UI.ID_MODEL].isEnabled)
        self.assertEqual(self.inputs[self.UI.ID_MODEL].listItems.item(0).name, 'RPP3M')
        self.assertFalse(self.inputs[self.UI.ID_PITCH].isEnabled)
        self.select_family('HTD')
        self.assertEqual(self.inputs[self.UI.ID_MODEL].listItems.item(0).name, '2M')
        self.assertIsNotNone(self.dialog.solve()[0])

    def test_angle_database_units_are_always_radians(self):
        self.inputs[self.UI.ID_THETA].value = math.radians(190)
        self.assertAlmostEqual(self.dialog.read()['theta_deg'], 190.0)

    def test_invalid_expression_is_rejected(self):
        self.inputs[self.UI.ID_RBT].isValidExpression = False
        self.assertFalse(self.dialog.validate()[0])

    def test_small_user_adjustment_is_preserved(self):
        for item in self.inputs[self.UI.ID_MODEL].listItems._l:
            item.isSelected = item.name == '5M'
        self.dialog.update()
        self.inputs[self.UI.ID_ISO_H].value = False
        self.dialog.update()
        self.inputs[self.UI.ID_ODDROP].value += 0.0002
        params = self.dialog.read()
        result, error = self.dialog.solve(params)
        self.assertIsNotNone(result, error)
        self.assertAlmostEqual(result.od_drop, params['od_drop_ratio'] * params['pitch'])

    def test_zero_fillet_export_is_zero(self):
        result = self.G.solve_groove(5, 20, r_tip=0)
        rows = {key: value for key, value, unit in self.UI.param_rows(result, {})}
        self.assertEqual(float(rows['齿顶倒角半径']), 0.0)

    def test_csv_round_trips_commas_quotes_and_newlines(self):
        rows = [('name,with,commas', 'value "quoted"\nnext line', 'mm')]
        with tempfile.TemporaryDirectory(dir=_ROOT / 'tests') as tmp:
            path = Path(tmp) / 'roundtrip.csv'
            self.UI.write_csv(str(path), rows)
            with path.open(encoding='utf-8-sig', newline='') as stream:
                parsed = list(csv.reader(stream))
        self.assertEqual(parsed[1], list(rows[0]))

    def test_gt_family_selects_four_independent_models(self):
        self.select_family('GT')
        names = [item.name for item in self.inputs[self.UI.ID_MODEL].listItems._l]
        self.assertEqual(names, ['2GT', '3GT', '5GT', '1.5GT'])
        self.assertFalse(self.inputs[self.UI.ID_PITCH_AUTO].isEnabled)
        self.assertFalse(self.inputs[self.UI.ID_PITCH].isEnabled)
        self.assertFalse(self.inputs[self.UI.ID_RBT].isEnabled)
        self.assertFalse(self.inputs[self.UI.ID_CLEAR].isEnabled)
        for model, pitch in (('2GT', 2), ('3GT', 3), ('5GT', 5), ('1.5GT', 1.5)):
            with self.subTest(model=model):
                for item in self.inputs[self.UI.ID_MODEL].listItems._l:
                    item.isSelected = item.name == model
                self.dialog.update()
                result, error = self.dialog.solve()
                self.assertIsNotNone(result, error)
                self.assertEqual(result.pitch, pitch)
                self.assertTrue(self.dialog.validate()[0])
                self.assertIn('理论共轭', self.inputs[self.UI.ID_STATS].text)
                rows = self.UI.param_rows(result, self.dialog.read())
                self.assertIn('无加工间隙', self.UI.summary_text(result, self.dialog.read(), []))
                self.assertNotIn('带齿顶圆弧半径', [r[0] for r in rows])

    def test_iso_h_default_legacy_switch_and_tooth_limits(self):
        import importlib
        sketch_api = importlib.import_module('tpg.sketch')
        for model, z, expected_h in [('3M', 48, 1.219), ('5M', 20, 2.009),
                                     ('8M', 28, 3.604), ('14M', 32, 6.327),
                                     ('20M', 34, 8.649)]:
            with self.subTest(model=model):
                for item in self.inputs[self.UI.ID_MODEL].listItems._l:
                    item.isSelected = item.name == model
                self.inputs[self.UI.ID_TEETH].value = z
                self.dialog.update()
                self.assertTrue(self.dialog.validate()[0])
                self.assertFalse(self.inputs[self.UI.ID_RBT].isVisible)
                params = self.dialog.read()
                result, error = self.dialog.solve(params)
                self.assertIsNotNone(result, error)
                self.assertAlmostEqual(result.groove_depth, expected_h, 10)
                self.assertIn('ISO 13050', self.UI.summary_text(result, params, []))
                design = harness.adsk.fusion.Design()
                out = sketch_api.build(design.rootComponent, result, params)
                self.assertTrue(out['ok'])
                self.assertEqual(out['arc_count'], len(result.profile_chain))
        self.inputs[self.UI.ID_TEETH].value = 20
        self.dialog.update()
        self.assertEqual(self.dialog.read()['teeth'], 20)
        self.assertFalse(self.dialog.validate()[0])
        self.inputs[self.UI.ID_ISO_H].value = False
        self.dialog.update()
        self.assertTrue(self.inputs[self.UI.ID_RBT].isVisible)
        self.assertNotIn('iso_h', self.dialog.read())
        self.assertTrue(self.dialog.validate()[0])

    def test_gt_rejects_rescaled_pitch(self):
        self.select_family('GT')
        params = self.dialog.read()
        params['pitch'] = 2.5
        result, error = self.dialog.solve(params)
        self.assertIsNone(result)
        self.assertIn('不能按比例缩放', error)

    def test_gt_closed_profile_reaches_fusion_adapter(self):
        import importlib
        gt = importlib.import_module('tpg.gt')
        sketch_api = importlib.import_module('tpg.sketch')
        result = gt.solve_groove('1.5GT', 20)
        self.assertTrue(result.ok, result.message)
        design = harness.adsk.fusion.Design()
        output = sketch_api.build(design.rootComponent, result,
                                  {'sketch_name': 'GT20', 'sampled_fallback': False})
        self.assertTrue(output['ok'])
        self.assertEqual(output['arc_count'], (2 * len(result.smooth_curves) + 1) * result.teeth)
        self.assertTrue(output['compact_used'])
        self.assertEqual(output['source_segment_count'], len(self.G.closed_chain(result)))

    def test_all_new_nominal_models_generate_and_export(self):
        import importlib
        sketch_api = importlib.import_module('tpg.sketch')
        families = {
            'T 形': ('T2.5', 'T5', 'T10', 'T20'),
            'AT 形': ('AT5', 'AT10', 'AT20'),
            '英制': ('MXL', 'XL', 'L', 'H', 'XH', 'XXH'),
            'RPP': ('RPP3M', 'RPP5M', 'RPP8M', 'RPP14M'),
        }
        for prefix, models in families.items():
            self.select_family(prefix)
            choices = self.inputs[self.UI.ID_MODEL].listItems._l
            self.assertEqual(tuple(item.name for item in choices), models)
            self.assertFalse(self.inputs[self.UI.ID_RBT].isVisible)
            for model in models:
                with self.subTest(model=model):
                    for item in choices:
                        item.isSelected = item.name == model
                    self.dialog.update()
                    params = self.dialog.read()
                    result, error = self.dialog.solve(params)
                    self.assertIsNotNone(result, error)
                    self.assertTrue(self.dialog.validate()[0])
                    self.assertGreater(result.tip_width, 0)
                    self.assertLess(self.G.chain_gap_report(result.profile_chain), 1e-9)
                    offset = {'T5': 1.0, 'AT5': 1.22, 'XL': 0.508, 'RPP5M': 1.14}.get(model)
                    if offset is not None:
                        self.assertAlmostEqual(result.pitch_diameter - result.outer_diameter, offset)
                    design = harness.adsk.fusion.Design()
                    out = sketch_api.build(design.rootComponent, result, {
                        'sketch_name': model, 'sampled_fallback': False, 'draw_mouth_line': True})
                    self.assertTrue(out['ok'])
                    self.assertEqual(out['arc_count'], len(result.profile_chain))
                    self.assertEqual(len(out['sketch']._splines), 2 * result.teeth if prefix == 'RPP' else 0)
                    rows = {key: value for key, value, unit in self.UI.param_rows(result, params)}
                    self.assertEqual(rows['型号'], model)
                    self.assertIn('资料来源', rows)
                    self.assertNotIn('加工间隙', rows)
                    self.assertIn(model, self.UI.summary_text(result, params, []))


if __name__ == '__main__':
    unittest.main()
