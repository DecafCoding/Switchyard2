"""Render step: the base picture and, for each layer, the crop with the part off and the crop with it on.

The run keeps a manifest of the finished files, so it can stop at a time limit and continue on the next
call. With --check-state it renders one full picture of a named scene state and no layer.
"""
import fnmatch
import json
import os
import shutil
import struct
import time

import bpy

import layer_plan as plan
import town_actors as actors
import town_config as cfg
import town_lines as lines
import town_parts as parts
import town_scene as ts
import town_water as water

_undo = []                     # what the last apply() changed, as functions that put it back
RESULT = {}


def border_of(rect, size):
    """The one conversion from a pixel rect (top left origin) to a Blender border (bottom left, 0 to 1).

    A quarter pixel is added to each side, so the whole pixel that Blender takes is the wanted one."""
    x, y, w, h = rect
    return ((x + 0.25) / size[0], (x + w + 0.25) / size[0],
            (size[1] - (y + h) + 0.25) / size[1], (size[1] - y + 0.25) / size[1])


def png_size(path):
    """(width, height) from the header of a PNG file. Loading the file in Blender would cost a scene rebuild."""
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != b'\x89PNG\r\n\x1a\n':
        raise SystemExit(f'{path} is not a PNG file')
    return struct.unpack('>II', head[16:24])


def render_rect(rect, path):
    """Render one crop, or the full frame with rect = None, and check the size of the file."""
    r = ts.scene.render
    size = (r.resolution_x, r.resolution_y)
    if rect is None:
        r.use_border = r.use_crop_to_border = False
        want = size
    else:
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = border_of(rect, size)
        want = (rect[2], rect[3])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    got = png_size(path)
    if got != want:
        raise SystemExit(f'{path}: the render has {got[0]} by {got[1]} pixels, the plan says {want[0]} by {want[1]}')
    print('RENDERED', path, flush=True)


def set_state(entry):
    """Set the one state of a layer in the scene and remember how to undo it."""
    kind, lot = entry['kind'], entry['lot']
    if kind in ('status_lamp', 'light_bar'):
        ob = (parts.BEACONS if kind == 'status_lamp' else parts.LIGHT_BARS)[lot]
        parts.set_lamp(ob, cfg.LIGHTS[entry['state']], cfg.LIGHTS['beacon' if kind == 'status_lamp' else 'light_bar'])
        _undo.append(lambda: parts.set_lamp(ob, (1.0, 1.0, 1.0), 0.0))
    elif kind == 'weather_light':
        ob = parts.WEATHER['ball']
        parts.set_weather(ob, entry['state'])
        _undo.append(lambda: parts.set_weather(ob, None))
    elif kind == 'station_light':
        ob = next(o for o in parts.STATION_LIGHTS[lot] if o['part'] == entry['part'])
        parts.set_station_light(ob, True)
        _undo.append(lambda: parts.set_station_light(ob, False))
    elif kind == 'line':
        ob = lines.STRIPS[(entry['width'], entry['edge'])]
        lines.set_line(ob, cfg.LIGHTS['line_' + entry['state']])
        _undo.append(lambda: lines.hide_line(ob))
    elif kind in ('robot', 'effect', 'stack', 'badge'):
        actors.show_actor(entry['id'])
        _undo.append(lambda: actors.hide_actor(entry['id']))
    elif kind != 'machine':
        raise SystemExit(f"layer {entry['id']}: unknown kind {kind}")


def base_state(frame=1):
    """Undo the state of the last layer and set the frame."""
    while _undo:
        _undo.pop()()
    if ts.scene.frame_current != frame:
        ts.scene.frame_set(frame)


def apply(entry, frame):
    """The base state, then the frame and the one state of this layer."""
    base_state(frame)
    set_state(entry)


def curves_of(objects):
    for o in objects:
        if o.animation_data and o.animation_data.action:
            for layer in o.animation_data.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        yield from bag.fcurves


def machine_objects(entry=None):
    """The animated objects of one machine layer, or of every machine of the town."""
    if entry is None:
        return [o for o in ts.scene.objects if o.get('lot') in cfg.LAYOUT and 'actor' not in o]
    if entry['lot'] == cfg.FOUNTAIN['lot']:
        return list(water.WATER)
    objects = []
    for rig in entry['rigs']:
        objects += ts.children_deep(ts.find(entry['lot'], rig))
    return objects


def freeze_machines(moving=None):
    """Hold every machine in its pose of frame 1, except the one machine of the layer `moving`.

    A robot at work and a transport effect use later frames of the scene. Without this, the dish that turns
    behind them would become a part of their layer. In the same way, a machine loop holds only its own
    machine, and not the one that turns next to it."""
    ts.scene.frame_set(1)
    for fc in curves_of(machine_objects()):
        fc.mute = True
    if moving is not None:
        for fc in curves_of(machine_objects(moving)):
            fc.mute = False
    ts.scene.frame_set(1)


