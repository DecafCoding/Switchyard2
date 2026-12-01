"""Check the layer list against the part names that docs/robot-hub-network.html gives to code.

  python3 art/check_layers.py --mode dry|full [--partial]

Prints one line for each failed rule and ends with exit code 1. --partial runs only the file rules and the
glow rule on the layers that exist. On success it prints LAYERS OK <count>.
"""
import argparse
import json
import os
import sys

from PIL import Image

import town_config as cfg

# The parts that the map design gives to code.
STATION_LOTS = ('Nimbus', 'Comet', 'News', 'Paradox', 'Agency')
ROBOT_LOTS = ('Comet', 'News', 'Paradox', 'Agency')
ALL_LOTS = STATION_LOTS + ('Hub',)
PROVIDERS = ('anthropic', 'openai', 'openrouter', 'deepseek', 'llamacpp')
STATUS = ('green', 'amber', 'red')
NAMED_STATION_LIGHTS = {
    'Comet': [f'SM_StationLight_Hatch{i}' for i in range(5)],
    'Nimbus': [f'SM_StationLight_Gauge{i}' for i in range(5)],
    'Agency': [f'SM_StationLight_Slit{i}' for i in range(14)],
}
MACHINES = ('Nimbus.Machine_Anemometer', 'Nimbus.Machine_Vane', 'News.Machine_Dish', 'Paradox.Machine_Dish',
            'Agency.Machine_DishA', 'Hub.Machine_Fan0', 'Hub.Machine_Fan1', 'Park.Machine_Fountain')
STILL = ('Comet.Machine_Crane',)                     # the crane of Comet Cargo does not move on the map
WEATHER = ('Nimbus.SM_WeatherBall.warm', 'Nimbus.SM_WeatherBall.cold')
BOARDS = (('Paradox', 'SM_Marquee_Board'), ('News', 'SM_Marquee_LED'))
HUB_PADS = [f'SM_Pad{i}' for i in range(10)]
PIECE_KINDS = ('LotFront', 'HubFront', 'Tee_NEW', 'Tee_ESW', 'Straight_NS')
COUNTS = dict(wide_edges=27, wide_bends=8, thin_edges=21, thin_bends=12)
GLOW_KINDS = ('status_lamp', 'light_bar', 'line', 'weather_light')


def file_rules(doc, mdir, fails):
    """Each image exists with the right size and channels, and each layer lies inside the canvas."""
    cw, ch = doc['canvas']['width'], doc['canvas']['height']
    base = os.path.join(mdir, doc['base'])
    if not os.path.isfile(base) or Image.open(base).size != (cw, ch):
        fails.append(f'BASE {doc["base"]} is missing or not {cw} by {ch}')
    ids = [e['id'] for e in doc['layers']]
    for i in sorted({i for i in ids if ids.count(i) > 1}):
        fails.append(f'TWICE {i}')
    for e in doc['layers']:
        path = os.path.join(mdir, e['image'])
        if not os.path.isfile(path):
            fails.append(f"NOFILE {e['id']} {e['image']}")
            continue
        img = Image.open(path)
        want = (e['w'] * e.get('cols', 1), e['h'] * e.get('rows', 1))
        if img.size != want:
            fails.append(f"SIZE {e['id']} is {img.size[0]}x{img.size[1]}, the list says {want[0]}x{want[1]}")
        if 'frames' in e and not (e['cols'] * (e['rows'] - 1) < e['frames'] <= e['cols'] * e['rows']):
            fails.append(f"GRID {e['id']} {e['frames']} frames do not fit {e['cols']} by {e['rows']}")
        if e['x'] < 0 or e['y'] < 0 or e['x'] + e['w'] > cw or e['y'] + e['h'] > ch or e['w'] < 1 or e['h'] < 1:
            fails.append(f"OUTSIDE {e['id']}")
        if e['blend'] == 'lighter' and img.mode != 'RGB':
            fails.append(f"ALPHA {e['id']} a lighter image must have no alpha channel, it is {img.mode}")
        elif e['blend'] == 'source-over' and img.mode != 'RGBA':
            fails.append(f"ALPHA {e['id']} a source-over image needs an alpha channel, it is {img.mode}")
        elif e['blend'] not in ('lighter', 'source-over'):
            fails.append(f"BLEND {e['id']} {e['blend']}")


