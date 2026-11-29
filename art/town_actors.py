"""Actors: the robots, the stacks, the badges, and the transport effects, each as a hidden copy at its place.

An actor is one collection named ACT_<key>. Its root hangs on an empty PLACE_<key>, so the keys on the
location of a root stay valid. The render step shows one actor at a time.

An actor that is hidden is parked far below the ground, where no ray of the camera and no light can reach
it. It is not switched off with hide_render, because a change of visibility makes Blender build the whole
render scene again, which costs five seconds for each crop. A move costs nothing.
"""
import os

import bpy
from mathutils import Vector

import town_config as cfg
import town_scene as ts

ACTORS = {}                    # key -> dict(collection, root, objects, kind, lot, ...)
_SOURCES = {}                  # (blend file, collection) -> the objects of the first actor made from it
PAD_RIM = 0.10                 # the rim of a transport pad ends this far above its floor
FILE_FLOOR = {cfg.ROBOTS_BLEND: 0.0, cfg.PROPS_BLEND: 0.9}     # height of the floor in each model file
POSES = ('ready', 'off', 'work')
PARK_DROP = 1000.0             # meters below its place where a hidden actor waits


def append_actor(blend, collection, key, lot, **info):
    """Make the hidden actor ACT_<key> from one collection of a model file. Returns its root.

    The first actor of a collection is appended from the file. Each later one is a copy of its objects that
    shares the meshes, the materials, and the actions, which keeps the scene small and the build fast."""
    source = _SOURCES.get((blend, collection))
    if source is None:
        before = set(bpy.data.objects)
        with bpy.data.libraries.load(os.path.join(cfg.BLENDER_ROOT, blend), link=False) as (src, dst):
            assert collection in src.collections, f'{blend} has no collection {collection}'
            dst.collections = [collection]
        col = dst.collections[0]
        col.name = f'ACT_{key}'
        new = list(set(bpy.data.objects) - before)
        _SOURCES[(blend, collection)] = list(new)
    else:
        col = bpy.data.collections.new(f'ACT_{key}')
        copies = {o: o.copy() for o in source}
        for o, c in copies.items():
            col.objects.link(c)
            inverse = o.matrix_parent_inverse.copy()
            c.parent = copies.get(o.parent)       # setting the parent resets the inverse matrix
            c.matrix_parent_inverse = inverse
        new = list(copies.values())
    ts.scene.collection.children.link(col)
    for o in new:
        o['actor'] = key
        ts.tag(o, lot)
    roots = [o for o in new if o.parent is None]
    assert len(roots) == 1, f'actor {key}: {len(roots)} roots in {collection}'
    ACTORS[key] = dict(collection=col, root=roots[0], objects=new, lot=lot, blend=blend, **info)
    return roots[0]


def put(root, target):
    """Hang the root on an empty so that the root stands at target. The keys on its location stay valid."""
    key = root['actor']
    place = bpy.data.objects.new(f'PLACE_{key}', None)
    place.location = Vector(target) - root.location
    ACTORS[key]['collection'].objects.link(place)
    place['actor'] = key
    ts.tag(place, root['lot'])
    root.parent = place
    root.matrix_parent_inverse.identity()
    ACTORS[key].update(place=place, home_z=place.location.z)
    return place


def pad_target(lot, pad):
    """Center of a pad in x and y, and the height of its floor."""
    lo, hi = ts.world_bounds([ts.find(lot, pad)])
    return Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z - PAD_RIM))


def on_pad(blend, collection, key, lot, pad, **info):
    """Place an actor on a pad: its floor in the model file meets the floor of the town pad."""
    root = append_actor(blend, collection, key, lot, pad=pad, **info)
    target = pad_target(lot, pad)
    target.z += root.location.z - FILE_FLOOR[blend]
    put(root, target)


