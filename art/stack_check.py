"""Stack the base picture and the layers of a check state, and compare the result with a direct render.

  python3 art/stack_check.py --mode dry|full --state <name>

The stacking uses the math of a browser canvas: source-over for the object layers, from the largest depth
to the smallest, then lighter (clipped addition) for the light layers. The direct render comes from
render_town.py --check-state <name>.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

import town_config as cfg


def cell(entry, mdir, index):
    """The pixels of one frame of a layer, as a float array."""
    img = np.asarray(Image.open(os.path.join(mdir, entry['image']))).astype(np.float64)
    if 'frames' not in entry:
        return img
    row, col = divmod(index, entry['cols'])
    return img[row * entry['h']:(row + 1) * entry['h'], col * entry['w']:(col + 1) * entry['w']]


def stack(doc, mdir, state):
    """The canvas picture of a state: the base, then the object layers, then the light layers."""
    out = np.asarray(Image.open(os.path.join(mdir, doc['base'])).convert('RGB')).astype(np.float64)
    by_id = {e['id']: e for e in doc['layers']}
    missing = [i for i, _ in state if i not in by_id]
    if missing:
        raise SystemExit('the layer list has no layer ' + ', '.join(missing))
    chosen = [(by_id[i], index) for i, index in state]
    objects = sorted((x for x in chosen if x[0]['blend'] == 'source-over'), key=lambda x: -x[0]['depth'])
    for e, index in objects:
        px = cell(e, mdir, index)
        box = out[e['y']:e['y'] + e['h'], e['x']:e['x'] + e['w']]
        alpha = px[:, :, 3:4] / 255.0
        box[:] = px[:, :, :3] * alpha + box * (1.0 - alpha)
    for e, index in (x for x in chosen if x[0]['blend'] == 'lighter'):
        px = cell(e, mdir, index)
        box = out[e['y']:e['y'] + e['h'], e['x']:e['x'] + e['w']]
        box[:] = np.minimum(box + px[:, :, :3], 255.0)
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def compare(mode, name):
    """Returns (ok, message)."""
    tol = cfg.TOLERANCE[mode]
    mdir, check_dir = cfg.map_dir(mode), os.path.join(cfg.out_dir(mode), 'check')
    with open(os.path.join(mdir, 'layers.json')) as f:
        doc = json.load(f)
    direct_path = os.path.join(check_dir, f'{name}.png')
    if not os.path.isfile(direct_path):
        raise SystemExit(f'{direct_path} is missing; run render_town.py with --check-state {name}')
    direct = np.asarray(Image.open(direct_path).convert('RGB')).astype(np.int16)
    base = np.asarray(Image.open(os.path.join(mdir, doc['base'])).convert('RGB')).astype(np.int16)
    stacked = stack(doc, mdir, cfg.CHECK_STATES[name])
    Image.fromarray(stacked).save(os.path.join(check_dir, f'{name}.stack.png'))
    diff = np.abs(stacked.astype(np.int16) - direct)
    Image.fromarray(np.clip(diff * 8, 0, 255).astype(np.uint8)).save(os.path.join(check_dir, f'{name}.diff.png'))
    changed = int((np.abs(direct - base).max(axis=2) > tol['outlier_level']).sum())
    if changed < 50:
        return False, f'STACK {name} NO CHANGE'
    mean = float(diff.mean())
    share = float((diff.max(axis=2) > tol['outlier_level']).mean())
    ok = mean <= tol['mean'] and share <= tol['outlier_share']
    return ok, f'STACK {name} mean={mean:.3f} share={share:.5f}'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--mode', required=True, choices=sorted(cfg.MODES))
    ap.add_argument('--state', required=True)
    args = ap.parse_args()
    if args.state not in cfg.CHECK_STATES:
        raise SystemExit(f'--state must be one of {", ".join(cfg.CHECK_STATES)}')
    ok, message = compare(args.mode, args.state)
    print(message)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
