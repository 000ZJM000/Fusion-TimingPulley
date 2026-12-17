# -*- coding: utf-8 -*-
"""Check the generated contour against Gates Unitta's published pulley dimensions.

The drawings publish the diameters and groove depth, not a profile tolerance
or controlling flank coordinates. These checks cannot certify the full groove.
"""

import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'lib'))

from tpg import geometry as G
from tpg import gt


# Gates Unitta dendo_cat-b02-15_P109_145, stated nominal groove depths:
# printed pp. 114, 116, 118, 120, respectively.
DEPTH_MM = {'1.5GT': 0.56, '2GT': 0.75, '3GT': 1.14, '5GT': 1.93}
# Following table pages 115/117/119/121. Each row is (teeth, PD, OD).
ROWS_MM = {
    '1.5GT': [(20, 9.55, 9.09), (24, 11.46, 11.00), (36, 17.19, 16.73)],
    '2GT': [(12, 7.64, 7.13), (24, 15.28, 14.77), (63, 40.11, 39.60)],
    '3GT': [(14, 13.37, 12.61), (20, 19.10, 18.34), (40, 38.20, 37.44)],
    '5GT': [(18, 28.65, 27.50), (20, 31.83, 30.69), (30, 47.75, 46.60)],
}


class GatesUnittaPulleyReferenceTests(unittest.TestCase):
    def test_catalog_diameters_and_groove_depth_on_generated_contour(self):
        for model, rows in ROWS_MM.items():
            for teeth, pitch_diameter, outer_diameter in rows:
                with self.subTest(model=model, teeth=teeth):
                    result = gt.solve_groove(model, teeth)
                    self.assertTrue(result.ok, result.message)
                    # Published diameters are rounded to hundredths of a mm.
                    self.assertAlmostEqual(2 * result.pitch_radius, pitch_diameter, delta=0.005)
                    lands = [e for e in result.profile_chain if isinstance(e, G.Arc)]
                    self.assertEqual(len(lands), teeth)
                    for land in lands:
                        self.assertAlmostEqual(2 * land.radius, outer_diameter, delta=0.005)
                    root = min(math.hypot(*e.start) for e in result.profile_chain)
                    self.assertAlmostEqual(lands[0].radius - root, DEPTH_MM[model], places=9)
                    self.assertFalse(result.as_dict()['factory_groove_certified'])

    def test_addin_command_writes_all_four_gt_profiles_to_fusion_adapter(self):
        # Entry point reloads the module tree and installs its own Fusion
        # stub. Isolate it from other in-process tests' distinct stub classes.
        if __name__ != '__main__':
            import subprocess
            check = subprocess.run([sys.executable, '-X', 'utf8', '-B', __file__,
                                    'GatesUnittaPulleyReferenceTests.' + self._testMethodName],
                                   capture_output=True, encoding='utf8')
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            return
        import test_dryrun as harness
        import TimingPulleyGenerator as addin

        design = harness.adsk.fusion.Design()
        old_design = harness.app.activeProduct
        harness.app.activeProduct = design
        try:
            addin.run(None)
            command = harness.ui.commandDefinitions.itemById(addin.CMD_ID)
            for model, rows in ROWS_MM.items():
                teeth, _, diameter = next(row for row in rows if row[0] in (20, 24))
                with self.subTest(model=model, teeth=teeth):
                    args = harness._CmdCreatedArgs()
                    command.commandCreated.fire(args)
                    dialog = addin._dialog
                    for i, item in enumerate(dialog.el[addin.UI.ID_PROFILE].listItems._l):
                        item.isSelected = dialog._families[i] == 'GT'
                    dialog.update()
                    for item in dialog.el[addin.UI.ID_MODEL].listItems._l:
                        item.isSelected = item.name == model
                    dialog.el[addin.UI.ID_TEETH].value = teeth
                    dialog.update()
                    before = design.rootComponent.sketches.count
                    execute = harness._ExecArgs()
                    args.command.execute.fire(execute)
                    self.assertFalse(execute.executeFailed)
                    self.assertEqual(design.rootComponent.sketches.count, before + 1)
                    sketch = design.rootComponent.sketches.item(before)
                    self.assertEqual(len(sketch._arcs), teeth)
                    self.assertTrue(sketch._splines)
                    for crest in sketch._arcs:
                        self.assertAlmostEqual(20 * crest.radius, diameter, delta=0.005)
                    floor = min(math.hypot(p.x, p.y)
                                for spline in sketch._splines
                                for p in (spline.startSketchPoint.geometry,
                                          spline.endSketchPoint.geometry))
                    self.assertAlmostEqual(10 * (sketch._arcs[0].radius - floor),
                                           DEPTH_MM[model], places=8)
        finally:
            addin.stop(None)
            harness.app.activeProduct = old_design

    def test_stock_counts_outside_current_theoretical_profile_are_not_invented(self):
        # Valid commercial SKUs do not imply that the ideal zero-clearance
        # envelope can be emitted by this solver as one monotone polar groove.
        for model, teeth in (('1.5GT', 16), ('1.5GT', 18), ('3GT', 12),
                             ('5GT', 14), ('5GT', 15), ('5GT', 16)):
            with self.subTest(model=model, teeth=teeth):
                result = gt.solve_groove(model, teeth)
                self.assertFalse(result.ok)
                self.assertEqual(result.profile_chain, [])
                self.assertFalse(result.as_dict()['factory_groove_certified'])


if __name__ == '__main__':
    unittest.main()
