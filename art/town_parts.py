"""Parts that code controls: the status lamps, the light bars, the station lights, and the weather ball.

Each controlled part is one object with the part name of the map design and a material of its own. The
changes happen only in the scene of this run. The model files stay as they are.
"""
import bpy

import numpy as np

import town_config as cfg
import town_scene as ts
import town_water as water

BEACONS, LIGHT_BARS, STATION_LIGHTS = {}, {}, {}      # lot -> object, lot -> object, lot -> [objects]
WEATHER = {}                                          # 'ball' -> the dome of the weather bureau
BOARDS = {}                                           # (lot, part) -> a board that code writes on
RESET_HOOKS = []                                      # later stages add what reset_parts() must also undo
BAR_OFF = (0.05, 0.05, 0.05, 1.0)


def principled(mat):
    """The Principled BSDF node of a material."""
    node = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    assert node, f'material {mat.name} has no Principled BSDF'
    return node


def own_material(ob, name, source=None):
    """Give the object its own copy of its first material (or of source). Returns the Principled BSDF."""
    mat = (source or ob.data.materials[0]).copy()
    mat.name = name
    ob.data.materials[0] = mat
    return principled(mat)


def code_name(ob):
    return f"MAT_Code_{ob['lot']}_{ob['part']}"


def emission(ob):
    node = principled(ob.data.materials[0])
    return node.inputs['Emission Color'], node.inputs['Emission Strength']


def set_lamp(ob, color, strength):
    """Light a status lamp or a light bar with a color. Strength 0 puts it off."""
    col, power = emission(ob)
    col.default_value = (*color, 1.0)
    power.default_value = strength


def set_station_light(ob, bright):
    """A station light at its bright level, or back at the strength of the model."""
    emission(ob)[1].default_value = ob['base_strength'] * (cfg.LIGHTS['station_light_factor'] if bright else 1.0)


def set_weather(ob, state):
    """The weather ball in the color of a state, or dark with state None."""
    if state is None:
        set_lamp(ob, (1.0, 1.0, 1.0), 0.0)
    else:
        set_lamp(ob, cfg.LIGHTS['weather_' + state], cfg.LIGHTS['weather_ball'])


def still_rigs():
    """Take the animation off the rigs that the map keeps still. They stay in their pose of frame 1."""
    ts.scene.frame_set(1)
    bpy.context.view_layer.update()
    for lot, rig in cfg.STILL_RIGS:
        for ob in ts.children_deep(ts.find(lot, rig)):
            if ob.animation_data:
                ob.animation_data_clear()


def blank_board(ob):
    """A board for code text must be dark in the base picture. Put its light off when its texture is not black."""
    mat = ob.data.materials[0]
    lit = False
    for node in mat.node_tree.nodes:
        if node.type == 'TEX_IMAGE' and node.image and node.image.size[0]:
            px = np.empty(node.image.size[0] * node.image.size[1] * 4, dtype=np.float32)
            node.image.pixels.foreach_get(px)
            lit = lit or float(px.reshape(-1, 4)[:, :3].max()) > 0.02
    ob['blanked'] = lit
    if lit:
        own_material(ob, code_name(ob)).inputs['Emission Strength'].default_value = 0.0


def reset_parts():
    """Put every controlled part back to the base state."""
    for ob in list(BEACONS.values()) + list(LIGHT_BARS.values()) + list(WEATHER.values()):
        set_lamp(ob, (1.0, 1.0, 1.0), 0.0)
    for obs in STATION_LIGHTS.values():
        for ob in obs:
            set_station_light(ob, False)
    for hook in RESET_HOOKS:
        hook()


