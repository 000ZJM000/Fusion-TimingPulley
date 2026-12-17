"""Independent ISO R drawing-datum and branch continuity checks."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'lib'))
from tpg import nominal as N, geometry as G


class RPPDrawingChecks(unittest.TestCase):
    def test_frames_and_off_axis_floors(self):
        # Figure 17: x, y are measured in a separate tilted frame on each
        # flank. Verify generated points, not the solver's stored dimensions.
        for model, z, hg, xa, yb, k, rd, rt in [
            ('RPP3M', 15, 1.15, .39, .08, 3.21, 4., .28),
            ('RPP3M', 16, 1.15, .40, .00, 3.285, 13., .30),
            ('RPP3M', 31, 1.20, .40, .00, 3.394, 18., .40),
            ('RPP5M', 21, 2.06, .63, .06, 1.79, 9., .63),
            ('RPP5M', 22, 2.06, .70, .00, 1.829, 18., .50),
            ('RPP8M', 27, 3.47, .92, .11, .8477, 22., .90),
            ('RPP8M', 28, 3.47, .92, .00, .8477, 22., .95),
            ('RPP14M', 28, 6.04, 1.64, .00, .4799, 32., 1.60),
        ]:
            with self.subTest(model=model, teeth=z):
                r = N.solve_groove('RPP', model, z)
                self.assertTrue(r.ok, r.message)
                tip, flank, floor = r.profile_chain[:3]
                self.assertLess(G.chain_gap_report(r.profile_chain), 1e-9)
                self.assertAlmostEqual(floor.center[0], 0., 10)
                self.assertAlmostEqual(floor.radius, rd, 9)
                self.assertAlmostEqual(tip.radius, rt, 9)
                self.assertAlmostEqual(math.hypot(*tip.center), r.outer_radius - rt, 9)
                a = math.atan2(yb, 4.)
                for index in range(41):
                    x, y = flank.point(index/40.)
                    x, y = x - xa, y - (r.outer_radius - hg)
                    t = x*math.cos(a) + y*math.sin(a)
                    h = y*math.cos(a) - x*math.sin(a)
                    self.assertAlmostEqual(h, k*t*t, 9)
                for p, center in ((flank.start, tip.center), (flank.end, floor.center)):
                    delta = G._sub(p, center)
                    along = G._sub(p, flank.control)
                    self.assertAlmostEqual(sum(x*y for x,y in zip(delta, along)), 0., 9)
                radii = [math.hypot(*flank.point(i/2000.)) for i in range(2001)]
                self.assertAlmostEqual(min(min(radii), math.hypot(*floor.mid)),
                                       r.groove_lowest, delta=5e-6)
                self.assertIn('肩部', ''.join(r.warnings))


if __name__ == '__main__':
    unittest.main()
