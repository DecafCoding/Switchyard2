"""Layer plan: every layer of the map with its state and the rectangle of the picture that it can change.

Writes art/out/<mode>/plan.json before any render. All rectangles and points are canvas pixels from the top
left. The conversion to a Blender render border happens in layer_render.py only.
"""
import hashlib
import json
import math
import os

import bpy
from mathutils import Vector

import town_actors as actors
import town_config as cfg
import town_graph as graph
import town_lines as lines
import town_parts as parts
import town_scene as ts
import town_water as water

PLAN = {}
MIRRORED = ('robot', 'stack', 'effect')
LOOP_END = {'machine': 241, 'work': 49, 'effect': 25,      # the first frame after each loop
            'fountain': cfg.FOUNTAIN['loop_frames'] + 1}


def canvas(mode):
    return cfg.MODES[mode]['width'], cfg.MODES[mode]['height']


def corners(lo, hi):
    return [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


def pixel_box(points, size):
    """The pixel box of world points, clipped to the canvas and rounded outward: [x, y, w, h]."""
    px = [ts.to_pixel(p) for p in points]
    x0 = max(0, math.floor(min(p[0] for p in px)))
    y0 = max(0, math.floor(min(p[1] for p in px)))
    x1 = min(size[0], math.ceil(max(p[0] for p in px)))
    y1 = min(size[1], math.ceil(max(p[1] for p in px)))
    return [x0, y0, max(0, x1 - x0), max(0, y1 - y0)]


def rects(bounds, kind, size):
    """(rect, emitter_rect) of world bounds: with the margin of the kind, and with no margin."""
    lo, hi = bounds
    m = cfg.MARGIN_M[kind]
    # The dark glass of the street slots mirrors a robot, a stack, or an effect that stands near it. At the low
    # camera the mirror picture shows below the part, so the box of these kinds also reaches that far down.
    mirror = (hi.z - lo.z) + 0.1 if kind in MIRRORED else 0.0
    # A machine stands on a roof. Its moving shadow falls on the roof below it, so its box also reaches down.
    down = max(mirror, cfg.MACHINE_DOWN_M if kind == 'machine' else 0.0)
    grown = corners(lo - Vector((m, m, down)), hi + Vector((m, m, m)))
    return pixel_box(grown, size), pixel_box(corners(lo, hi), size)


def depth_of(bounds):
    lo, hi = bounds
    return round((ts.scene.camera.matrix_world.translation - (lo + hi) / 2).length, 3)


def frames_of(kind, mode):
    m = cfg.MODES[mode]
    if kind == 'effect':
        frames, fps = list(range(1, LOOP_END['effect'])), 24
    else:
        frames, fps = list(range(1, LOOP_END[kind], m['loop_step'])), 24 // m['loop_step']
    if m['max_frames']:
        frames = frames[:m['max_frames']]
    return frames, fps


def bounds_over_frames(objects, frames):
    """World bounds of the objects over several frames of a loop."""
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for f in frames:
        ts.scene.frame_set(f)
        bpy.context.view_layer.update()
        a, b = ts.world_bounds(objects)
        for i in range(3):
            lo[i], hi[i] = min(lo[i], a[i]), max(hi[i], b[i])
    ts.scene.frame_set(1)
    bpy.context.view_layer.update()
    return lo, hi


def display_quad(ob):
    """The four corners of a display in pixels: bottom left, bottom right, top right, top left by UV."""
    me = ob.data
    uv = me.uv_layers.active.data
    assert len(me.polygons) == 1 and len(me.vertices) == 4, f"lot {ob['lot']}, part {ob['part']}: not one quad"
    by_uv = {}
    for li in me.polygons[0].loop_indices:
        u, v = uv[li].uv
        by_uv[(round(u), round(v))] = ob.matrix_world @ me.vertices[me.loops[li].vertex_index].co
    return [[round(c, 1) for c in ts.to_pixel(by_uv[k])] for k in ((0, 0), (1, 0), (1, 1), (0, 1))]


def board_edges(ob, count=9):
    """Points along the bottom and the top edge of the curved marquee board, from left to right."""
    me = ob.data
    uv = me.uv_layers.active.data
    rows = {0: {}, 1: {}}
    for loop in me.loops:
        u, v = uv[loop.index].uv
        rows[round(v)][round(u, 5)] = ob.matrix_world @ me.vertices[loop.vertex_index].co
    out = {}
    for name, v in (('bottom', 0), ('top', 1)):
        us = sorted(rows[v])
        assert len(us) >= 2, f"lot {ob['lot']}, part {ob['part']}: the {name} edge has no two points"
        points = []
        for k in range(count):
            u = us[0] + (us[-1] - us[0]) * k / (count - 1)
            hi = next(i for i in range(1, len(us)) if us[i] >= u - 1e-9)
            a, b = us[hi - 1], us[hi]
            p = rows[v][a].lerp(rows[v][b], (u - a) / (b - a))
            points.append([round(c, 1) for c in ts.to_pixel(p)])
        out[name] = points
    return out


def hidden_from_camera():
    """Report each pad, display, board, and status lamp that another object hides from the camera.

    Five points of a pad and one point of each other part are tested with a ray from the camera. The
    result is a report for the person who reviews the picture. It fails no check."""
    scene = ts.scene
    cam = scene.camera.matrix_world.translation
    dg = bpy.context.evaluated_depsgraph_get()
    targets = []
    for lot, pads in [('Hub', cfg.HUB_PADS_OUT + cfg.HUB_PADS_IN)] + [(lot, ['SM_Pad0']) for lot in cfg.STATION_LOTS]:
        for pad in pads:
            c = actors.pad_target(lot, pad) + Vector((0, 0, 0.06))
            targets.append((lot, pad, [c + Vector(d) for d in ((0, 0, 0), (1.2, 0, 0), (-1.2, 0, 0), (0, 1.2, 0), (0, -1.2, 0))]))
    singles = [(lot, 'SM_Terminal_Display') for lot in cfg.LOTS] + list(cfg.BOARDS) + \
        [(lot, 'SM_Beacon') for lot in cfg.STATION_LOTS]
    for lot, part in singles:
        lo, hi = ts.world_bounds([ts.find(lot, part)])
        targets.append((lot, part, [(lo + hi) / 2]))
    out = []
    for lot, part, points in targets:
        blockers = []
        for p in points:
            ray = p - cam
            hit, _, _, _, ob, _ = scene.ray_cast(dg, cam, ray.normalized(), distance=ray.length - 0.3)
            if hit and not ob.original.get('part', '').startswith(part):
                blockers.append(f"{ob.original.get('lot')}/{ob.original.get('part')}")
        if blockers:
            out.append(dict(lot=lot, part=part, hidden_points=len(blockers), points=len(points),
                            by=sorted(set(blockers))))
            print(f"OCCLUDED {lot}.{part} {len(blockers)}/{len(points)} by {', '.join(sorted(set(blockers)))}", flush=True)
    return out


def region_ids(entries):
    """Layers with the same rectangle share one region, so their off crop renders one time."""
    seen = {}
    for e in entries:
        key = tuple(e['rect'])
        if key not in seen:
            seen[key] = 'r%04d_%d_%d_%d_%d' % (len(seen), *key)
        e['region'] = seen[key]


def build_plan(opts):
    """Stage plan: list the layers and write plan.json."""
    mode = opts['mode']
    size = canvas(mode)
    scene = ts.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    entries = []

    def add(layer_id, lot, part, kind, state, blend, bounds, frames=(1,), fps=None, **more):
        rect, emitter = rects(bounds, kind, size)
        e = dict(id=layer_id, lot=lot, part=part, kind=kind, state=state, blend=blend, region=None, rect=rect,
                 emitter_rect=emitter, frames=list(frames), fps=fps, depth=depth_of(bounds))
        e.update(more)
        entries.append(e)

    for lot in cfg.STATION_LOTS:
        for part, kind, ob in (('SM_Beacon', 'status_lamp', parts.BEACONS[lot]),
                               ('SM_Terminal_LightBar', 'light_bar', parts.LIGHT_BARS[lot])):
            for color in cfg.STATUS_COLORS:
                add(f'{lot}.{part}.{color}', lot, part, kind, color, 'lighter', ts.world_bounds([ob]))
        for ob in parts.STATION_LIGHTS[lot]:
            add(f"{lot}.{ob['part']}.bright", lot, ob['part'], 'station_light', 'bright', 'lighter',
                ts.world_bounds([ob]))
    ball = parts.WEATHER['ball']
    for state in cfg.WEATHER_BALL['states']:
        add(f"{ball['lot']}.{ball['part']}.{state}", ball['lot'], ball['part'], 'weather_light', state, 'lighter',
            ts.world_bounds([ball]))
    for width in ('wide', 'thin'):
        for item in graph.items(width):
            ob = lines.STRIPS[(width, item['id'])]
            glass = [c.split('/')[1] for c in ob['covers'] if 'Glass' in c]
            path = [[round(c, 1) for c in ts.to_pixel((x, y, lines.Z1))] for x, y in lines.center_line(item)]
            for color in cfg.LINE_COLORS[width]:
                add(f"Line.{width.capitalize()}.{item['id']}.{color}", 'Street', glass[0] if glass else ob['part'],
                    'line', color, 'lighter', lines.lit_bounds(ob), width=width, edge=item['id'], path=path,
                    length_m=item['length_m'], covers=list(ob['covers']))
    for key, a in actors.ACTORS.items():
        if a['kind'] == 'robot':
            frames, fps = (1,), None
            bounds = actors.actor_bounds(key)
            if a['pose'] == 'work':
                frames, fps = frames_of('work', mode)
                bounds = actors.actor_bounds(key, (1, 13, 25, 37))
            add(key, a['lot'], a['pad'], 'robot', a['pose'], 'source-over', bounds, frames, fps,
                provider=a['provider'])
        elif a['kind'] == 'effect':
            frames, fps = frames_of('effect', mode)
            bounds = actors.actor_bounds(key, (1, 8, 14, 20, 24))
            add(key, a['lot'], a['pad'], 'effect', 'in', 'lighter', bounds, frames, fps)
        elif a['kind'] == 'stack':
            add(key, a['lot'], 'SM_Bay0', 'stack', str(a['count']), 'source-over', actors.actor_bounds(key))
        else:
            add(key, a['lot'], 'SM_Terminal', 'badge', 'on', 'source-over', actors.actor_bounds(key))
    for lot, info in cfg.LOTS.items():
        for key, rigs in info['machines'].items():
            objs = []
            for rig in rigs:
                objs += [o for o in ts.children_deep(ts.find(lot, rig)) if o.type == 'MESH']
            objs = list(dict.fromkeys(objs))
            assert objs, f'lot {lot}, machine {key}: the rigs move no mesh'
            frames, fps = frames_of('machine', mode)
            bounds = bounds_over_frames(objs, range(1, 241, 30))
            add(f'{lot}.Machine_{key}.loop', lot, f'Machine_{key}', 'machine', 'loop', 'source-over', bounds, frames,
                fps, rigs=list(rigs))
    fountain = cfg.FOUNTAIN
    frames, fps = frames_of('fountain', mode)
    add(f"{fountain['lot']}.Machine_{fountain['key']}.loop", fountain['lot'], f"Machine_{fountain['key']}", 'machine',
        'loop', 'source-over', water.water_bounds(), frames, fps, rigs=[])
    order = {k: i for i, k in enumerate(('status_lamp', 'light_bar', 'station_light', 'weather_light', 'line',
                                         'effect', 'robot', 'stack', 'badge', 'machine'))}
    entries.sort(key=lambda e: (order[e['kind']], e['id']))
    region_ids(entries)

    nodes = [dict(id=k, width=width, x=round(ts.to_pixel((*p, lines.Z1))[0], 1),
                  y=round(ts.to_pixel((*p, lines.Z1))[1], 1))
             for width in ('wide', 'thin') for k, p in sorted(graph.GRAPH['nodes'][width].items())]
    edges = [dict(id=e['id'], width=e['width'], a=e['a'], b=e['b'], length_m=e['length_m'])
             for e in graph.GRAPH['edges']]
    bends = [dict(id=b['id'], width=b['width'], node=b['node'], arms=b['arms']) for b in graph.GRAPH['bends']]
    surfaces = [dict(lot=lot, part='SM_Terminal_Display', quad=display_quad(ts.find(lot, 'SM_Terminal_Display')))
                for lot in cfg.LOTS]
    for (lot, part), board in parts.BOARDS.items():
        surfaces.append(dict(lot=lot, part=part, **board_edges(board)))
    anchors = []
    for lot, pads in [('Hub', cfg.HUB_PADS_OUT + cfg.HUB_PADS_IN)] + [(lot, ['SM_Pad0']) for lot in cfg.STATION_LOTS]:
        for pad in pads:
            c = actors.pad_target(lot, pad)
            x, y = ts.to_pixel(c)
            ex, ey = ts.to_pixel(c + Vector((1, 0, 0)))
            nx, ny = ts.to_pixel(c + Vector((0, 1, 0)))
            anchors.append(dict(lot=lot, part=pad, x=round(x, 1), y=round(y, 1),
                                east=[round(ex - x, 2), round(ey - y, 2)], north=[round(nx - x, 2), round(ny - y, 2)]))
    occluded = hidden_from_camera()
    settings = dict(mode=cfg.MODES[mode], lights=cfg.LIGHTS, dusk=cfg.DUSK, camera=cfg.CAMERA, fit=ts.FIT)
    spec = json.dumps(dict(entries=sorted(entries, key=lambda e: e['id']), settings=settings), sort_keys=True)
    PLAN.clear()
    PLAN.update(
        mode=mode, spec_hash=hashlib.sha256(spec.encode()).hexdigest(),
        canvas=dict(width=size[0], height=size[1]),
        camera=dict(azimuth=cfg.CAMERA['az'], elevation=cfg.CAMERA['el'], lens=cfg.CAMERA['lens'],
                    distance=ts.FIT['distance'], target=ts.FIT['target']),
        lots=[dict(id=lot, station=info['station'], name=info['name'])
              for lot, info in {**cfg.LOTS, **cfg.SCENERY_LOTS}.items()],
        providers=[dict(id=p, robot=r) for p, r in cfg.PROVIDERS],
        layers=entries, graph=dict(nodes=nodes, edges=edges, bends=bends), routes=graph.routes(),
        surfaces=surfaces, anchors=anchors, occluded=occluded)
    path = os.path.join(cfg.out_dir(mode), 'plan.json')
    with open(path + '.tmp', 'w') as f:
        json.dump(PLAN, f, indent=1)
    os.replace(path + '.tmp', path)


def check_plan(opts):
    size = canvas(opts['mode'])
    entries = PLAN['layers']
    ids = [e['id'] for e in entries]
    assert len(ids) == len(set(ids)), 'a layer id appears twice'
    low = 4 if opts['mode'] == 'dry' else 8
    for e in entries:
        x, y, w, h = e['rect']
        assert w >= low and h >= low, f"layer {e['id']}: the rect {e['rect']} is too small"
        assert x >= 0 and y >= 0 and x + w <= size[0] and y + h <= size[1], f"layer {e['id']}: outside the canvas"
        assert e['frames'] and e['region'], f"layer {e['id']}: no frames or no region"
    count = {}
    for e in entries:
        k = e['kind'] + ('.' + e['width'] if e['kind'] == 'line' else '')
        count[k] = count.get(k, 0) + 1
    lights = sum(len(v) for v in parts.STATION_LIGHTS.values())
    want = {'status_lamp': 15, 'light_bar': 15, 'line.wide': 70, 'line.thin': 33, 'effect': 9, 'robot': 115,
            'stack': 16, 'badge': 4, 'machine': sum(len(v['machines']) for v in cfg.LOTS.values()) + 1,
            'station_light': lights, 'weather_light': len(cfg.WEATHER_BALL['states'])}
    assert count == want, f'wrong layer counts: {count}, need {want}'
    assert len(PLAN['anchors']) == 15 and len(PLAN['surfaces']) == 6 + len(cfg.BOARDS), 'need 15 anchors and 8 surfaces'
    for s in PLAN['surfaces']:                           # each surface faces the camera: its top lies above its bottom
        low, high = (s['quad'][0], s['quad'][3]) if 'quad' in s else (s['bottom'][0], s['top'][0])
        assert high[1] < low[1] - 1, f"lot {s['lot']}, part {s['part']}: the surface does not face the camera"
