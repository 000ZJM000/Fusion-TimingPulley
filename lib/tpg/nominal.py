# -*- coding: utf-8 -*-
"""Nominal pulley grooves for the T, AT, imperial and RPP families (mm)."""

import math

from . import geometry as G
from . import profiles as P


T_SOURCE = 'https://meggroup.com.au/wp-content/imported/media/meg/media/file/TransDrive_Timing_Belt_Catalogue.pdf#page=62'
AT_SOURCE = 'https://teliandrive.com/products/synchronous-timing-pulley-tooth-profiles-guide/#at'
AT_DATUM = 'https://us.misumi-ec.com/pdf/fa/2019/2019_US_1384-1386.pdf#page=1'
AT_DIAMETERS = 'https://www.tyma.eu/pdf/contitech-conti-synchrodrive-de-en.pdf#page=23'  # pp. 23-24
IMPERIAL_SOURCE = 'https://preview.sist.si/sist-preview/56003/86677ea4519e4cecb685f0db6a2f74f6/ISO-5294-2012.pdf#page=8'
RPP_SOURCE = 'https://www.iso.org/standard/82453.html'
RPP_PATENT = 'https://patents.google.com/patent/US4696665A/en'

# Width datum, reference width, depth, half flank angle, bottom radius,
# mouth radius, diametral pitch-line difference. Widths are defined at the
# sharp intersections before the fillets are applied.
TRAPEZOID_SPECS = {
    # TransDrive N (normal tooth gap). br is the mouth width; the drawing
    # maps rb (maximum) to the groove floor and rt to the outside tooth tip.
    'T2.5': ('mouth', 1.83, 1.00, 25, 0.20, 0.30, 0.60),
    'T5':   ('mouth', 3.32, 1.95, 25, 0.40, 0.60, 1.00),
    'T10':  ('mouth', 6.57, 3.40, 25, 0.60, 0.80, 2.00),
    'T20':  ('mouth', 12.6, 6.00, 25, 0.80, 1.20, 3.00),
    # AT catalogue S is measured at the groove bottom.
    'AT5':  ('bottom', 2.70, 1.10, 25, 0.40, 0.70, 1.22),
    'AT10': ('bottom', 5.40, 2.35, 25, 0.50, 1.20, 1.82),
    'AT20': ('bottom', 10.0, 5.00, 25, 1.75, 2.50, 2.82),
    # ISO 5294:2012 Table 2 (straight-sided option), metric column.
    'MXL':  ('bottom', 0.84, 0.69, 20, 0.25, 0.13, 0.508),
    'XL':   ('bottom', 1.32, 1.65, 25, 0.41, 0.64, 0.508),
    'L':    ('bottom', 3.05, 2.67, 20, 1.19, 1.17, 0.762),
    'H':    ('bottom', 4.19, 3.05, 20, 1.60, 1.60, 1.372),
    'XH':   ('bottom', 7.90, 7.14, 20, 1.98, 2.39, 2.794),
    'XXH':  ('bottom', 12.17, 10.31, 20, 3.96, 3.18, 3.048),
}

# ISO 13050:2022 Fig. 17 and Tables 18, 23, 24. Per group:
# max z, hg, XA, YB (XB = 4 mm), K, rt, RD, X'c, Y'c. The tabulated
# shoulder is a reference, not a constraint silently forced by moving the OD.
RPP_SPECS = {
    'RPP3M': (0.381, ((15, 1.15, .39, .08, 3.2100, .28, 4., .54, .94),
                     (30, 1.15, .40, .00, 3.2850, .30, 13., .53, .93),
                     (math.inf, 1.20, .40, .00, 3.3940, .40, 18., .53, .93))),
    'RPP5M': (0.570, ((21, 2.06, .63, .06, 1.7900, .63, 9., .97, 1.70),
                     (math.inf, 2.06, .70, .00, 1.8290, .50, 18., .95, 1.66))),
    'RPP8M': (0.686, ((27, 3.47, .92, .11, .8477, .90, 22., 1.75, 2.61),
                     (math.inf, 3.47, .92, .00, .8477, .95, 22., 1.75, 2.61))),
    'RPP14M': (1.397, ((math.inf, 6.04, 1.64, .00, .4799, 1.60, 32., 3.21, 4.93),)),
}


_SOURCES = {
    'T': T_SOURCE,
    'AT': AT_SOURCE + ' | ' + AT_DATUM + ' | ' + AT_DIAMETERS,
    'MXL': IMPERIAL_SOURCE,
    'RPP': RPP_SOURCE + ' | ' + RPP_PATENT,
}

_NOTES = {
    'T': 'TransDrive N 型常规间隙轮槽，按目录名义尺寸绘制。',
    'AT': '目录轮槽尺寸及 Continental 外径表的名义参考。',
    'MXL': 'ISO 5294:2012 表 2 直齿侧尺寸参考，槽底圆角取表列上限。',
    'RPP': 'ISO R 型参考重建：按局部坐标和 RD 求相切；肩部取与实际外径相切的解，非完整标准检验。',
}


