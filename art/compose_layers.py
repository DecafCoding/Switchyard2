"""Compose step: turn the off and on crops of the render step into layers, sprite sheets, and layers.json.

  python3 art/compose_layers.py --mode dry|full [--only <glob>]

Plain Python with numpy and Pillow, so it runs again in seconds with no Blender. A light layer holds the
added light on black for the blend mode lighter. An object layer holds the changed pixels with an alpha
mask for the blend mode source-over. All math happens on the display values of the PNG files.

A crop is small, and weak light reaches far. So each layer fades to nothing over the last pixels before the
sides of its crop, and the edge check fails only when the crop cuts a change above the edge level.
"""
import argparse
import fnmatch
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageFilter

import town_config as cfg

LAYER_KEYS = ('id', 'lot', 'part', 'kind', 'state', 'provider', 'width', 'edge', 'rigs', 'blend', 'image', 'x', 'y',
              'w', 'h', 'depth', 'frames', 'cols', 'rows', 'fps', 'path', 'length_m', 'covers')


def load(path):
    """An image file as a signed integer array of RGB values."""
    return np.asarray(Image.open(path).convert('RGB')).astype(np.int16)


def light_layer(on, off, floor=None):
    """The light that the on crop adds to the off crop, minus the floor, as RGB on black."""
    floor = cfg.COMPOSE['light_floor'] if floor is None else floor
    return np.clip(on.astype(np.int16) - off.astype(np.int16) - floor, 0, 255).astype(np.uint8)


def object_layer(on, off, threshold=None, dilate_px=None, feather_px=None):
    """The pixels that differ between the crops, as the RGB of the on crop with a feathered alpha mask."""
    c = cfg.COMPOSE
    threshold = c['object_threshold'] if threshold is None else threshold
    dilate_px = c['dilate_px'] if dilate_px is None else dilate_px
    feather_px = c['feather_px'] if feather_px is None else feather_px
    diff = np.abs(on.astype(np.int16) - off.astype(np.int16)).max(axis=2)
    core = diff >= threshold
    soft = Image.fromarray((core * 255).astype(np.uint8))
    if dilate_px:
        soft = soft.filter(ImageFilter.MaxFilter(2 * dilate_px + 1))
    if feather_px:
        soft = soft.filter(ImageFilter.GaussianBlur(feather_px))
    alpha = np.maximum(np.asarray(soft), (core * 255).astype(np.uint8))
    rgb = on.astype(np.uint8) * (alpha > 0)[:, :, None]          # black where nothing is drawn: a smaller file
    return np.dstack([rgb, alpha])


def cut_light(on, off, blend):
    """Mask of the pixels where the layer changes the picture by more than the edge level.

    The edge check uses it on the border of a crop. A weaker change at the border is faded out by taper(),
    so it leaves no seam, and it stays inside the tolerance of the stack check."""
    d = on.astype(np.int16) - off.astype(np.int16)
    if blend != 'lighter':
        d = np.abs(d)
    return d.max(axis=2) > cfg.COMPOSE['edge_level']


def taper(shape, rect, canvas, width):
    """A ramp from 0 at each side of a crop to 1 at width pixels inside it. A side on the canvas edge stays 1."""
    h, w = shape
    x, y = rect[0], rect[1]
    ramp_x, ramp_y = np.ones(w), np.ones(h)
    if width > 0:
        if x > 0:
            ramp_x = np.minimum(ramp_x, np.arange(w) / width)
        if x + w < canvas[0]:
            ramp_x = np.minimum(ramp_x, np.arange(w)[::-1] / width)
        if y > 0:
            ramp_y = np.minimum(ramp_y, np.arange(h) / width)
        if y + h < canvas[1]:
            ramp_y = np.minimum(ramp_y, np.arange(h)[::-1] / width)
    return np.minimum.outer(ramp_y, ramp_x)