def build_parts(opts):
    """Stage parts: name the controlled parts, give each its own material, and set the base state."""
    kit = ts.kit
    for lot in cfg.STATION_LOTS:
        info = cfg.LOTS[lot]
        ob = ts.find(lot, info['beacon'])
        ob['source'], ob['part'] = ob['part'], 'SM_Beacon'
        own_material(ob, code_name(ob), kit.M['beacon'])
        BEACONS[lot] = ob
    for lot in ('News', 'Paradox'):                   # the other red lamps become white
        for ob in ts.lot_objects(lot):
            if ob.type == 'MESH' and any(m and m.name.startswith('MAT_GlowRed') for m in ob.data.materials):
                for i, m in enumerate(ob.data.materials):
                    if m and m.name.startswith('MAT_GlowRed'):
                        ob.data.materials[i] = kit.M['white']
    for lot in cfg.LOTS:
        ob = ts.find(lot, 'SM_Terminal_LightBar')
        own_material(ob, code_name(ob)).inputs['Base Color'].default_value = BAR_OFF
        LIGHT_BARS[lot] = ob
    for lot in cfg.STATION_LOTS:
        lights = cfg.LOTS[lot]['station_lights']
        if lights == 'prefix':
            obs = ts.find_all(lot, 'SM_StationLight_')
        else:
            obs = []
            for key, source in lights.items():
                ob = ts.find(lot, source)
                ob['source'], ob['part'] = source, f'SM_StationLight_{key}'
                obs.append(ob)
        for ob in obs:
            power = own_material(ob, code_name(ob)).inputs['Emission Strength']
            assert not power.is_linked, f"lot {lot}, part {ob['part']}: the emission strength is not a plain value"
            assert power.default_value > 0, f"lot {lot}, part {ob['part']}: the light is off in the model"
            ob['base_strength'] = power.default_value
        STATION_LIGHTS[lot] = sorted(obs, key=lambda o: o['part'])
    ball = cfg.WEATHER_BALL
    ob = ts.find(ball['lot'], ball['source'])
    ob['source'], ob['part'] = ball['source'], ball['part']
    own_material(ob, code_name(ob))
    WEATHER['ball'] = ob
    for lot, part in cfg.BOARDS:
        BOARDS[(lot, part)] = ts.find(lot, part)
        blank_board(BOARDS[(lot, part)])
    still_rigs()
    water.build_water()
    reset_parts()
    bpy.context.view_layer.update()


def controlled():
    return list(BEACONS.values()) + list(LIGHT_BARS.values()) + [o for v in STATION_LIGHTS.values() for o in v] + \
        list(WEATHER.values())


def check_parts(opts):
    scene = ts.scene
    beacons = [o for o in scene.objects if o.get('part') == 'SM_Beacon']
    assert len(beacons) == 5 and sorted(o['lot'] for o in beacons) == sorted(cfg.STATION_LOTS), \
        f"need one SM_Beacon on each station lot, found {sorted(o['lot'] for o in beacons)}"
    for lot, ob in BEACONS.items():
        top = ts.world_bounds([ob])[1].z
        lot_top = ts.world_bounds(ts.lot_objects(lot))[1].z
        lamps = []
        for o in ts.lot_objects(lot):
            if o.type != 'MESH' or o is ob or not o.data.materials or not o.data.materials[0]:
                continue
            m = o.data.materials[0]
            if not m.use_nodes or not any(n.type == 'BSDF_PRINCIPLED' for n in m.node_tree.nodes):
                continue
            if principled(m).inputs['Emission Strength'].default_value > 0:
                lamps.append(ts.world_bounds([o])[1].z)
        assert top >= lot_top - 1.0 or top >= max(lamps, default=0.0), \
            f'lot {lot}, part SM_Beacon: at {top:.2f} m it is not the highest lamp (lot top {lot_top:.2f} m)'
    assert len(LIGHT_BARS) == 6, 'need six light bars'
    for lot in cfg.STATION_LOTS:
        assert len(STATION_LIGHTS[lot]) >= 5, f'lot {lot}: only {len(STATION_LIGHTS[lot])} station lights'
    mats = [o.data.materials[0] for o in controlled()]
    assert len({m.name for m in mats}) == len(mats), 'two controlled parts share a material'
    for m in mats:
        assert m.users == 1, f'material {m.name} is used by {m.users} objects'
    for o in scene.objects:
        if o.type == 'MESH':
            for m in o.data.materials:
                assert not (m and m.name.startswith('MAT_GlowRed')), \
                    f"lot {o.get('lot')}, part {o.get('part')}: still uses {m.name}"
    for ob in list(BEACONS.values()) + list(LIGHT_BARS.values()) + list(WEATHER.values()):
        assert emission(ob)[1].default_value == 0.0, f"lot {ob['lot']}, part {ob['part']}: not off in the base state"
    for lot, rig in cfg.STILL_RIGS:
        for ob in ts.children_deep(ts.find(lot, rig)):
            assert not (ob.animation_data and ob.animation_data.action), f'lot {lot}, part {rig}: still moves'
    for (lot, part), ob in BOARDS.items():
        assert ob.data.uv_layers.active, f'lot {lot}, part {part}: the board has no UV map'
    water.check_water()
