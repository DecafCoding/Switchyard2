"""Lit strips: one glowing strip for each edge and each bend of the line graph, just above the glass.

The glass strip of a street piece is one object for the whole piece, so code could light only whole
pieces. These strips let it light the exact part between the hub and one station.

A strip that is off is parked inside the road slab with no light. It is not switched off with hide_render,
because a change of visibility makes Blender build the whole render scene again, which costs five seconds
for each crop. A move costs nothing.
"""
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import town_config as cfg
import town_graph as graph
import town_parts as parts
import town_scene as ts

sp = ts.sp
kit = ts.kit
STRIPS = {}                    # (width, id) -> object
PARK_Z = -0.6                  # a strip that is off waits inside the road slab, dark and out of sight
# The glass of a street piece is a stack of paths, each 1.2 mm above the one before, up to 38 mm above the road
# on the hub front. A strip lies above the highest of them and below the top of the steel bars at 45 mm.
Z0, Z1 = sp.RZ + 0.0385, sp.RZ + 0.040
STEP = 0.5                     # meters between the points of a center line


def strip_name(width, item_id):
    return f'SM_Lit_{width.capitalize()}_{item_id}'


def curve_only(points, radius):
    """The rounded turn of a three point path, without its straight ends."""
    path = sp.fillet(points, radius)
    return path[1:-1]


def center_line(item):
    """Points of the center line of an edge or a bend, one for each STEP, as (x, y) tuples."""
    if 'node' in item:
        pts = [Vector((p.x, p.y)) for p in curve_only(item['points'], item['radius'])]
    else:
        pts = [Vector(p) for p in item['points']]
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(round((b - a).length / STEP)))
        out += [a.lerp(b, k / n) for k in range(1, n + 1)]
    return [(p.x, p.y) for p in out]


def surfaces(width):
    """The glass objects and the lot channels that a strip of this width can lie on."""
    kind = 'Glass' + width.capitalize()
    out = []
    for o in ts.scene.objects:
        part = o.get('part', '')
        if o.get('lot') == 'Street' and part.endswith(kind):
            out.append(o)
        elif part.startswith('SM_Platform_Channel') and part[len('SM_Platform_Channel'):].isdigit():
            n = int(part[len('SM_Platform_Channel'):])
            lot = o['lot']
            wide = lot == 'Hub' or n == 0
            if lot in cfg.LOTS and wide == (width == 'wide'):
                out.append(o)
    return out


def cover_name(ob):
    return f"{ob['piece']}/{ob['part']}" if ob['lot'] == 'Street' else f"{ob['lot']}/{ob['part']}"