def build_actors(opts):
    """Stage actors: every robot place, effect, stack, and badge of the layer set, all hidden."""
    bpy.context.view_layer.update()
    for provider, robot in cfg.PROVIDERS:
        places = [('Hub', p, 'ready') for p in cfg.HUB_PADS_OUT + cfg.HUB_PADS_IN]
        places += [('Hub', p, 'off') for p in cfg.HUB_PADS_IN]
        for lot in cfg.ROBOT_LOTS:
            places += [(lot, 'SM_Pad0', 'ready'), (lot, 'SM_Pad0', 'work')]
        for lot, pad, pose in places:
            on_pad(cfg.ROBOTS_BLEND, f'COL_{robot}_{pose.capitalize()}', f'{lot}.{pad}.{provider}.{pose}', lot, pad,
                   kind='robot', provider=provider, pose=pose)
    for lot, pad in [('Hub', p) for p in cfg.HUB_PADS_OUT] + [(lot, 'SM_Pad0') for lot in cfg.ROBOT_LOTS]:
        on_pad(cfg.PROPS_BLEND, 'COL_Prop_TransportEffect', f'{lot}.{pad}.effect', lot, pad, kind='effect')
    for lot in cfg.ROBOT_LOTS:
        lo, hi = ts.world_bounds([ts.find(lot, 'SM_Bay0_Surface')])
        for n, collection in cfg.STACKS.items():
            root = append_actor(cfg.PROPS_BLEND, collection, f'{lot}.SM_Bay0.stack{n}', lot, kind='stack', count=n)
            put(root, ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, root.location.z))
        dlo, dhi = ts.world_bounds([ts.find(lot, 'SM_Terminal_Display')])
        key = f'{lot}.SM_Terminal.badge'
        root = append_actor(cfg.PROPS_BLEND, 'COL_Prop_BackupBadge', key, lot, kind='badge')
        bpy.context.view_layer.update()
        blo, bhi = ts.world_bounds(ACTORS[key]['objects'])      # still at its place in the model file
        target = Vector((dhi.x - 0.15, dlo.y - 0.12, dhi.z - 0.10))
        ACTORS[key]['target'] = tuple(target)
        put(root, root.location + target - (blo + bhi) / 2)
    hide_actors()
    bpy.context.view_layer.update()


def show_actor(key):
    a = ACTORS[key]
    a['place'].location.z = a['home_z']


def hide_actor(key):
    a = ACTORS[key]
    a['place'].location.z = a['home_z'] - PARK_DROP


def hide_actors():
    for key in ACTORS:
        hide_actor(key)


def is_hidden(key):
    a = ACTORS[key]
    return abs(a['place'].location.z - (a['home_z'] - PARK_DROP)) < 0.01


def actor_bounds(key, frames=(1,)):
    """World bounds of an actor at its place, over the given frames. The actor is parked again after."""
    a = ACTORS[key]
    scene = ts.scene
    show_actor(key)
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for f in frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        p, q = ts.world_bounds(a['objects'])
        for i in range(3):
            lo[i], hi[i] = min(lo[i], p[i]), max(hi[i], q[i])
    hide_actor(key)
    if scene.frame_current != 1:
        scene.frame_set(1)
    return lo, hi


def check_actors(opts):
    assert len(ACTORS) == 144, f'need 144 actors, have {len(ACTORS)}'
    kinds = {}
    for key, a in ACTORS.items():
        assert is_hidden(key) and not a['collection'].hide_render, f'actor {key} is not parked'
        kinds[a['kind']] = kinds.get(a['kind'], 0) + 1
    assert kinds == dict(robot=115, effect=9, stack=16, badge=4), f'wrong actor counts {kinds}'
    for key, a in ACTORS.items():
        lo, hi = actor_bounds(key)
        assert is_hidden(key), f'actor {key} is not parked after the bounds were taken'
        mid = (lo + hi) / 2
        if a['kind'] in ('robot', 'effect'):
            plo, phi = ts.world_bounds([ts.find(a['lot'], a['pad'])])
            pc = (plo + phi) / 2
            limit = 0.5 if a['kind'] == 'robot' else 0.1
            assert abs(mid.x - pc.x) <= limit and abs(mid.y - pc.y) <= limit, \
                f"lot {a['lot']}, actor {key}: {abs(mid.x - pc.x):.2f}, {abs(mid.y - pc.y):.2f} m from the pad center"
            assert phi.z - 0.12 <= lo.z <= phi.z + 0.30, \
                f"lot {a['lot']}, actor {key}: lowest point {lo.z:.3f}, pad top {phi.z:.3f}"
        elif a['kind'] == 'stack':
            slo, shi = ts.world_bounds([ts.find(a['lot'], 'SM_Bay0_Surface')])
            assert slo.x <= lo.x and hi.x <= shi.x and slo.y <= lo.y and hi.y <= shi.y, \
                f"lot {a['lot']}, actor {key}: the stack leaves the bay"
            assert abs(lo.z - slo.z) <= 0.02, f"lot {a['lot']}, actor {key}: the stack does not stand on the bay"
        else:
            assert (mid - Vector(a['target'])).length <= 0.3, f"lot {a['lot']}, actor {key}: the badge is off its place"
