"""Town scene: every lot, the streets, the lawns, the dusk light, and the fitted camera in one Blender scene.

The models, the shared kit, and the street parts are read from BLENDER_ROOT. Nothing is written there.
Each object gets the tags ob['lot'] and ob['part'] when it enters the scene. Later lookups use find().
"""
import os
import re
import sys
from math import atan2, cos, radians, sin, tan

import bpy
import numpy as np
from mathutils import Vector

import town_config as cfg

sys.path.insert(0, os.path.join(cfg.BLENDER_ROOT, 'shared'))
sys.path.insert(0, os.path.join(cfg.BLENDER_ROOT, 'streets', 'scripts'))
import town_kit as kit          # the import resets Blender to an empty file, so it happens one time, here
import street_parts as sp

G = cfg.G
scene = kit.scene
FIT = {}                        # target and distance of the fitted camera, for the layer list
_pieces = 0


# ------------------------------------------------------------------ tags
def plain(name):
    """The name with a trailing .001 style number removed."""
    return re.sub(r'\.\d{3}$', '', name)


def tag(ob, lot, part=None, **more):
    ob['lot'] = lot
    ob['part'] = part or plain(ob.name)
    for k, v in more.items():
        ob[k] = v


def find_all(lot, prefix):
    """The objects of one lot whose part name starts with the prefix, sorted by part name."""
    return sorted((o for o in scene.objects if o.get('lot') == lot and o.get('part', '').startswith(prefix)),
                  key=lambda o: o['part'])


def find(lot, part):
    """The one object with these tags."""
    hits = [o for o in scene.objects if o.get('lot') == lot and o.get('part') == part]
    if len(hits) != 1:
        raise SystemExit(f'lot {lot}, part {part}: found {len(hits)} objects, need exactly 1')
    return hits[0]


def lot_objects(lot):
    return [o for o in scene.objects if o.get('lot') == lot]


def world_bounds(objects):
    """(min, max) of the world bounds of the mesh objects, as two Vectors. None when there is no mesh."""
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    seen = False
    for o in objects:
        if o.type != 'MESH':
            continue
        seen = True
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
    return (lo, hi) if seen else None


def children_deep(ob):
    """The object and every object below it."""
    out = [ob]
    for c in ob.children:
        out += children_deep(c)
    return out


# ------------------------------------------------------------------ models
def append_collections(path, wanted, prefix):
    """Append collections of a model file and link the top ones to the scene. Returns the new objects."""
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(os.path.join(cfg.BLENDER_ROOT, path), link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c != 'COL_Stage' and (wanted is None or c in wanted)]
    assert dst.collections, f'{path}: no collection of {wanted}'
    for c in dst.collections:
        c.name = f'{prefix}_{c.name}'
        if c.name not in [k.name for k in scene.collection.children_recursive]:
            if not any(c.name in [k.name for k in p.children] for p in dst.collections):
                scene.collection.children.link(c)
    return set(bpy.data.objects) - before


def append_lot(name, path, wanted, gx, gy):
    """Append one model at its grid place, as the draft script does, and tag its objects with the lot."""
    off = Vector((gx * G + 0.5, gy * G + 1.4, 0))
    for o in append_collections(path, wanted, name):
        if o.parent is None:
            o.location += off
        if o.type == 'CAMERA' or (o.type == 'LIGHT' and o.data.type == 'SUN'):
            bpy.data.objects.remove(o)
        else:
            tag(o, name)


def append_outside(name, collection, gx, gy):
    """Append one filler lot outside the town. Its root empty sits at the lot center."""
    new = append_collections(cfg.FILLER_BLEND, [collection], name)
    roots = [o for o in new if o.parent is None]
    assert len(roots) == 1 and roots[0].name.startswith('PIECE_'), f'lot {name}: no single PIECE_ root'
    roots[0].location = (gx * G + 9.0, gy * G + 9.0, 0)
    for o in new:
        tag(o, name)


def place(fn, *a):
    """Make one street piece, give its collection and root a unique name, and tag its objects."""
    global _pieces
    root = fn(*a)
    c = kit.cur()
    _pieces += 1
    c.name = f'{c.name}_{_pieces:02d}'
    root.name = f'{root.name}_{_pieces:02d}'
    for o in c.objects:
        tag(o, 'Street', piece=root.name[len('PIECE_'):])
    return root


def sq(gx, gy):
    return (gx * G + 3, gy * G + 3, 0)


