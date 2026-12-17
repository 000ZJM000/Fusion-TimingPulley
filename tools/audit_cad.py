"""Inspect stock STEP pulleys, then compare their complete transverse sections.

Requires cadquery-ocp, numpy, scipy only for this offline audit (not for Fusion).
Run from the development copy: python -B tools/audit_cad.py
Inputs are the unmodified STEP samples listed in tests/references/cad_audit.csv.
No downloading, scaling, nominal-diameter fitting, smoothing or profile warping.
"""
from collections import Counter
import csv
import hashlib
import math
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree
from OCP.STEPControl import STEPControl_Reader
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Surface, BRepAdaptor_Curve
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Line, GeomAbs_Circle
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'tests' / 'references'
sys.path.insert(0, str(ROOT / 'lib'))
from tpg import geometry as G, nominal as N, profiles as P

# Max distance between neighboring samples on an edge (mm).
STEP = .003
GG = 'https://www.gg-powertransmission.com/fileadmin/cad/zahnriemenscheiben/'
GG_IDS = {'T5': '820-001', 'T10': '820-004', 'AT5': '830-001', 'AT10': '830-004',
          '5M': '800-004', '8M': '800-007', '14M': '800-011'}
MOTEDIS = {24: 'IW-3M-9-24T-5B-WB', 48: 'TP-HTD3M-9-48T-8B'}


def source_url(model, teeth):
    if model == '3M':
        return ('https://www.motedis.com/shop/products_files/Motedis_'
                + MOTEDIS[teeth] + '.zip')
    name = ('htd' if model.endswith('M') else '') + model.lower()
    return GG + f'zahnriemenscheiben-{name}/cad_{GG_IDS[model]}-{teeth:04}.zip'


def shapes(solid, kind, name):
    cast = getattr(TopoDS, name + '_s', None) or getattr(TopoDS, name)
    it = TopExp_Explorer(solid, kind)
    while it.More():
        yield cast(it.Current())
        it.Next()


def sample_arc(center, radius, start, sweep):
    n = max(2, math.ceil(abs(radius * sweep) / STEP))
    t = np.linspace(start, start + sweep, n + 1)
    return center + radius * np.column_stack((np.cos(t), np.sin(t)))


def sample_line(a, b):
    return np.linspace(a, b, max(1, math.ceil(math.dist(a, b) / STEP)) + 1)


