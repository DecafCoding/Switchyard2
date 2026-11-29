"""Line graph of the town: the nodes, the edges, and the bends of the wide and the thin line network.

Plain Python with no bpy. All positions are world meters on the ground. The wide network carries the robot
lines and the thin network carries the data lines. An edge is one straight run between two nodes. A bend is
the rounded turn between two arms of a junction.
"""
import heapq
import math

from town_config import G, LAYOUT, LOWER, NS_COLS, UPPER

# Copied from /mnt/storage/Blender/streets/scripts/street_parts.py: WN, TN, HALF, LOT_WIDE_X, LOT_THIN_X,
# HUB_WIDE_X, and the bend sizes of network() and front_piece().
NODE_OFFSET = {'wide': (-0.9, 0.9), 'thin': (0.9, -0.9)}      # from the center of a street square
HALF = 3.0                                                    # half the width of a street
LOT_WIDE_X = 3.6                                              # from the left edge of a lot base
LOT_THIN_X = 11.2
HUB_WIDE_X = [5.6 + 5.6 * (i + .5) + 0.5 for i in range(5)]
CURVE_REACH = {'wide': 1.2, 'thin': 1.0}                      # where a branch curve leaves the street line
JUNCTION_RADIUS = {'wide': 0.75, 'thin': 0.6}
BRANCH_RADIUS = {'wide': 0.5, 'thin': 0.45}
# Copied from /mnt/storage/Blender/shared/town_kit.py, conduit(): how far a slot runs into a lot.
CHANNEL_DEPTH = {'station_wide': 1.0, 'hub_wide': 2.0, 'thin': 5.7}
X_WEST, X_EAST = -60.0, 150.0                                 # the thin lines leave the picture here
ARMS = dict(N=(0, 1), E=(1, 0), S=(0, -1), W=(-1, 0))
STREET_LOTS = {LOWER: ('Nimbus', 'Comet', 'News'), UPPER: ('Hub', 'Paradox', 'Agency')}


def _row_y(width, row):
    return row * G + HALF + NODE_OFFSET[width][1]


def _col_x(width, col):
    return col * G + HALF + NODE_OFFSET[width][0]


def _length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def build():
    """Return the whole graph: {'nodes': {width: {id: (x, y)}}, 'edges': [...], 'bends': [...]}."""
    nodes = {'wide': {}, 'thin': {}}
    edges, bends = [], []

    def edge(width, a, b, kind='street', **extra):
        pa, pb = nodes[width][a], nodes[width][b]
        points = extra.pop('points', [pa, pb])
        edges.append(dict(id=f'{a}-{b}', width=width, a=a, b=b, kind=kind, points=points,
                          radius=extra.pop('radius', 0.0), length_m=round(_length(points), 3), **extra))

    for width in ('wide', 'thin'):
        for col in NS_COLS:
            for row in (LOWER, UPPER):
                nodes[width][f'J_c{col}r{row}'] = (_col_x(width, col), _row_y(width, row))

    # The points where a branch leaves its street, and the far end of each branch.
    branch = {'wide': {LOWER: [], UPPER: []}, 'thin': {LOWER: [], UPPER: []}}
    for row, lots in STREET_LOTS.items():
        for lot in lots:
            gx, gy = LAYOUT[lot][2], LAYOUT[lot][3]
            x0, front = gx * G, gy * G
            if lot == 'Hub':
                for i, hx in enumerate(HUB_WIDE_X):
                    branch['wide'][row].append((f'Hub{i}', x0 + hx, front + CHANNEL_DEPTH['hub_wide']))
            else:
                branch['wide'][row].append((lot, x0 + LOT_WIDE_X, front + CHANNEL_DEPTH['station_wide']))
                branch['thin'][row].append((lot, x0 + LOT_THIN_X, front + CHANNEL_DEPTH['thin']))
    for width, tail in (('wide', 'P'), ('thin', 'D')):
        for row in (LOWER, UPPER):
            for name, x, y_end in branch[width][row]:
                nodes[width][f'B_{name}'] = (x, _row_y(width, row))
                nodes[width][f'{tail}_{name}'] = (x, y_end)
    for row in (LOWER, UPPER):
        nodes['thin'][f'X_W{row}'] = (X_WEST, _row_y('thin', row))
        nodes['thin'][f'X_E{row}'] = (X_EAST, _row_y('thin', row))

    for width, tail in (('wide', 'P'), ('thin', 'D')):
        # The two streets that run from left to right: the nodes in order of x.
        for row in (LOWER, UPPER):
            y = _row_y(width, row)
            chain = sorted((k for k, p in nodes[width].items() if abs(p[1] - y) < 1e-6 and k[0] in 'JBX'),
                           key=lambda k: nodes[width][k][0])
            for a, b in zip(chain, chain[1:]):
                edge(width, a, b)
        # The three streets that run from front to back.
        for col in NS_COLS:
            edge(width, f'J_c{col}r{LOWER}', f'J_c{col}r{UPPER}')
        # The branches into the lots. A branch holds the two curves that join it to the street line.
        for row in (LOWER, UPPER):
            edge_y = row * G + 2 * HALF
            for name, x, y_end in branch[width][row]:
                y = _row_y(width, row)
                reach = CURVE_REACH[width]
                curves = [[(x - reach, y), (x, y), (x, edge_y)], [(x + reach, y), (x, y), (x, edge_y)]]
                edge(width, f'B_{name}', f'{tail}_{name}', kind='branch',
                     points=[(x, y), (x, edge_y), (x, y_end)], curves=curves, radius=BRANCH_RADIUS[width],
                     lot='Hub' if name.startswith('Hub') else name,
                     channel=int(name[3:]) if name.startswith('Hub') else (0 if width == 'wide' else 1))

    # One bend for each pair of arms at a right angle that both carry an edge of that width.
    for width in ('wide', 'thin'):
        for node in sorted(k for k in nodes[width] if k.startswith('J_')):
            arms = arms_of(nodes[width], edges, width, node)
            for i, a in enumerate('NESW'):
                for b in 'NESW'[i + 1:]:
                    if a in arms and b in arms and ARMS[a][0] * ARMS[b][0] + ARMS[a][1] * ARMS[b][1] == 0:
                        px, py = nodes[width][node]
                        r = JUNCTION_RADIUS[width]
                        points = [(px + ARMS[a][0] * 2 * r, py + ARMS[a][1] * 2 * r), (px, py),
                                  (px + ARMS[b][0] * 2 * r, py + ARMS[b][1] * 2 * r)]
                        bends.append(dict(id=f'{node}.{a}{b}', width=width, node=node, arms=[a, b],
                                          points=points, radius=r, length_m=round(math.pi * r / 2, 3)))
    return dict(nodes=nodes, edges=edges, bends=bends)