def lay_streets(filled):
    """The two streets from left to right, the three streets from front to back, and the runs off the picture.

    A street piece is never turned. A junction square always has the edges E and W, so the two long
    streets continue past the corners of the ring."""
    fronts = {cfg.LOWER: {}, cfg.UPPER: {}}
    for name, (_, _, gx, gy, w) in cfg.LAYOUT.items():
        if name != 'Park':
            fronts[gy - 1][gx] = w
    for row, other in ((cfg.LOWER, 'N'), (cfg.UPPER, 'S')):
        gx = 0
        while gx <= 14:
            if gx in cfg.NS_COLS:
                place(sp.unit_piece, ''.join(sorted(other + 'EW', key='NESW'.index)), sq(gx, row))
                gx += 1
            elif gx in fronts[row]:
                w = fronts[row][gx]
                place(sp.hub_front if w == 6 else sp.lot_front, (gx * G + w * G / 2, row * G + 3, 0))
                gx += w
            else:
                place(sp.unit_piece, 'EW', sq(gx, row))
                gx += 1
    for gx in cfg.NS_COLS:
        for gy in range(cfg.LOWER + 1, cfg.UPPER):
            place(sp.unit_piece, 'NS', sq(gx, gy))
            filled.add((gx, gy))
    for row in (cfg.LOWER, cfg.UPPER):
        for gx in list(range(-1, cfg.STREET_EXT[0] - 1, -1)) + list(range(15, cfg.STREET_EXT[1] + 1)):
            place(sp.unit_piece, 'EW', sq(gx, row))
        filled.update((gx, row) for gx in range(cfg.STREET_EXT[0], cfg.STREET_EXT[1] + 1))


def lay_lawns(filled):
    """The five lawns of the accepted layout."""
    kit.col('COL_Lawns')
    band, back = (cfg.LOWER + 4, cfg.UPPER), (cfg.BACK, cfg.BACK + 3)
    spans = [(1, 7, *band),      # band between the front row and Upper Street, left block
             (8, 14, *band),     # the same, right block
             (7, 8, *back),      # between the hub and Paradox Pictures
             (0, 1, *back),      # left of the hub
             (14, 15, *back)]    # right of the agency
    for i, (c0, c1, r0, r1) in enumerate(spans):
        ob = kit.box(f'SM_Lawn{i}', (c0 * G, c1 * G), (r0 * G, r1 * G), (0, kit.GRASS_Z), kit.M['grass'])
        tag(ob, 'Ground')
        filled.update((c, r) for c in range(c0, c1) for r in range(r0, r1))


def outside_lawn(filled):
    """Grass on every free grid square, as one mesh, so the grass pattern has no seams."""
    items = []
    for row in range(cfg.LAWN_ROWS[0], cfg.LAWN_ROWS[1] + 1):
        start = None
        for col in range(cfg.LAWN_COLS[0], cfg.LAWN_COLS[1] + 2):
            free = col <= cfg.LAWN_COLS[1] and (col, row) not in filled
            if free and start is None:
                start = col
            if not free and start is not None:
                x0, x1 = start * G, col * G
                items.append((((x0 + x1) / 2, row * G + G / 2, kit.GRASS_Z / 2), (x1 - x0, G, kit.GRASS_Z), 0))
                start = None
    kit.col('COL_OutsideLawn')
    ob = kit.boxes('SM_OutsideLawn', items, kit.M['grass'])
    tag(ob, 'Ground')
    return ob


def build_scene(opts):
    """Stage scene: the seven lots, the four outside lots, the streets, the lawns, and the kit stage."""
    kit.ROOT = cfg.out_dir(opts['mode'])
    kit.more_mats()
    filled = set()
    lay_streets(filled)            # first, while the scene is small: the kit updates the scene for each piece
    lay_lawns(filled)
    for name, (path, wanted, gx, gy, w) in cfg.LAYOUT.items():
        append_lot(name, path, wanted, gx, gy)
        filled.update((c, r) for c in range(gx, gx + w) for r in range(gy, gy + 3))
    for name, (collection, gx, gy) in cfg.OUTSIDE.items():
        append_outside(name, collection, gx, gy)
        filled.update((c, r) for c in range(gx, gx + 3) for r in range(gy, gy + 3))
    outside_lawn(filled)
    cam = kit.stage(target=(45, 24, 0), dist=178)
    cam.data.clip_start, cam.data.clip_end = 1.0, 2000.0
    bpy.data.objects.remove(bpy.data.objects['SM_Ground'])
    bpy.context.view_layer.update()