def section(path, z, pitch):
    """For the known centered models, take the modal cylinder mid-plane."""
    reader = STEPControl_Reader()
    reader.ReadFile(str(path))
    if not reader.TransferRoots():
        raise ValueError('No STEP solids: ' + path.name)
    shape = reader.OneShape()
    planes = Counter()
    for face in shapes(shape, TopAbs_FACE, 'Face'):
        surf = BRepAdaptor_Surface(face)
        if surf.GetType() != GeomAbs_Cylinder:
            continue
        direction = np.abs(surf.Cylinder().Axis().Direction().Coord())
        axis = int(np.argmax(direction))
        if direction[axis] > .999999:
            center = surf.Value(surf.FirstUParameter(),
                                (surf.LastVParameter() + surf.FirstVParameter()) / 2)
            planes[axis, round(center.Coord()[axis], 6)] += 1
    (axis, position), _ = planes.most_common(1)[0]
    normal = np.eye(3)[axis]
    plane = gp_Pln(gp_Pnt(*(normal * position)), gp_Dir(*normal))
    cut = BRepAlgoAPI_Section(shape, plane, False)
    cut.Build()
    if not cut.IsDone():
        raise ValueError('Failed section: ' + path.name)

    def xy(point):
        return np.delete(point.Coord(), axis)

    # Build one connected exterior wire rather than using OD as a selector
    # for all edges: the bore, keyway or a flange must not enter the metrics.
    edges, lands = [], []
    for edge in shapes(cut.Shape(), TopAbs_EDGE, 'Edge'):
        curve = BRepAdaptor_Curve(edge)
        u, v = curve.FirstParameter(), curve.LastParameter()
        a, b = xy(curve.Value(u)), xy(curve.Value(v))
        if curve.GetType() == GeomAbs_Line:
            pts = sample_line(a, b)
        elif curve.GetType() == GeomAbs_Circle:
            circle = curve.Circle()
            center = xy(circle.Location())
            radius = circle.Radius()
            sign = np.sign(circle.Axis().Direction().Coord()[axis]) * (-1)**axis
            pts = sample_arc(center, radius, np.arctan2(*(a - center)[::-1]), sign*(v-u))
            if np.linalg.norm(pts[-1] - b) > 1e-5:
                raise ValueError('Invalid arc direction: ' + path.name)
            if np.linalg.norm(center) < 1e-5:
                lands.append((radius, len(edges)))
        else:
            raise ValueError('Unexpected CAD curve: ' + path.name)
        edges.append(pts)

    outer = max(r for r, _ in lands)
    ids = [i for r, i in lands if abs(r-outer) < 1e-5]
    if len(ids) != z or not 0 < z * pitch / math.pi - 2*outer < pitch:
        raise ValueError('Wrong tooth count, size or section: ' + path.name)
    # The centered outer arcs locate the groove angular datum independently
    # of every dimension from the plug-in.
    tips = np.array([edges[i][0] + edges[i][-1] for i in ids])
    harmonics = np.exp(1j * z * np.arctan2(tips[:, 1], tips[:, 0]))
    if abs(harmonics.mean()) < .99999:
        raise ValueError('Unequal pitch: ' + path.name)
    centerline = (np.angle(harmonics.mean()) + math.pi) / z
    co, si = math.cos(centerline), math.sin(centerline)
    rotation = np.array([[-si, co], [co, si]])
    ends = np.array([p for pts in edges for p in (pts[0], pts[-1])])
    neighbors = cKDTree(ends).query_ball_point(ends, 1e-5)
    connected = set()
    todo = [ids[0]]
    while todo:
        i = todo.pop()
        if i in connected:
            continue
        connected.add(i)
        for j in (2*i, 2*i+1):
            if len(neighbors[j]) != 2:
                raise ValueError('Open or branching CAD wire: ' + path.name)
            todo.extend(k//2 for k in neighbors[j])
    if not set(ids).issubset(connected):
        raise ValueError('Disjoint CAD lands: ' + path.name)
    return [edges[i] @ rotation for i in sorted(connected)], 'XYZ'[axis], position


def generated(result):
    if not result.ok:
        raise ValueError(result.message)
    chain = G.closed_chain(result)
    if G.chain_gap_report(chain) > 1e-7:
        raise ValueError('Open generated contour')
    edges = []
    for e in chain:
        if isinstance(e, G.Arc):
            edges.append(sample_arc(e.center, e.radius, e.start_ang,
                                    e.sweep if e.is_ccw else -e.sweep))
        elif isinstance(e, G.Line):
            edges.append(sample_line(e.start, e.end))
        else:
            raise ValueError('Unsupported comparison primitive')
    return edges


def distances(source, target):
    """Distances from samples to nearby segments, not just their endpoints."""
    points = np.concatenate(source)
    starts = np.concatenate([p[:-1] for p in target])
    ends = np.concatenate([p[1:] for p in target])
    vectors = ends - starts
    lengths2 = (vectors**2).sum(axis=1)
    if lengths2.min() <= 0:
        raise ValueError('Zero-length edge')
    tree = cKDTree((starts+ends)/2)
    for i in range(0, len(points), 8192):
        block = points[i:i+8192]
        idx = tree.query(block, k=6)[1]
        offset = block[:, None, :] - starts[idx]
        v = vectors[idx]
        t = ((offset*v).sum(axis=2) / lengths2[idx]).clip(0, 1)
        yield np.linalg.norm(offset - v*t[:, :, None], axis=2).min(axis=1)


def measure(edges):
    radii = np.linalg.norm(np.concatenate(edges), axis=1)
    return 2*radii.max(), radii.max() - radii.min()


def compare(path):
    model, count = path.stem.split('-')[:2]
    z = int(count)
    cad, axis, position = section(path, z, P.pitch_mm(model))
    od, depth = measure(cad)
    row = dict(model=model, teeth=z, step=path.name, axis=axis, plane_mm=position,
               edges=len(cad), od_cad_mm=od, depth_cad_mm=depth, od_plugin_mm='',
               depth_plugin_mm='', max_bidir_mm='', rms_bidir_mm='', max_legacy_htd_mm='', note='',
               url=source_url(model,z), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    family = P.model_family(model)
    if model == 'AT5' and z == 12:
        row['note'] = 'Outside software range; not compared'
        return row, cad, []
    result = (G.solve_iso_h_groove(model, z) if family == 'HTD'
              else N.solve_groove(family, model, z))
    profile = generated(result)
    row['od_plugin_mm'], row['depth_plugin_mm'] = measure(profile)
    deltas = np.concatenate([*distances(cad, profile), *distances(profile, cad)])
    if family == 'HTD':
        old = G.solve_groove(P.pitch_mm(model), z)
        if old.ok:
            previous = generated(old)
            row['max_legacy_htd_mm'] = max(float(batch.max())
                       for batch in (*distances(cad, previous), *distances(previous, cad)))
    row.update(max_bidir_mm=deltas.max(), rms_bidir_mm=np.sqrt(np.mean(deltas**2)),
               note='Sample comparison only; not a tolerance test')
    return row, cad, profile


def plot(examples):
    """Optional visual spot check. One pitch, angularly aligned, same x/y scale."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.collections import LineCollection
    from matplotlib import font_manager
    for font in ('Microsoft YaHei', 'Noto Sans CJK SC', 'SimHei', 'PingFang SC'):
        if font in {f.name for f in font_manager.fontManager.ttflist}:
            plt.rcParams['font.family'] = font
            break
    plt.rcParams['axes.unicode_minus'] = False
    fig, axs = plt.subplots(3, 3, figsize=(13, 11))
    fig.subplots_adjust(left=.055, right=.977, top=.835, bottom=.087, hspace=.7, wspace=.28)
    ink, steel, amber = '#183343', '#15747D', '#D56B2F'
    fig.text(.055, .943, '同步轮轮槽  /  STEP 剖面对照', fontsize=23, color=ink, weight='bold')
    fig.text(.055, .901, '以节圆为高度零点，沿径向取正。每格横纵比例相同，图间比例不同。单位：mm。',
             fontsize=11, color=ink)
    fig.legend([Line2D([], [], color=steel, lw=3), Line2D([], [], color=amber, ls='--', lw=2)],
               ['供应商 STEP', '插件名义轮槽'], frameon=False, ncol=2, loc='upper right',
               bbox_to_anchor=(.982,.976), fontsize=12)
    for ax, key in zip(axs.flat, examples):
        row, cad, profile = examples[key]
        mid, n = key
        pitch = P.pitch_mm(mid)
        rp = n*pitch/(2*math.pi)
        for dataset, color, style, weight in [(cad, steel, '-', 2.7), (profile, amber, '--', 1.8)]:
            lines = [edge - np.array([0., rp]) for edge in dataset]
            ax.add_collection(LineCollection(lines, linewidths=weight, colors=color, linestyles=style))
        ax.set_xlim(-pitch/2, pitch/2)
        ax.set_ylim(-pitch*.655, pitch*.045)
        ax.set_aspect('equal', adjustable='box')
        ax.set_title(f'{mid}  ·  {n} 齿', loc='left', fontsize=12, color=ink, weight='bold', pad=10)
        ax.set_title(f"最大偏差 {row['max_bidir_mm']:.4f}", loc='right', fontsize=9, color=ink, pad=10)
        ax.tick_params(labelsize=8, colors='#59727E', length=0, pad=4)
        ax.grid(True, color='#E1EAEF', linewidth=.7)
        ax.set_axisbelow(True)
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.text(.055, .033, '最大偏差为整圈双向采样值，并非公差判定。3M 样件来自 Motedis（24 齿为导轮），其余来自 G&G。', fontsize=11, color=ink)
    fig.savefig(REF/'cad_overlay.png', dpi=165)
    plt.close(fig)


def main():
    files = sorted((REF/'raw_cad').glob('*.stp')) + sorted((REF/'raw_htd').glob('*.step'))
    if not files:
        raise FileNotFoundError('Missing local STEP references')
    rows = []
    examples = dict.fromkeys([("3M", 48), ("3M", 24), ("5M", 20), ("8M", 22), ("14M", 32), ("T5", 20), ("T10", 40), ("AT5", 20), ("AT10", 20)])
    for path in files:
        row, cad, profile = compare(path)
        key = row["model"], row["teeth"]
        if key in examples:
            examples[key] = row, cad, profile
        rows.append({k: f'{v:.6f}' if isinstance(v, float) else v for k, v in row.items()})
        print(path.name, rows[-1]['max_bidir_mm'], rows[-1]['rms_bidir_mm'], flush=True)
    with (REF/'cad_audit.csv').open('w', encoding='utf-8-sig', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    if "--plot" in sys.argv:
        plot(examples)


if __name__ == '__main__':
    main()