def fade(frame, ramp):
    """Fade a layer frame toward the sides of its crop: the light of a light layer, the alpha of an object layer."""
    out = frame.astype(np.float64)
    if frame.shape[2] == 4:
        out[:, :, 3] *= ramp
        out[:, :, :3] *= (np.rint(out[:, :, 3:4]) > 0)
    else:
        out *= ramp[:, :, None]
    return np.rint(out).astype(np.uint8)


def touched(frame):
    """Mask of the pixels that a layer frame draws: light above 0, or alpha above 0."""
    return frame[:, :, 3] > 0 if frame.shape[2] == 4 else frame.max(axis=2) > 0


def edge_share(mask, rect, canvas):
    """Share of the border pixels of a crop that the layer touches. A side on the canvas edge is skipped."""
    x, y, w, h = rect
    sides = []
    if y > 0:
        sides.append(mask[0, :])
    if y + h < canvas[1]:
        sides.append(mask[-1, :])
    if x > 0:
        sides.append(mask[:, 0])
    if x + w < canvas[0]:
        sides.append(mask[:, -1])
    if not sides:
        return 0.0
    border = np.concatenate(sides)
    return float(border.mean())


def trim(frames, rect):
    """Cut every frame to the smallest box that holds all drawn pixels. Returns (frames, new rect) or (None, None)."""
    mask = np.zeros(frames[0].shape[:2], dtype=bool)
    for f in frames:
        mask |= touched(f)
    if not mask.any():
        return None, None
    rows, cols = np.where(mask.any(axis=1))[0], np.where(mask.any(axis=0))[0]
    y0, y1, x0, x1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    return [f[y0:y1, x0:x1] for f in frames], [rect[0] + int(x0), rect[1] + int(y0), int(x1 - x0), int(y1 - y0)]


def sheet_grid(count, w, h):
    """(cols, rows) of a sprite sheet that is close to a square."""
    cols = max(1, min(count, math.ceil(math.sqrt(count * h / w))))
    return cols, math.ceil(count / cols)


def sheet(frames):
    """One image that holds all frames: frame i at column i % cols and row i // cols."""
    h, w, ch = frames[0].shape
    cols, rows = sheet_grid(len(frames), w, h)
    out = np.zeros((rows * h, cols * w, ch), dtype=np.uint8)
    for i, f in enumerate(frames):
        r, c = divmod(i, cols)
        out[r * h:(r + 1) * h, c * w:(c + 1) * w] = f
    return out, cols, rows


