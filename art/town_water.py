"""Running water for the park fountain: a jet, falling drops, overflow streams, and ripples, as one short loop.

The model of the park has still water only. This module adds the moving water in the scene of the run. Each
frame of the loop is one mesh object. Every object waits far below the ground and comes up for its own
frame only, by keys on its height. So the loop is seamless, and a mute of those keys holds the water still.
"""
from math import cos, pi, sin

import bmesh
import bpy
from mathutils import Matrix, Vector

import town_config as cfg
import town_scene as ts

WATER = []                     # the frame objects, in frame order
PARK_Z = -1000.0
JET_HEIGHT = 0.95
ARCS, ARC_DROPS = 8, 6
STREAMS, STREAM_DROPS = 12, 5


def water_material():
    """Pale blue water that still reads at dusk: a little light of its own, as the weak lamps of the park."""
    mat = ts.kit.mat('MAT_Code_Fountain_Water', (0.55, 0.78, 0.92), 0.0, 0.12, emit=(0.45, 0.72, 1.0), estr=0.45)
    return mat


def ball(bm, center, radius):
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius, matrix=Matrix.Translation(center))


def tube(bm, points, radius):
    """A thin run of water along a list of points."""
    for a, b in zip(points, points[1:]):
        d = b - a
        if d.length < 1e-6:
            continue
        m = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=radius, radius2=radius, depth=d.length, matrix=m)


def ring(bm, center, radius, width, segments=40):
    """A flat ripple ring on a water surface."""
    inner, outer = max(radius - width / 2, 0.01), radius + width / 2
    a = [bm.verts.new(center + Vector((inner * cos(2 * pi * i / segments), inner * sin(2 * pi * i / segments), 0)))
         for i in range(segments)]
    b = [bm.verts.new(center + Vector((outer * cos(2 * pi * i / segments), outer * sin(2 * pi * i / segments), 0)))
         for i in range(segments)]
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((a[i], a[j], b[j], b[i]))


def frame_mesh(name, t, shape):
    """The water at the time t of the loop, from 0 to 1."""
    c, top, bowl_z, bowl_r, basin_z, basin_r = (shape[k] for k in ('center', 'top', 'bowl_z', 'bowl_r', 'basin_z',
                                                                    'basin_r'))
    bm = bmesh.new()
    jet_top = top + JET_HEIGHT + 0.06 * sin(2 * pi * t)
    apex = Vector((c.x, c.y, jet_top))
    m = Matrix.Translation(Vector((c.x, c.y, (top + jet_top) / 2)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.05, radius2=0.022, depth=jet_top - top, matrix=m)
    ball(bm, apex, 0.07 + 0.012 * sin(4 * pi * t))
    land = 0.62 * bowl_r
    for i in range(ARCS):                                # drops fall from the jet into the bowl
        ang = 2 * pi * (i + 0.5) / ARCS
        way = Vector((cos(ang), sin(ang), 0))

        def arc(s):
            return apex + way * (land * s) + Vector((0, 0, 0.7 * s - (0.7 + jet_top - bowl_z) * s * s))

        tube(bm, [arc(k / 10) for k in range(11)], 0.012)
        for k in range(ARC_DROPS):
            s = (k + t) / ARC_DROPS
            ball(bm, arc(s), 0.03 + 0.02 * s)
    for i in range(STREAMS):                             # the bowl runs over into the basin
        ang = 2 * pi * i / STREAMS
        way = Vector((cos(ang), sin(ang), 0))

        def fall(s):
            return Vector((c.x, c.y, 0)) + way * (bowl_r + 0.03 + 0.14 * s) + \
                Vector((0, 0, bowl_z + 0.03 - (bowl_z + 0.03 - basin_z) * s * s))

        tube(bm, [fall(k / 8) for k in range(9)], 0.022)
        for k in range(STREAM_DROPS):
            s = (k + t) / STREAM_DROPS
            ball(bm, fall(s), 0.035 + 0.015 * s)
    for k in range(2):                                   # ripples in the bowl
        u = (k + t) / 2
        ring(bm, Vector((c.x, c.y, bowl_z + 0.004)), land * 0.4 + u * (bowl_r * 0.95 - land * 0.4), 0.05 * (1 - u) + 0.008,
             24)
    start = bowl_r + 0.17
    for k in range(3):                                   # ripples in the basin
        u = (k + t) / 3
        ring(bm, Vector((c.x, c.y, basin_z + 0.004)), start + u * (basin_r * 0.97 - start), 0.07 * (1 - u) + 0.01)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    return me


def constant(ob):
    for layer in ob.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = 'CONSTANT'


def build_water():
    """Make one water object for each frame of the loop and key each to show on its own frame."""
    f = cfg.FOUNTAIN
    lot, frames = f['lot'], f['loop_frames']
    wlo, whi = ts.world_bounds([ts.find(lot, f['water'])])
    blo, bhi = ts.world_bounds([ts.find(lot, f['bowl'])])
    top = ts.world_bounds([ts.find(lot, f['finial'])])[1].z
    shape = dict(center=(wlo + whi) / 2, top=top - 0.03, bowl_z=bhi.z, bowl_r=(bhi.x - blo.x) / 2 + 0.12,
                 basin_z=whi.z, basin_r=(whi.x - wlo.x) / 2)
    col = bpy.data.collections.new('COL_Fountain_Water')
    ts.scene.collection.children.link(col)
    mat = water_material()
    for i in range(frames):
        name = f'SM_Fountain_Water_F{i + 1:02d}'
        ob = bpy.data.objects.new(name, frame_mesh(name, i / frames, shape))
        ob.data.materials.append(mat)
        col.objects.link(ob)
        ts.tag(ob, lot, part=name, water=i + 1)
        for frame, z in ((1, PARK_Z), (i + 1, 0.0), (i + 2, PARK_Z)):
            if frame == 1 and i == 0 and z == PARK_Z:
                continue
            if frame > frames:
                continue
            ob.location.z = z
            ob.keyframe_insert('location', index=2, frame=frame)
        constant(ob)
        WATER.append(ob)
    ts.scene.frame_set(1)
    bpy.context.view_layer.update()


def water_bounds():
    """World bounds of the water over the whole loop, with each frame object at its place."""
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for ob in WATER:
        for corner in ob.bound_box:
            for i in range(3):
                lo[i], hi[i] = min(lo[i], corner[i]), max(hi[i], corner[i])
    return lo, hi


def check_water():
    f = cfg.FOUNTAIN
    assert len(WATER) == f['loop_frames'], f"lot {f['lot']}: need {f['loop_frames']} water frames, have {len(WATER)}"
    shown = [o for o in WATER if abs(o.location.z) < 1e-3]
    assert shown == [WATER[0]], f"lot {f['lot']}: at frame 1 only the first water frame may show"
    lo, hi = water_bounds()
    blo, bhi = ts.world_bounds([ts.find(f['lot'], 'SM_Park_Fountain_Basin')])
    assert blo.x <= lo.x and hi.x <= bhi.x and blo.y <= lo.y and hi.y <= bhi.y, \
        f"lot {f['lot']}: the water leaves the basin of the fountain"