def check_scene(opts):
    lots = {o.get('lot') for o in scene.objects}
    for name in list(cfg.LAYOUT) + list(cfg.OUTSIDE):
        assert name in lots, f'lot {name} is not in the scene'
    for lot in cfg.LOTS:
        for part in ('SM_Terminal_Display', 'SM_Terminal_LightBar', 'SM_Pad0'):
            find(lot, part)
    for i in range(10):
        find('Hub', f'SM_Pad{i}')
    for o in scene.objects:
        if o.type == 'CAMERA' or (o.type == 'LIGHT' and o.data.type == 'SUN'):
            assert o.name in ('CAM_Iso', 'LGT_Key'), f'extra camera or sun {o.name}'
        elif o.name not in ('CAM_Iso', 'LGT_Key'):
            assert 'lot' in o, f'object {o.name} has no lot tag'
    for name in cfg.LAYOUT:
        lo, hi = world_bounds(lot_objects(name))
        assert lo.x >= cfg.TOWN_X[0] - 0.01 and hi.x <= cfg.TOWN_X[1] + 0.01 and \
            lo.y >= cfg.TOWN_Y[0] - 0.01 and hi.y <= cfg.TOWN_Y[1] + 0.01, f'lot {name} leaves the town: {lo} {hi}'
    assert len([o for o in scene.objects if o.get('part') == 'SM_OutsideLawn']) == 1, 'need one SM_OutsideLawn'


# ------------------------------------------------------------------ look
def dusk():
    """The dusk light: a low warm sun from the compass direction of the kit, and a dim blue world."""
    d = cfg.DUSK
    sun = bpy.data.objects['LGT_Key']
    to_sun = sun.matrix_world.to_quaternion() @ Vector((0, 0, 1))
    flat = Vector((to_sun.x, to_sun.y, 0)).normalized()
    to_sun = Vector((flat.x, flat.y, tan(radians(d['sun_elevation_deg']))))
    sun.rotation_euler = to_sun.to_track_quat('Z', 'Y').to_euler()
    sun.data.energy = d['sun_energy']
    sun.data.color = d['sun_color']
    sun.data.angle = radians(d['sun_angle_deg'])
    bg = scene.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*d['world_color'], 1)
    bg.inputs[1].default_value = d['world_strength']


def camera_axes():
    """(right, up, view) of the town camera. They never change: the angles are fixed."""
    az, el = radians(cfg.CAMERA['az']), radians(cfg.CAMERA['el'])
    fh = Vector((-sin(az), cos(az), 0))
    view = (fh * cos(el) + Vector((0, 0, -sin(el)))).normalized()
    right = view.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(view).normalized()
    return right, up, view


def project_many(points, target, dist, aspect):
    """Project an (n, 3) array into the frame, 0 to 1 from the bottom left, for a camera at this distance."""
    right, up, view = (np.array(v) for v in camera_axes())
    d = points - (np.array(target) - view * dist)
    k = cfg.CAMERA['lens'] / 36.0
    depth = d @ view
    return np.stack([0.5 + k * (d @ right) / depth, 0.5 + k * aspect * (d @ up) / depth], axis=1)


def to_frame(point):
    """Project one world point with the scene camera: (u, v, depth), u and v from the bottom left."""
    from bpy_extras.object_utils import world_to_camera_view
    return world_to_camera_view(scene, scene.camera, Vector(point))


def to_pixel(point):
    """Project one world point into canvas pixels from the top left."""
    u, v, _ = to_frame(point)
    return u * scene.render.resolution_x, (1.0 - v) * scene.render.resolution_y


def town_corners():
    """Corners of the mesh bounds of the seven lots and of the street pieces inside the town."""
    pts = []
    for o in scene.objects:
        if o.type != 'MESH' or not (o.get('lot') in cfg.LAYOUT or o.get('lot') == 'Street'):
            continue
        corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if o['lot'] == 'Street':
            cx = sum(p.x for p in corners) / 8
            if not cfg.TOWN_X[0] <= cx <= cfg.TOWN_X[1]:
                continue
        pts += [tuple(p) for p in corners]
    return np.array(pts)