def arm_of(pa, pb):
    """The compass arm on which the point pb lies, seen from the point pa."""
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]
    if abs(dx) > abs(dy):
        return 'E' if dx > 0 else 'W'
    return 'N' if dy > 0 else 'S'


def arms_of(width_nodes, edges, width, node):
    """The arms of a node that carry an edge of this width."""
    arms = set()
    for e in edges:
        if e['width'] != width or node not in (e['a'], e['b']):
            continue
        other = e['b'] if e['a'] == node else e['a']
        arms.add(arm_of(width_nodes[node], width_nodes[other]))
    return arms


GRAPH = build()


def items(width=None):
    """All edges and bends, or those of one width."""
    return [x for x in GRAPH['edges'] + GRAPH['bends'] if width is None or x['width'] == width]


def route(width, a, b):
    """Ids of the edges and the bends on the shortest path by length from node a to node b."""
    nodes = GRAPH['nodes'][width]
    near = {}
    for e in GRAPH['edges']:
        if e['width'] == width:
            near.setdefault(e['a'], []).append((e['b'], e))
            near.setdefault(e['b'], []).append((e['a'], e))
    if a not in near or b not in near:
        raise KeyError(f'no {width} node {a} or {b}')
    best, heap, back = {a: 0.0}, [(0.0, a)], {}
    while heap:
        d, n = heapq.heappop(heap)
        if n == b:
            break
        if d > best.get(n, math.inf):
            continue
        for other, e in near[n]:
            nd = d + e['length_m']
            if nd < best.get(other, math.inf) - 1e-9:
                best[other] = nd
                back[other] = (n, e)
                heapq.heappush(heap, (nd, other))
    if b not in back and a != b:
        raise KeyError(f'no {width} path from {a} to {b}')
    steps, n = [], b
    while n != a:
        prev, e = back[n]
        steps.append((prev, e, n))
        n = prev
    steps.reverse()
    bend_ids = {x['id'] for x in GRAPH['bends'] if x['width'] == width}
    out = []
    for i, (start, e, end) in enumerate(steps):
        if i and start.startswith('J_'):
            before = steps[i - 1][0]
            pair = {arm_of(nodes[start], nodes[before]), arm_of(nodes[start], nodes[end])}
            bid = f"{start}.{''.join(x for x in 'NESW' if x in pair)}"
            if bid in bend_ids:
                out.append(bid)
        out.append(e['id'])
    return out


def route_length(width, ids):
    """Length in meters of the edges of a route."""
    by_id = {e['id']: e for e in GRAPH['edges'] if e['width'] == width}
    return sum(by_id[i]['length_m'] for i in ids if i in by_id)


def routes():
    """The three route tables of the layer list: robot[bay][lot], data_in[lot], data_out[lot]."""
    from town_config import ROBOT_LOTS, STATION_LOTS
    robot = {str(bay): {lot: route('wide', f'P_Hub{bay}', f'P_{lot}') for lot in ROBOT_LOTS} for bay in range(5)}
    data_in = {}
    for lot in STATION_LOTS:
        options = [route('thin', x, f'D_{lot}') for x in sorted(GRAPH['nodes']['thin']) if x.startswith('X_')]
        data_in[lot] = min(options, key=lambda ids: route_length('thin', ids))
    data_out = {lot: route('thin', f'D_{lot}', 'D_Agency') for lot in STATION_LOTS if lot != 'Agency'}
    return dict(robot=robot, data_in=data_in, data_out=data_out)
