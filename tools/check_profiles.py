"""Full nominal input sweep, independent of a Fusion installation.

    python -B tools/check_profiles.py       # all model/tooth count combinations
    python -B tools/check_profiles.py --ui  # Fusion command test, one per model
"""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tests'), str(ROOT), str(ROOT/'lib')]


def full_sweep():
    from tpg import geometry as G, gt as GT, nominal as N, profiles as P

    passed = 0
    for family in P.family_ids():
        for mid, info in P.MODEL_TABLE[family].items():
            lo, hi = G.ISO_H_LIMITS.get(mid, (info['z_min'], info['z_max']))
            for z in range(lo, hi + 1):
                if mid in G.ISO_H_LIMITS:
                    result = G.solve_iso_h_groove(mid, z)
                elif family == 'HTD':
                    result = G.solve_groove(info['pitch_mm'], z)
                elif family == 'GT':
                    result = GT.solve_groove(mid, z)
                    if result.ok:
                        GT.prepare_smooth_profile(result)
                else:
                    result = N.solve_groove(family, mid, z)
                if not result.ok:
                    raise ValueError((mid, z, result.message))
                chain = G.closed_chain(result)
                if not (G.chain_gap_report(chain) < 1e-7 and result.tip_width > 0
                        and result.groove_lowest > 0 and len(chain) % z == 0):
                    raise AssertionError((mid, z))
                passed += 1
            print(mid, lo, hi, 'OK', flush=True)
    print('Closed nominal profiles:', passed)


def command_sweep():
    import test_dryrun as harness
    import TimingPulleyGenerator as addin
    design = harness.adsk.fusion.Design()
    harness.app.activeProduct = design
    addin.run(None)
    try:
        UI, G = addin.UI, addin.G
        button = harness.ui.commandDefinitions.itemById(addin.CMD_ID)
        for mid in addin.P.all_model_ids():
            family = addin.P.model_family(mid)
            created = harness._CmdCreatedArgs()
            button.commandCreated.fire(created)
            dialog = addin._dialog
            for i, entry in enumerate(dialog.el[UI.ID_PROFILE].listItems._l):
                entry.isSelected = dialog._families[i] == family
            dialog.update()
            for item in dialog.el[UI.ID_MODEL].listItems._l:
                item.isSelected = item.name == mid
            count = max(20, G.ISO_H_LIMITS.get(mid, (0, 0))[0],
                        addin.P.model(family, mid)['z_min'])
            dialog.el[UI.ID_TEETH].value = count
            dialog.update()
            valid, error = dialog.validate()
            if not valid or dialog.read()['sampled_fallback']:
                raise AssertionError((mid, error))
            params = dialog.read()
            result, error = dialog.solve(params)
            if result is None or result.teeth != count or params['model'] != mid:
                raise AssertionError((mid, error))
            rows = dict((k, v) for k, v, _ in UI.param_rows(result, params))
            if rows['型号'] != mid:
                raise AssertionError((mid, rows))
            before = design.rootComponent.sketches.count
            execute = harness._ExecArgs()
            created.command.execute.fire(execute)
            if execute.executeFailed or design.rootComponent.sketches.count != before + 1:
                raise AssertionError((mid, execute.executeFailed))
            sketch = design.rootComponent.sketches.item(before)
            if not sketch._arcs or (family in ('GT', 'RPP') and not sketch._splines):
                raise AssertionError((mid, 'missing native curves'))
            print('Generated:', mid, count)
        print('Fusion API stub sketches:', design.rootComponent.sketches.count)
    finally:
        addin.stop(None)


if __name__ == '__main__':
    if '--ui' in sys.argv:
        command_sweep()
    else:
        full_sweep()
