"""Dimension and closure verification of ISO 13050:2022 §9 H pulleys."""

import math
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from lib.tpg import geometry as G
from lib.tpg.nominal import NominalResult


def unit_tangent(curve, at_end):
    if isinstance(curve, G.Line):
        vector = G._sub(curve.end, curve.start)
    else:
        point = curve.end if at_end else curve.start
        x, y = G._sub(point, curve.center)
        vector = (-y, x) if curve.is_ccw else (y, -x)
    return G._norm(vector)


class IsoHVerification(unittest.TestCase):
    def test_table_14_transition_specimens(self):
        # Tooth-count transitions from Table 14, plus representative cases.
        # columns: model, tooth count, groove depth, root center offset,
        # root arc radius, flank angle, tip radius.
        for model, z, depth, offset, radius, angle, tip in [
            ('3M', 13, 1.190, .029, .991, 15., .181),
            ('3M', 14, 1.179, .112, .889, 9., .229),
            ('3M', 26, 1.219, .028, .927, 8., .191),
            ('3M', 81, 1.234, .074, .925, 4., .301),
            ('5M', 16, 1.989, .307, 1.265, 10., .432),
            ('5M', 17, 2.009, .320, 1.270, 6., .508),
            ('5M', 26, 2.052, .081, 1.438, 2., .488),
            ('5M', 81, 2.056, .028, 1.552, 5., .569),
            ('8M', 27, 3.295, 0., 2.675, 11.3, .874),
            ('8M', 28, 3.604, 0., 2.629, 7., 1.024),
            ('8M', 90, 3.630, 0., 2.639, 6.6, 1.008),
            ('14M', 32, 6.327, 0., 4.859, 7.1, 1.544),
            ('14M', 33, 6.328, 0., 4.834, 5.2, 1.613),
            ('14M', 37, 6.198, 0., 4.737, 9.3, 1.654),
            ('14M', 58, 6.198, 0., 4.669, 8.9, 1.902),
            ('14M', 90, 6.328, 0., 4.636, 6.9, 1.704),
            ('14M', 154, 6.327, 0., 4.597, 8.6, 1.770),
            ('20M', 45, 8.649, .544, 6.185, 15., 2.184),
            ('20M', 46, 8.661, .544, 6.185, 10., 2.540),
            ('20M', 101, 8.700, .544, 6.185, 18., 2.540),
        ]:
            with self.subTest(model=model, z=z):
                result = G.solve_iso_h_groove(model, z)
                self.assertIsInstance(result, NominalResult)
                self.assertTrue(result.ok, result.message)
                chain = G.closed_chain(result)
                self.assertAlmostEqual(chain[0].radius, tip)
                self.assertAlmostEqual(chain[2].radius, radius)
                self.assertAlmostEqual(chain[2].center[0], offset)
                self.assertAlmostEqual(result.outer_radius - chain[2].end[1], depth)
                self.assertAlmostEqual(result.outer_radius - result.root_diameter / 2, depth)
                dx, dy = G._sub(chain[1].start, chain[1].end)
                self.assertAlmostEqual(math.degrees(math.atan2(dx, dy)), angle)
                self.assertEqual(len(chain), z * (8 if offset else 7))
                if offset:
                    self.assertAlmostEqual(G._len(G._sub(chain[3].start, chain[3].end)), 2 * offset)

    def test_od_examples_from_table_15(self):
        for model, z, diameter in [('3M', 20, 18.34), ('5M', 20, 30.69),
                                   ('8M', 28, 70.08), ('8M', 32, 80.16),
                                   ('14M', 29, 126.57), ('14M', 40, 175.49),
                                   ('20M', 34, 212.13)]:
            with self.subTest(model=model, z=z):
                result = G.solve_iso_h_groove(model, z)
                self.assertTrue(result.ok, result.message)
                # Table 15 is printed to two decimal places.
                self.assertAlmostEqual(result.outer_diameter, diameter, delta=.01)

    def test_all_defined_combinations_are_closed_and_tangent(self):
        for model, (lo, hi) in G.ISO_H_LIMITS.items():
            for z in range(lo, hi + 1):
                with self.subTest(model=model, z=z):
                    result = G.solve_iso_h_groove(model, z)
                    self.assertTrue(result.ok, result.message)
                    chain = G.closed_chain(result)
                    for i, curve in enumerate(chain):
                        following = chain[(i + 1) % len(chain)]
                        self.assertEqual(curve.end, following.start)
                        self.assertLess(G._len(G._sub(unit_tangent(curve, True),
                                                      unit_tangent(following, False))), 1e-7)
                    self.assertGreater(result.tip_width, 0)

    def test_refuses_non_iso_inputs(self):
        for model, z in [('2M', 20), ('5M', 11), ('8M', 201), ('20M', 31),
                         ('14M', 28.1), ('3M', True), ('3M', float('nan'))]:
            with self.subTest(model=model, z=z):
                self.assertFalse(G.solve_iso_h_groove(model, z).ok)


if __name__ == '__main__':
    unittest.main()