def merge(ob, other):
    """Move the mesh of other into ob and remove other. Both stand at the world origin."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.from_mesh(other.data)
    bm.to_mesh(ob.data)
    bm.free()
    bpy.data.objects.remove(other)


def resample(line, count):
    """count points at even steps along a polyline of (x, y) tuples."""
    pts = [Vector(p) for p in line]
    lengths = [(b - a).length for a, b in zip(pts, pts[1:])]
    total = sum(lengths)
    out = []
    for k in range(count):
        d = total * k / (count - 1)
        for a, b, ln in zip(pts, pts[1:], lengths):
            if d <= ln or (a, b) == (pts[-2], pts[-1]):
                out.append(tuple(a.lerp(b, min(1.0, d / max(ln, 1e-9)))))
                break
            d -= ln
    return out


def add_top_face(ob, source, lift):
    """Add a copy of the top face of the bounds of source to the mesh of ob, lifted by lift."""
    lo, hi = ts.world_bounds([source])
    z = hi.z + lift
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.new([bm.verts.new(p) for p in ((lo.x, lo.y, z), (hi.x, lo.y, z), (hi.x, hi.y, z), (lo.x, hi.y, z))])
    bm.to_mesh(ob.data)
    bm.free()


def near_path(point, line, limit):
    """True when the (x, y) point lies within limit of the polyline."""
    p = Vector(point)
    for a, b in zip(line, line[1:]):
        a, b = Vector(a), Vector(b)
        d = b - a
        t = max(0.0, min(1.0, (p - a).dot(d) / max(d.length_squared, 1e-12)))
        if (a + d * t - p).length <= limit:
            return True
    return False


def build_lines(opts):
    """Stage lines: build the strips, note what each covers, and hide them."""
    kit.col('COL_Lines')
    bpy.context.view_layer.update()
    bridges = [o for o in ts.scene.objects if o.get('lot') == 'Street' and 'GlassThinBridge' in o.get('part', '')]
    for width in ('wide', 'thin'):
        w = cfg.LINE_WIDTH_M[width]
        for item in graph.items(width):
            name = strip_name(width, item['id'])
            mat = kit.mat(f"MAT_Code_Line_{width.capitalize()}_{item['id']}", (0.0, 0.0, 0.0), 0.0, 0.5,
                          emit=cfg.LIGHTS['line_blue'], estr=cfg.LIGHTS['line'])
            if 'node' in item:                                   # a bend: only the rounded turn
                ob = sp.strip(name, [curve_only(item['points'], item['radius'])], w, Z0, Z1 + 0.0006, mat)
            elif item['kind'] == 'branch':                       # two curves, the straight part, the lot part
                (x, y), (_, edge_y), (_, y_end) = item['points']
                paths = [sp.fillet(c, item['radius']) for c in item['curves']]
                paths.append([Vector((x, y, 0)), Vector((x, edge_y, 0))])
                ob = sp.strip(name, paths, w, Z0, Z1, mat)
                channel = ts.find(item['lot'], f"SM_Platform_Channel{item['channel']}")
                lo, hi = ts.world_bounds([channel])
                assert abs((lo.x + hi.x) / 2 - x) < 0.01 and abs(hi.y - y_end) < 0.01 and abs(lo.y - edge_y) < 0.01, \
                    f"lot {item['lot']}, part {channel['part']}: the graph does not match the channel {lo} {hi}"
                lot_part = sp.strip(name + '_Lot', [[Vector((x, lo.y, 0)), Vector((x, hi.y, 0))]],
                                    (hi.x - lo.x) - 0.1, Z0, Z1, mat)
                merge(ob, lot_part)
            else:
                ob = sp.strip(name, [[Vector((*p, 0)) for p in item['points']]], w, Z0, Z1, mat)
            covers = []
            if width == 'thin':
                line = center_line(item)
                for b in bridges:
                    lo, hi = ts.world_bounds([b])
                    if near_path(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2), line, 0.2):
                        add_top_face(ob, b, 0.002)
                        covers.append(cover_name(b))
            ts.tag(ob, 'Street', part=name, edge=item['id'], width=width)
            ob['covers'] = covers
            STRIPS[(width, item['id'])] = ob
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for width in ('wide', 'thin'):                               # what each strip lies on
        below = []
        for s in surfaces(width):
            lo, hi = ts.world_bounds([s])
            below.append((s, lo, hi, BVHTree.FromObject(s, dg), s.matrix_world.inverted()))
        for item in graph.items(width):
            ob = STRIPS[(width, item['id'])]
            hits, worst = {}, 0.0
            line = center_line(item)
            line = resample(line, max(20, len(line)))
            for x, y in line:
                best = None
                for s, lo, hi, tree, inv in below:
                    if not (lo.x - 0.01 <= x <= hi.x + 0.01 and lo.y - 0.01 <= y <= hi.y + 0.01):
                        continue
                    hit = tree.ray_cast(inv @ Vector((x, y, Z0 + 0.5)), Vector((0, 0, -1)))
                    if hit[0] is not None:
                        gap = abs(Z0 - (s.matrix_world @ hit[0]).z)
                        if best is None or gap < best[0]:
                            best = (gap, s)
                if best is None:
                    worst = 9.0
                else:
                    worst = max(worst, best[0])
                    hits[cover_name(best[1])] = True
            ob['gap'] = worst
            ob['samples'] = len(line)
            ob['covers'] = sorted(hits) + list(ob['covers'])
    parts.RESET_HOOKS.append(hide_lines)
    hide_lines()
    bpy.context.view_layer.update()


def set_line(ob, color):
    """Show a strip with this color at the line strength."""
    col, power = parts.emission(ob)
    col.default_value = (*color, 1.0)
    power.default_value = cfg.LIGHTS['line']
    ob.location.z = 0.0


def hide_line(ob):
    """Park a strip inside the road slab and put its light off."""
    parts.emission(ob)[1].default_value = 0.0
    ob.location.z = PARK_Z


def is_hidden(ob):
    return abs(ob.location.z - PARK_Z) < 1e-4 and parts.emission(ob)[1].default_value == 0.0


def lit_bounds(ob):
    """World bounds of a strip at the height where it is lit."""
    lo, hi = ts.world_bounds([ob])
    lift = Vector((0, 0, -ob.matrix_world.translation.z))
    return lo + lift, hi + lift


def hide_lines():
    for ob in STRIPS.values():
        hide_line(ob)


def check_lines(opts):
    count = {w: len([k for k in STRIPS if k[0] == w]) for w in ('wide', 'thin')}
    assert count == {'wide': 35, 'thin': 33}, f'need 35 wide and 33 thin strips, have {count}'
    covered = set()
    for (width, item_id), ob in STRIPS.items():
        assert is_hidden(ob), f'strip {ob.name} is not hidden'
        assert len(ob['covers']) >= 1, f'strip {ob.name} lies on no glass and no channel'
        assert ob['samples'] >= 2 and ob['gap'] <= 0.06, \
            f"strip {ob.name}: {ob['gap']:.3f} m from the glass below it, the limit is 0.06 m"
        covered.update(ob['covers'])
    for width in ('wide', 'thin'):
        for s in surfaces(width):
            if s['lot'] == 'Street':
                lo, hi = ts.world_bounds([s])
                if not cfg.TOWN_X[0] <= (lo.x + hi.x) / 2 <= cfg.TOWN_X[1]:
                    continue
            assert cover_name(s) in covered, f'no strip covers {cover_name(s)}'