def fit_camera(mode):
    """Move the camera back, with fixed angles and lens, until the town touches the margin on one side."""
    m = cfg.MODES[mode]
    aspect = m['width'] / m['height']
    margin = cfg.CAMERA['margin']
    pts = town_corners()
    right, up, view = camera_axes()
    target, dist = Vector((45, 24, 0)), 178.0
    k = cfg.CAMERA['lens'] / 36.0

    def box(t, d):
        uv = project_many(pts, t, d, aspect)
        return uv[:, 0].min(), uv[:, 0].max(), uv[:, 1].min(), uv[:, 1].max()

    for _ in range(3):
        for _ in range(8):                      # center the projected box
            u0, u1, v0, v1 = box(target, dist)
            target = target + right * ((u0 + u1) / 2 - 0.5) * dist / k + up * ((v0 + v1) / 2 - 0.5) * dist / (k * aspect)
        lo, hi = 120.0, 400.0                   # the smallest distance that keeps the margin
        for _ in range(50):
            mid = (lo + hi) / 2
            u0, u1, v0, v1 = box(target, mid)
            if min(u0, 1 - u1, v0, 1 - v1) >= margin + 1e-4:
                hi = mid
            else:
                lo = mid
        dist = hi
    cam = scene.camera
    cam.location = target - view * dist
    cam.rotation_euler = (-view).to_track_quat('Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    FIT.update(target=[round(x, 4) for x in target], distance=round(dist, 4))
    return pts


def render_settings(mode):
    m = cfg.MODES[mode]
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = m['width'], m['height'], 100
    scene.cycles.samples = m['samples']
    scene.cycles.seed = 0
    scene.cycles.use_animated_seed = False
    scene.cycles.use_denoising = True
    r.use_persistent_data = True
    r.film_transparent = False
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.use_border = False
    r.use_crop_to_border = False
    scene.frame_set(1)


def build_look(opts):
    """Stage look: the dusk light, the render settings, and the fitted camera."""
    dusk()
    render_settings(opts['mode'])
    fit_camera(opts['mode'])


def check_look(opts):
    m = cfg.MODES[opts['mode']]
    pts = town_corners()
    uv = project_many(pts, FIT['target'], FIT['distance'], m['width'] / m['height'])
    for i in (0, len(pts) // 2, len(pts) - 1):      # the fast projection agrees with the one of Blender
        u, v, _ = to_frame(pts[i])
        assert abs(u - uv[i, 0]) < 1e-4 and abs(v - uv[i, 1]) < 1e-4, f'projection differs at point {i}'
    assert uv.min() >= 0.02 and uv.max() <= 0.98, f'the town leaves the margin: {uv.min():.4f} to {uv.max():.4f}'
    side = np.minimum(np.minimum(uv[:, 0], 1 - uv[:, 0]), np.minimum(uv[:, 1], 1 - uv[:, 1]))
    assert side.min() <= 0.05, f'the town does not touch the margin: nearest corner at {side.min():.4f}'
    right, up, view = camera_axes()
    k = cfg.CAMERA['lens'] / 36.0
    dg = bpy.context.evaluated_depsgraph_get()
    for u, v in ((0.001, 0.001), (0.999, 0.001), (0.001, 0.999), (0.999, 0.999)):
        ray = (view + right * ((u - 0.5) / k) + up * ((v - 0.5) / (k * m['width'] / m['height']))).normalized()
        hit, _, _, _, ob, _ = scene.ray_cast(dg, scene.camera.location, ray)
        assert hit and 'lot' in ob.original, f'frame corner ({u}, {v}) sees no ground'
    for row in (cfg.LOWER, cfg.UPPER):              # both long streets run off the picture
        y = row * G + 3
        west, east = to_frame((cfg.STREET_EXT[0] * G, y, sp.RZ)), to_frame(((cfg.STREET_EXT[1] + 1) * G, y, sp.RZ))
        assert west[0] < 0 or not 0 <= west[1] <= 1, f'the street of row {row} ends inside the picture in the west'
        assert east[0] > 1 or not 0 <= east[1] <= 1, f'the street of row {row} ends inside the picture in the east'


# ------------------------------------------------------------------ preview
def preview(opts, stage):
    """Write preview_<stage>.png at 960 by 540 with 16 samples and print the mean of its pixels."""
    r = scene.render
    keep = (r.resolution_x, r.resolution_y, scene.cycles.samples, r.filepath, r.use_border)
    path = os.path.join(cfg.out_dir(opts['mode']), f'preview_{stage}.png')
    r.resolution_x, r.resolution_y, scene.cycles.samples, r.filepath, r.use_border = 960, 540, 16, path, False
    scene.frame_set(1)
    bpy.ops.render.render(write_still=True)
    r.resolution_x, r.resolution_y, scene.cycles.samples, r.filepath, r.use_border = keep
    print('RENDERED', path, flush=True)
    img = bpy.data.images.load(path)
    px = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    print(f'PREVIEW_MEAN {px.reshape(-1, 4)[:, :3].mean():.4f}', flush=True)