NominalResult = G.NominalResult


def _arc(center, start, end, name):
    """Use the short arc through two known tangency points."""
    radius = G._len(G._sub(start, center))
    a = G._angle_of(G._sub(start, center))
    b = G._angle_of(G._sub(end, center))
    sweep = math.remainder(b - a, 2.0 * math.pi)
    mid_angle = a + sweep / 2.0
    mid = G._add(center, (radius * math.cos(mid_angle), radius * math.sin(mid_angle)))
    return G.Arc(center, radius, start, end, mid, a, b, sweep > 0, name)


def _reflected_reverse(curve):
    def reflect(pt):
        return (-pt[0], pt[1])

    if isinstance(curve, G.Arc):
        return G._reverse_arc(G._mirror_arc(curve))
    if isinstance(curve, G.QuadraticBezier):
        return G.QuadraticBezier(reflect(curve.end), reflect(curve.control),
                                 reflect(curve.start), curve.name)
    return G.Line(reflect(curve.end), reflect(curve.start), curve.name)


def _arc_extrema(arc, direction):
    """Projection extrema on the arc for the neighboring-groove check."""
    angle = G._angle_of(direction)
    for candidate in (angle, angle + math.pi):
        swept = candidate - arc.start_ang if arc.is_ccw else arc.start_ang - candidate
        if swept % (2.0 * math.pi) < arc.sweep:
            yield G._add(arc.center, (arc.radius * math.cos(candidate),
                                      arc.radius * math.sin(candidate)))


def _single_pitch(right, bottom, pitch_angle):
    half = pitch_angle / 2.0
    boundary_normal = (math.cos(half), -math.sin(half))
    for curve in right:
        points = [curve.start, curve.end]
        if isinstance(curve, G.Arc):
            points.extend(_arc_extrema(curve, boundary_normal))
        elif isinstance(curve, G.QuadraticBezier):
            points.append(curve.control)
        if any(x * boundary_normal[0] + y * boundary_normal[1] >= -1e-9 for x, y in points):
            raise ValueError('齿槽与相邻齿槽重叠或无法保留齿顶')

    left = [_reflected_reverse(curve) for curve in reversed(right)]
    crest = _arc((0.0, 0.0), left[-1].end, G._rot(right[0].start, pitch_angle), '齿顶外圆弧')
    return right + [bottom] + left + [crest]


def _trapezoid(outer, bottom_radius, datum, width, angle, root_fillet, tip_fillet):
    """Tangent blends between the straight flank, bottom line and outer circle."""
    beta = math.radians(angle)
    normal = (math.cos(beta), -math.sin(beta))
    direction = (math.sin(beta), math.cos(beta))
    x = width / 2.0
    datum_y = math.sqrt(outer * outer - x * x) if datum == 'mouth' else bottom_radius
    intercept = normal[0] * x + normal[1] * datum_y

    center_y = bottom_radius + root_fillet
    center_x = (intercept - root_fillet - normal[1] * center_y) / normal[0]
    if center_x <= 1e-9:
        raise ValueError('槽底宽度不足以容纳两侧圆角')
    root_center = (center_x, center_y)
    root_end = (center_x, bottom_radius)
    root_tangent = G._add(root_center, G._scale(normal, root_fillet))

    mouth_locus = outer - tip_fillet
    projection = intercept + tip_fillet
    tip_center = G._add(G._scale(normal, projection),
                        G._scale(direction, math.sqrt(mouth_locus ** 2 - projection ** 2)))
    mouth = G._scale(tip_center, outer / mouth_locus)
    tip_tangent = G._sub(tip_center, G._scale(normal, tip_fillet))
    if tip_tangent[1] <= root_tangent[1] + 1e-9:
        raise ValueError('槽底与槽口圆角相交')
    right = [_arc(tip_center, mouth, tip_tangent, '槽口圆角'),
             G.Line(tip_tangent, root_tangent, '直齿侧'),
             _arc(root_center, root_tangent, root_end, '槽底圆角')]
    return right, G.Line(root_end, (-root_end[0], root_end[1]), '槽底直线')