def glow_rule(doc, report, mode, fails):
    """A lamp, a light bar, and a line must hold light outside the emitter."""
    need = 2 if mode == 'full' else 1
    for e in doc['layers']:
        if e['kind'] not in GLOW_KINDS:
            continue
        r = report['layers'].get(e['id'])
        if not r:
            fails.append(f"NOREPORT {e['id']}")
            continue
        ex, ey, ew, eh = r['emitter_rect']
        grow = max(ex - e['x'], ey - e['y'], (e['x'] + e['w']) - (ex + ew), (e['y'] + e['h']) - (ey + eh))
        if grow < need:
            fails.append(f"GLOW {e['id']} the light ends {grow} pixels outside the emitter, the rule is {need}")


def part_rules(doc, fails):
    """The layer list names each part that the map design gives to code."""
    ids = {e['id'] for e in doc['layers']}
    hidden = set(doc['hidden_parts'])

    def need(layer_id):
        if layer_id not in ids:
            fails.append(f'PART {layer_id} is not in the layer list')

    for lot in STATION_LOTS:
        for part in ('SM_Beacon', 'SM_Terminal_LightBar'):
            for color in STATUS:
                need(f'{lot}.{part}.{color}')
        lights = {e['part'] for e in doc['layers'] if e['lot'] == lot and e['kind'] == 'station_light'}
        named = {h.split('.', 1)[1] for h in hidden if h.startswith(lot + '.')}
        for part in NAMED_STATION_LIGHTS.get(lot, []):
            if part not in lights | named:
                fails.append(f'PART {lot}.{part} is not a station light')
        if lot == 'Agency' and not any(p.startswith('SM_StationLight_Panel') for p in lights | named):
            fails.append('PART Agency has no SM_StationLight_Panel light')
        if len(lights | named) < 5:
            fails.append(f'PART {lot} has only {len(lights | named)} station lights')
        if len(lights) < 3:
            fails.append(f'PART {lot} has only {len(lights)} station lights with a layer')
    surfaces = {(s['lot'], s['part']) for s in doc['surfaces']}
    for lot in ALL_LOTS:
        if (lot, 'SM_Terminal_Display') not in surfaces:
            fails.append(f'PART {lot}.SM_Terminal_Display is not a surface')
    for s in doc['surfaces']:
        if (s['lot'], s['part']) in BOARDS and not (len(s.get('top', [])) == 9 and len(s.get('bottom', [])) == 9):
            fails.append(f"PART {s['lot']}.{s['part']} needs nine points for its top and its bottom edge")
    for lot, part in BOARDS:
        if (lot, part) not in surfaces:
            fails.append(f'PART {lot}.{part} is not a surface')
    anchors = {(a['lot'], a['part']) for a in doc['anchors']}
    for lot, pad in [('Hub', p) for p in HUB_PADS] + [(lot, 'SM_Pad0') for lot in STATION_LOTS]:
        if (lot, pad) not in anchors:
            fails.append(f'PART {lot}.{pad} is not an anchor')
    known = {p['id'] for p in doc['providers']}
    for provider in PROVIDERS:
        if provider not in known:
            fails.append(f'PART provider {provider} is not in the list')
        for pad in HUB_PADS:
            need(f'Hub.{pad}.{provider}.ready')
        for pad in HUB_PADS[5:]:
            need(f'Hub.{pad}.{provider}.off')
        for lot in ROBOT_LOTS:
            need(f'{lot}.SM_Pad0.{provider}.ready')
            need(f'{lot}.SM_Pad0.{provider}.work')
    for lot, pad in [('Hub', p) for p in HUB_PADS[:5]] + [(lot, 'SM_Pad0') for lot in ROBOT_LOTS]:
        need(f'{lot}.{pad}.effect')
    for lot in ROBOT_LOTS:
        for n in (1, 3, 6, 10):
            need(f'{lot}.SM_Bay0.stack{n}')
        need(f'{lot}.SM_Terminal.badge')
    for machine in MACHINES:
        need(f'{machine}.loop')
    for machine in STILL:
        if f'{machine}.loop' in ids:
            fails.append(f'PART {machine}.loop must not be in the layer list')
    for layer_id in WEATHER:
        need(layer_id)
    by_id = {e['id']: e for e in doc['layers']}
    for layer_id in WEATHER:
        if layer_id in by_id and (by_id[layer_id]['kind'], by_id[layer_id]['blend']) != ('weather_light', 'lighter'):
            fails.append(f'PART {layer_id} must be a weather_light layer with the blend lighter')
    if 'Park' not in {lot['id'] for lot in doc['lots']}:
        fails.append('PART the lot Park is not in the lot list')

    lines = [e for e in doc['layers'] if e['kind'] == 'line']
    graph = doc['graph']
    for width, colors in (('wide', ('blue', 'red')), ('thin', ('cyan',))):
        items = [x for x in graph['edges'] + graph['bends'] if x['width'] == width]
        edges = [x for x in graph['edges'] if x['width'] == width]
        bends = [x for x in graph['bends'] if x['width'] == width]
        if (len(edges), len(bends)) != (COUNTS[width + '_edges'], COUNTS[width + '_bends']):
            fails.append(f'GRAPH {width}: {len(edges)} edges and {len(bends)} bends')
        for x in items:
            for color in colors:
                need(f"Line.{width.capitalize()}.{x['id']}.{color}")
    covers = {(e['width'], c) for e in lines for c in e['covers']}
    for lot in STATION_LOTS:
        for n, width in ((0, 'wide'), (1, 'thin')):
            if (width, f'{lot}/SM_Platform_Channel{n}') not in covers:
                fails.append(f'COVER no {width} line covers {lot}/SM_Platform_Channel{n}')
    for n in range(5):
        if ('wide', f'Hub/SM_Platform_Channel{n}') not in covers:
            fails.append(f'COVER no wide line covers Hub/SM_Platform_Channel{n}')
    for kind in PIECE_KINDS:
        for width, tail in (('wide', '_GlassWide'), ('thin', '_GlassThin')):
            if not any(w == width and c.split('/')[0].rsplit('_', 1)[0] == kind and c.endswith(tail) for w, c in covers):
                fails.append(f'COVER no line covers a {tail[1:]} part of a {kind} piece')

    routes = doc['routes']
    edge_of = {'wide': {e['edge'] for e in lines if e['width'] == 'wide'},
               'thin': {e['edge'] for e in lines if e['width'] == 'thin'}}
    if sorted(routes['robot']) != ['0', '1', '2', '3', '4'] or \
            any(sorted(v) != sorted(ROBOT_LOTS) for v in routes['robot'].values()):
        fails.append('ROUTE robot needs five bays with four lots each')
    if sorted(routes['data_in']) != sorted(STATION_LOTS):
        fails.append('ROUTE data_in needs the five station lots')
    if sorted(routes['data_out']) != sorted(x for x in STATION_LOTS if x != 'Agency'):
        fails.append('ROUTE data_out needs four lots')
    for bay, lots in routes['robot'].items():
        for lot, path in lots.items():
            for i in path:
                if i not in edge_of['wide']:
                    fails.append(f'ROUTE robot {bay} {lot}: {i} is not the edge of a wide line layer')
    for name in ('data_in', 'data_out'):
        for lot, path in routes[name].items():
            for i in path:
                if i not in edge_of['thin']:
                    fails.append(f'ROUTE {name} {lot}: {i} is not the edge of a thin line layer')


def check(mode, partial=False):
    mdir = cfg.map_dir(mode)
    with open(os.path.join(mdir, 'layers.json')) as f:
        doc = json.load(f)
    with open(os.path.join(cfg.out_dir(mode), 'compose_report.json')) as f:
        report = json.load(f)
    fails = []
    want = (cfg.MODES[mode]['width'], cfg.MODES[mode]['height'])
    if (doc['canvas']['width'], doc['canvas']['height']) != want:
        fails.append(f'CANVAS is not {want[0]} by {want[1]}')
    file_rules(doc, mdir, fails)
    glow_rule(doc, report, mode, fails)
    if not partial:
        if report.get('partial'):
            fails.append('PARTIAL the layer list comes from a compose run with --only')
        part_rules(doc, fails)
    return doc, fails


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--mode', required=True, choices=sorted(cfg.MODES))
    ap.add_argument('--partial', action='store_true')
    args = ap.parse_args()
    doc, fails = check(args.mode, args.partial)
    for line in fails:
        print(line)
    if fails:
        sys.exit(1)
    print(f"LAYERS OK {len(doc['layers'])}")


if __name__ == '__main__':
    main()