def thin_out(frames, limit=None):
    """Keep each k-th frame of a loop, with the smallest k whose sheet fits the size limit: (frames, k).

    A machine with a wide sweep, such as the crane of Comet Cargo, has a large frame. Its loop keeps fewer
    frames and plays at a lower rate, so no other layer has to render again with a larger loop step."""
    limit = cfg.COMPOSE['sheet_max_px'] if limit is None else limit
    h, w = frames[0].shape[:2]
    for step in range(1, 7):
        if len(frames) % step:
            continue
        cols, rows = sheet_grid(len(frames) // step, w, h)
        if cols * w <= limit and rows * h <= limit:
            return frames[::step], step
    return frames, 1


def image_path(entry):
    """layers/<lot in lower case>/<id without the lot, in lower case>.png. A line layer uses the folder street."""
    head, rest = entry['id'].split('.', 1)
    folder = 'street' if entry['kind'] == 'line' else entry['lot'].lower()
    return f'layers/{folder}/{rest.lower()}.png'


def compose(mode, only=None):
    """Compose the layers of one mode. Returns the list of failure lines."""
    out, mdir = cfg.out_dir(mode), cfg.map_dir(mode)
    with open(os.path.join(out, 'plan.json')) as f:
        plan = json.load(f)
    with open(os.path.join(out, 'manifest.json')) as f:
        manifest = json.load(f)
    if manifest['spec_hash'] != plan['spec_hash']:
        return [f'STALE the crops in {out}/raw belong to another plan; render again']
    raw = os.path.join(out, 'raw')
    done = set(manifest['files'])
    canvas = (plan['canvas']['width'], plan['canvas']['height'])
    layer_dir = os.path.join(mdir, 'layers')
    if not only and os.path.isdir(layer_dir):
        assert os.path.commonpath([os.path.abspath(layer_dir), os.path.abspath(mdir)]) == os.path.abspath(mdir)
        shutil.rmtree(layer_dir)
    os.makedirs(mdir, exist_ok=True)
    fails, layers, hidden, report = [], [], [], {}
    for e in plan['layers']:
        if only and not fnmatch.fnmatchcase(e['id'], only):
            continue
        names = [f"off/{e['region']}.png"] + [f"on/{e['id']}/{frame}.png" for frame in e['frames']]
        missing = [n for n in names if n not in done or not os.path.isfile(os.path.join(raw, n))]
        if missing:
            if only:
                continue
            fails.append(f"MISSING {e['id']} {missing[0]}")
            continue
        off = load(os.path.join(raw, names[0]))
        make = light_layer if e['blend'] == 'lighter' else object_layer
        frames, mask = [], np.zeros(off.shape[:2], dtype=bool)
        ramp = taper(off.shape[:2], e['rect'], canvas, cfg.COMPOSE['taper_px'][mode])
        for n in names[1:]:
            on = load(os.path.join(raw, n))
            frames.append(fade(make(on, off), ramp))
            mask |= cut_light(on, off, e['blend'])
        share = edge_share(mask, e['rect'], canvas)
        if share > cfg.COMPOSE['edge_touch_max']:
            fails.append(f"EDGE {e['id']} {share:.3f}")
        frames, box = trim(frames, e['rect'])
        if frames is None:
            if e['kind'] == 'station_light':
                hidden.append(f"{e['lot']}.{e['part']}")
            else:
                fails.append(f"EMPTY {e['id']}")
            continue
        entry = {k: v for k, v in e.items() if k not in ('rect', 'region', 'emitter_rect', 'frames', 'fps')}
        entry['image'] = image_path(e)
        entry['x'], entry['y'], entry['w'], entry['h'] = box
        if len(e['frames']) > 1:
            frames, step = thin_out(frames)
            pixels, cols, rows = sheet(frames)
            fps = e['fps'] / step
            entry.update(frames=len(frames), cols=cols, rows=rows, fps=int(fps) if fps == int(fps) else round(fps, 3))
            limit = cfg.COMPOSE['sheet_max_px']
            if pixels.shape[1] > limit or pixels.shape[0] > limit:
                fails.append(f"SHEET {e['id']} {pixels.shape[1]}x{pixels.shape[0]}")
        else:
            pixels = frames[0]
        target = os.path.join(mdir, entry['image'])
        os.makedirs(os.path.dirname(target), exist_ok=True)
        Image.fromarray(pixels, 'RGBA' if pixels.shape[2] == 4 else 'RGB').save(target, optimize=True)
        layers.append({k: entry[k] for k in LAYER_KEYS if k in entry})
        report[e['id']] = dict(emitter_rect=e['emitter_rect'], box=box, edge_share=round(share, 4))
    shutil.copyfile(os.path.join(raw, 'base.png'), os.path.join(mdir, 'base.png'))
    layers.sort(key=lambda x: x['id'])
    doc = dict(version=1, canvas=plan['canvas'], camera=plan['camera'], base='base.png', lots=plan['lots'],
               providers=plan['providers'], layers=layers, graph=plan['graph'], routes=plan['routes'],
               surfaces=plan['surfaces'], anchors=plan['anchors'], hidden_parts=sorted(hidden))
    with open(os.path.join(mdir, 'layers.json'), 'w') as f:
        json.dump(doc, f, indent=2)
        f.write('\n')
    with open(os.path.join(out, 'compose_report.json'), 'w') as f:
        json.dump(dict(mode=mode, partial=bool(only), layers=report), f, indent=1)
    return fails


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--mode', required=True, choices=sorted(cfg.MODES))
    ap.add_argument('--only')
    args = ap.parse_args()
    fails = compose(args.mode, args.only)
    for line in fails:
        print(line)
    if fails:
        sys.exit(1)
    print('COMPOSE OK')


if __name__ == '__main__':
    main()
