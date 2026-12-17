# -*- coding: utf-8 -*-
"""External datum checks for v0.9 nominal pulley grooves (mm)."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from tpg import geometry as G, nominal


class NominalDrawingChecks(unittest.TestCase):
    def check_dimensions(self, family, model, teeth, pitch, depth, od_drop,
                         datum, width, half_angle, root_radius, tip_radius):
        result = nominal.solve_groove(family, model, teeth)
        self.assertTrue(result.ok, result.message)
        self.assertAlmostEqual(result.pitch_radius, pitch * teeth / (2 * math.pi), 10)
        self.assertAlmostEqual(2 * (result.pitch_radius - result.outer_radius), od_drop, 10)
        tip, flank, root, floor = result.profile_chain[:4]
        self.assertIsInstance(tip, G.Arc)
        self.assertIsInstance(root, G.Arc)
        self.assertIsInstance(flank, G.Line)
        self.assertIsInstance(floor, G.Line)
        self.assertAlmostEqual(result.outer_radius - floor.start[1], depth, 10)
        self.assertAlmostEqual(root.radius, root_radius, 10)
        self.assertAlmostEqual(tip.radius, tip_radius, 10)
        dx = flank.start[0] - flank.end[0]
        dy = flank.start[1] - flank.end[1]
        self.assertAlmostEqual(math.degrees(math.atan2(dx, dy)), half_angle, 10)
        y = floor.start[1] if datum == 'bottom' else math.sqrt(result.outer_radius**2 - (width/2)**2)
        self.assertAlmostEqual(2 * (flank.end[0] + (y - flank.end[1]) * dx / dy), width, 10)

        for before, after in zip(result.profile_chain, result.profile_chain[1:] + result.profile_chain[:1]):
            self.assertLess(math.dist(before.end, after.start), 1e-8)
        for arc, point in ((tip, flank.start), (root, flank.end)):
            self.assertAlmostEqual((point[0] - arc.center[0]) * dx +
                                   (point[1] - arc.center[1]) * dy, 0, 10)
        for arc, point in ((tip, tip.start), (root, floor.start)):
            self.assertAlmostEqual(math.dist(arc.center, point), arc.radius, 10)

    def test_transdrive_n_profile(self):
        # TransDrive "Dimension of T Type Pulley", PDF p. 62, N column.
        # G&G STEP 20T T5 and T10 independently confirm the fillet order.
        cases = [
            ('T2.5', 2.5, 1.00, 0.60, 1.83, 0.20, 0.30),
            ('T5',   5.0, 1.95, 1.00, 3.32, 0.40, 0.60),
            ('T10', 10.0, 3.40, 2.00, 6.57, 0.60, 0.80),
            ('T20', 20.0, 6.00, 3.00, 12.6, 0.80, 1.20),
        ]
        for model, pitch, depth, drop, width, root_r, tip_r in cases:
            with self.subTest(model=model):
                self.check_dimensions('T', model, 40, pitch, depth, drop,
                                      'mouth', width, 25, root_r, tip_r)

    def test_at_catalog_profile(self):
        # TLDrive chart; width datum cross-checked using MISUMI AT5/AT10 drawing.
        # Outside diameter drop from ContiTech, Tables 21-23, pp. 23-24.
        cases = [
            ('AT5',   5, 1.10, 1.22,  2.7, 0.40, 0.70),
            ('AT10', 10, 2.35, 1.82,  5.4, 0.50, 1.20),
            ('AT20', 20, 5.00, 2.82, 10.0, 1.75, 2.50),
        ]
        for model, pitch, depth, drop, width, root_r, tip_r in cases:
            with self.subTest(model=model):
                self.check_dimensions('AT', model, 40, pitch, depth, drop,
                                      'bottom', width, 25, root_r, tip_r)

    def test_iso5294_table_2_straight_sided_option(self):
        # ISO 5294:2012 Fig. 2 / Table 2, selected metric nominal dimensions.
        cases = [
            ('MXL',  2.032,  0.69, 0.508,  0.84, 20, 0.25, 0.13),
            ('XL',   5.080,  1.65, 0.508,  1.32, 25, 0.41, 0.64),
            ('L',    9.525,  2.67, 0.762,  3.05, 20, 1.19, 1.17),
            ('H',   12.700,  3.05, 1.372,  4.19, 20, 1.60, 1.60),
            ('XH',  22.225,  7.14, 2.794,  7.90, 20, 1.98, 2.39),
            ('XXH', 31.750, 10.31, 3.048, 12.17, 20, 3.96, 3.18),
        ]
        for model, pitch, depth, drop, width, angle, root_r, tip_r in cases:
            with self.subTest(model=model):
                self.check_dimensions('MXL', model, 40, pitch, depth, drop,
                                      'bottom', width, angle, root_r, tip_r)


if __name__ == '__main__':
    unittest.main()