def _zero(f, lo, hi):
    if not f(lo) <= 0.0 <= f(hi):
        raise ValueError('抛物线与圆角的相切条件无解')
    for _ in range(54):
        mid = (lo + hi) / 2.0
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def _parabolic(outer, datum, xa, yb, k, rt, rd):
    """Reconstruct Fig. 17 in the right-hand local frame, in mm.

    The published depth locates the horizontal datum, not a circle around
    the shaft. Continue the parabola just past its vertex to meet the RD
    arc tangentially. Use the measured OD for the tip blend. A single table
    shoulder for a range of z cannot enforce that tangency at every OD.
    """
    origin = (xa, datum)
    u = G._norm((4.0, yb))
    v = (-u[1], u[0])

    def point(t):
        return G._add(origin, G._add(G._scale(u, t), G._scale(v, k*t*t)))

    def derivative(t):
        return G._add(u, G._scale(v, 2*k*t))

    def center(t, radius):
        dx, dy = derivative(t)
        return G._add(point(t), G._scale(G._norm((dy, -dx)), radius))

    # The RD center is on the groove symmetry line. The crest fillet
    # center is on the concentric locus Ro - rt.
    t0 = _zero(lambda t: center(t, rd)[0], -xa, 0.)
    t1 = _zero(lambda t: G._len(center(t, rt)) - (outer - rt),
               0., math.sqrt((outer - datum + rt) / k))
    a, b = point(t0), point(t1)
    root_center = (0., center(t0, rd)[1])
    tip_center = center(t1, rt)
    mouth = G._scale(tip_center, outer / (outer - rt))
    if not 0. < a[0] < b[0] < mouth[0]:
        raise ValueError('抛物线齿侧或圆角发生折返')
    control = G._add(a, G._scale(derivative(t0), (t1-t0)/2))
    right = [_arc(tip_center, mouth, b, '槽口圆角'),
             G.QuadraticBezier(b, control, a, '抛物线齿侧')]
    floor = _arc(root_center, a, (-a[0], a[1]), '槽底圆弧')

    # Radial minimum is not generally at t=0 or on the symmetry line.
    # dot(Q, Q') is strictly increasing on this branch.
    def slope(t):
        return sum(x*y for x, y in zip(point(t), derivative(t)))

    t_min = t0 if slope(t0) >= 0 else _zero(slope, t0, 0.)
    lowest = min(G._len(point(t_min)), G._len(floor.mid))
    return right, floor, lowest, (t1, k*t1*t1)


def solve_groove(family, model, teeth):
    result = NominalResult(ok=False, source=_SOURCES.get(family, ''))
    try:
        limits = P.model(family, model)
        if family not in _SOURCES or limits is None:
            raise ValueError('未知齿形型号：{0}'.format(model))
        number = float(teeth)
        if (isinstance(teeth, bool) or not number.is_integer()
                or not limits['z_min'] <= number <= limits['z_max']):
            raise ValueError('齿数须为 {z_min}–{z_max} 的整数'.format(**limits))
        count = int(number)
        pitch = limits['pitch_mm']
        pitch_radius = G.pitch_diameter(pitch, count) / 2.0
        pitch_angle = 2.0 * math.pi / count

        if family == 'RPP':
            pld, groups = RPP_SPECS[model]
            _, hg, xa, yb, k, tip_fillet, rd, xc, yc = next(g for g in groups if count <= g[0])
            outer = pitch_radius - pld
            right, bottom, root, shoulder = _parabolic(outer, outer-hg, xa, yb, k, tip_fillet, rd)
            depth = outer - root
            generation_method = 'nominal_parabolic'
            attributes = {'parabolic_coefficient': k, 'vertex_offset': xa,
                          'datum_depth': hg, 'frame_xb': 4., 'frame_yb': yb, 'floor_radius': rd,
                          'reference_xc': xc, 'reference_yc': yc,
                          'actual_xc': shoulder[0], 'actual_yc': shoulder[1]}
        else:
            datum, width, depth, angle, root_fillet, tip_fillet, drop = TRAPEZOID_SPECS[model]
            pld = drop / 2.0
            outer = pitch_radius - pld
            root = outer - depth
            right, bottom = _trapezoid(outer, root, datum, width, angle, root_fillet, tip_fillet)
            generation_method = 'nominal_straight_sided'
            attributes = {'width_datum': datum, 'reference_width': width,
                          'root_fillet': root_fillet, 'tip_fillet': tip_fillet, 'included_angle': 2.0 * angle}

        one_pitch = _single_pitch(right, bottom, pitch_angle)
        result.profile_chain = [G._rotate_entity(curve, index * pitch_angle)
                                for index in range(count) for curve in one_pitch]
        result.pitch, result.teeth, result.pitch_angle = pitch, count, pitch_angle
        result.pitch_radius, result.outer_radius = pitch_radius, outer
        result.groove_lowest, result.groove_depth = root, depth
        result.groove_half_width = right[0].start[0]
        result.tip_width = outer * one_pitch[-1].sweep
        result.tip_flank_right = right[0].start
        result.tip_flank_left = (-right[0].start[0], right[0].start[1])
        result.r_tip, result.tip_fillet, result.od_drop = tip_fillet, tip_fillet, 2.0 * pld
        result.theta_deg = attributes.get('included_angle')
        result.generation_method = generation_method
        result.nominal_parameters = attributes
        result.warnings = [_NOTES[family], '几何为名义草图，未验证制造公差及实物啮合。']
        result.ok = True
    except (ValueError, TypeError, OverflowError) as error:
        result.message = str(error)
    return result