def release_machines():
    ts.scene.frame_set(1)
    for fc in curves_of(machine_objects()):
        fc.mute = False
    ts.scene.frame_set(1)


def raw_dir(mode):
    return os.path.join(cfg.out_dir(mode), 'raw')


def load_manifest(mode, spec_hash):
    """The finished files of this plan. A manifest of another plan clears raw/ and starts again."""
    path = os.path.join(cfg.out_dir(mode), 'manifest.json')
    if os.path.isfile(path):
        with open(path) as f:
            data = json.load(f)
        if data.get('spec_hash') == spec_hash:
            return set(data['files'])
        print('RENDER RESTART the plan changed', flush=True)
    shutil.rmtree(raw_dir(mode), ignore_errors=True)
    return set()


def save_manifest(mode, spec_hash, files):
    path = os.path.join(cfg.out_dir(mode), 'manifest.json')
    with open(path + '.tmp', 'w') as f:
        json.dump(dict(spec_hash=spec_hash, files=sorted(files)), f)
    os.replace(path + '.tmp', path)


def render_check_state(opts):
    """Render one full picture with every layer state of a named check state."""
    name = opts['check_state']
    states = cfg.CHECK_STATES
    if name not in states:
        raise SystemExit(f'--check-state must be one of {", ".join(states)}')
    by_id = {e['id']: e for e in plan.PLAN['layers']}
    parts.reset_parts()
    actors.hide_actors()
    _undo.clear()
    ts.scene.frame_set(1)
    for layer_id, index in states[name]:
        if layer_id not in by_id:
            raise SystemExit(f'check state {name}: no layer {layer_id}')
        entry = by_id[layer_id]
        if entry['frames'][index] != 1:
            raise SystemExit(f'check state {name}: layer {layer_id} must use the first frame')
        set_state(entry)
    render_rect(None, os.path.join(cfg.out_dir(opts['mode']), 'check', f'{name}.png'))
    base_state()


def run_render(opts):
    """Stage render: the base picture, the off crop of each region, and the on crops of each layer."""
    if opts['check_state']:
        return render_check_state(opts)
    mode = opts['mode']
    spec_hash = plan.PLAN['spec_hash']
    done = load_manifest(mode, spec_hash)
    raw = raw_dir(mode)
    layers = [e for e in plan.PLAN['layers'] if not opts['only'] or fnmatch.fnmatchcase(e['id'], opts['only'])]
    if opts['only'] and not layers:
        raise SystemExit(f"--only {opts['only']!r} matches no layer")
    layers.sort(key=lambda e: (e['kind'] == 'machine', e['region'], e['id']))      # the machine loops come last
    jobs = [('base.png', None, None, 1)]
    seen = set()
    for e in layers:
        if e['region'] not in seen:
            seen.add(e['region'])
            jobs.append((f"off/{e['region']}.png", e['rect'], None, 1))
        for frame in e['frames']:
            jobs.append((f"on/{e['id']}/{frame}.png", e['rect'], e, frame))
    todo = [j for j in jobs if not (j[0] in done and os.path.isfile(os.path.join(raw, j[0])))]
    limit = opts['budget_minutes'] * 60 if opts['budget_minutes'] else None
    parts.reset_parts()
    actors.hide_actors()
    _undo.clear()
    count = len(jobs) - len(todo)
    RESULT.update(total=len(jobs), done=count, partial=False)
    print(f'RENDER START {count}/{len(jobs)}', flush=True)       # a pass that dies leaves this as the last line
    held = 'none'                                               # which machine moves: none yet, '' or a layer id
    for rel, rect, entry, frame in todo:
        if limit is not None and time.time() - opts['start'] > limit:
            RESULT['partial'] = True
            break
        moving = entry['id'] if entry is not None and entry['kind'] == 'machine' else ''
        if held != moving:
            base_state(1)
            held = moving
            freeze_machines(entry if moving else None)
        if entry is None:
            base_state(1)
        else:
            apply(entry, frame)
        render_rect(rect, os.path.join(raw, rel))
        done.add(rel)
        save_manifest(mode, spec_hash, done)
        count += 1
        RESULT['done'] = count
    base_state()
    release_machines()
    if RESULT['partial']:
        print(f"RENDER PARTIAL {RESULT['done']}/{RESULT['total']}", flush=True)
    else:
        print(f"RENDER DONE {RESULT['total']}", flush=True)


def check_render(opts):
    if opts['check_state']:
        path = os.path.join(cfg.out_dir(opts['mode']), 'check', f"{opts['check_state']}.png")
        assert os.path.getsize(path) > 0, f'{path} is empty'
        return
    assert os.path.getsize(os.path.join(raw_dir(opts['mode']), 'base.png')) > 0, 'the base picture is empty'
    assert RESULT['partial'] or RESULT['done'] == RESULT['total'], 'the run ended early without a time limit'
