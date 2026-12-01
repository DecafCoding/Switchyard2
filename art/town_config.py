"""Settings of the town render: paths, the two modes, the layout, the lots, the lights, and the limits.

Plain Python with no bpy, so the Blender scripts and the compose and check scripts read the same numbers.
"""
import os

BLENDER_ROOT = os.environ.get('SWITCHYARD_BLENDER_ROOT', '/mnt/storage/Blender')
ART = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ART)


def out_dir(mode):
    """Work folder of one mode: art/out/<mode>."""
    return os.path.join(ART, 'out', mode)


def map_dir(mode):
    """Folder that takes the final images and the layer list of one mode."""
    return os.path.join(REPO, MODES[mode]['map_dir'])


MODES = {
    'full': dict(width=3840, height=2160, samples=192, loop_step=2, max_frames=None,
                 map_dir='src/Switchyard/wwwroot/map'),
    'dry': dict(width=960, height=540, samples=64, loop_step=2, max_frames=2, map_dir='art/out/dry/map'),
}

# ---------------------------------------------------------------- layout
G = 6.0                        # one grid square in meters
LOWER, UPPER = 0, 9            # grid rows of the two streets that run from left to right
BACK = UPPER + 1                # grid row of the back lots. Four rows of lawn keep their pads in view.
NS_COLS = (0, 7, 14)           # grid columns of the streets that run from front to back
# name: (blend file, collections wanted or None for all, grid column, grid row, width in squares)
# From /mnt/storage/Blender/town/scripts/build.py, with the back row moved 24 m back after the map review.
LAYOUT = {
    'Nimbus':  ('nimbus-weather/nimbus-weather.blend', None, 1, 1, 3),
    'Comet':   ('comet-cargo/comet-cargo.blend', None, 4, 1, 3),
    'News':    ('news-outlet/galaxy-news.blend', None, 8, 1, 3),
    'Park':    ('filler-lots/filler-lots.blend', ['COL_Filler_Park'], 11, 1, 3),
    'Hub':     ('atomic-robot-works/atomic-robot-works.blend', None, 1, BACK, 6),
    'Paradox': ('theater/paradox-pictures.blend', None, 8, BACK, 3),
    'Agency':  ('intelligence-agency/intelligence-agency.blend', None, 11, BACK, 3),
}
FILLER_BLEND = 'filler-lots/filler-lots.blend'
ROBOTS_BLEND = 'robots/robots.blend'
PROPS_BLEND = 'props/props.blend'
# The four filler lots outside the town: (collection, grid column, grid row) of the front left square.
OUTSIDE = {
    'GrassLot': ('COL_Filler_GrassLot', -3, 1),
    'TwoBuildings': ('COL_Filler_TwoBuildings', -3, BACK),
    'Yard': ('COL_Filler_Yard', 15, 1),
    'LowBuilding': ('COL_Filler_LowBuilding', 15, BACK),
}
STREET_EXT = (-14, 28)         # first and last grid column of Lower Street and Upper Street
LAWN_COLS = (-40, 55)          # grid columns that the outside lawn fills
LAWN_ROWS = (-40, 50)          # grid rows that the outside lawn fills
TOWN_X = (0.0, 90.0)           # the town itself, in meters
TOWN_Y = (0.0, (BACK + 3) * G)

# ---------------------------------------------------------------- lots
# station: the id of the station in the state file. beacon: the object that becomes SM_Beacon.
# station_lights: 'prefix' takes each SM_StationLight_* object; a dict gives new key -> source object.
# machines: loop key -> the rig empties that move it.
LOTS = {
    'Nimbus': dict(station='weather', name='Nimbus Weather Bureau', robot=False, beacon='SM_Beacon',
                   station_lights='prefix',
                   machines={'Anemometer': ['RIG_Anemometer'], 'Vane': ['RIG_Vane']}),
    'Comet': dict(station='github', name='Comet Cargo', robot=True, beacon='SM_Beacon',
                  station_lights='prefix', machines={}),
    'News': dict(station='news', name='Galaxy News', robot=True, beacon='SM_Pylon_Beacon',
                 station_lights={'Pylon0': 'SM_Pylon_Strip_LED00', 'Pylon1': 'SM_Pylon_Strip_LED01',
                                 'Pylon2': 'SM_Pylon_Strip_LED10', 'Pylon3': 'SM_Pylon_Strip_LED11',
                                 'Poster0': 'SM_Poster_LED0', 'Poster1': 'SM_Poster_LED1',
                                 'Newsroom': 'SM_Newsroom_WallScreens'},
                 machines={'Dish': ['RIG_Dish_Pan', 'RIG_Dish_Tilt']}),
    'Paradox': dict(station='video', name='Paradox Pictures', robot=True, beacon='SM_Spire_Beacon',
                    station_lights={**{f'RingL{i}': f'SM_CornerL_Ring{i}' for i in range(5)},
                                    **{f'RingR{i}': f'SM_CornerR_Ring{i}' for i in range(5)},
                                    'Marquee': 'SM_Marquee_Bulbs'},
                    machines={'Dish': ['RIG_Dish_Pan', 'RIG_Dish_Tilt']}),
    'Agency': dict(station='digest', name='Intelligence Agency', robot=True, beacon='SM_Beacon',
                   station_lights='prefix', machines={'DishA': ['RIG_DishA_Pan', 'RIG_DishA_Tilt']}),
    'Hub': dict(station=None, name='Atomic Robot Works', robot=False, beacon=None, station_lights=None,
                machines={'Fan0': ['RIG_Fan0'], 'Fan1': ['RIG_Fan1']}),
}
# A lot with no terminal that still has a layer. It is in the lot list of the layer list.
SCENERY_LOTS = {'Park': dict(station=None, name='Park')}
# Rigs that the models animate and the map keeps still. They hold their pose of frame 1.
STILL_RIGS = [('Comet', 'RIG_Crane_Pan')]
# The dome of the weather bureau shows the weather: red when warm, blue when cold. Code blinks the layer.
WEATHER_BALL = dict(lot='Nimbus', source='SM_Dome', part='SM_WeatherBall', states=('warm', 'cold'))
# The water of the park fountain: one loop of 48 frames, built in the scene by town_water.py.
FOUNTAIN = dict(lot='Park', key='Fountain', water='SM_Park_Fountain_Water', bowl='SM_Park_Fountain_BowlWater',
                finial='SM_Park_Fountain_Finial', loop_frames=48)
# Boards that code writes on, besides the terminal displays: (lot, part).
BOARDS = [('Paradox', 'SM_Marquee_Board'), ('News', 'SM_Marquee_LED')]
STATION_LOTS = [k for k, v in LOTS.items() if v['station']]
ROBOT_LOTS = [k for k, v in LOTS.items() if v['robot']]
HUB_PADS_OUT = [f'SM_Pad{i}' for i in range(5)]
HUB_PADS_IN = [f'SM_Pad{i}' for i in range(5, 10)]

# (provider id, robot). The order is the order of the hub bays from left to right.
PROVIDERS = [('anthropic', 'R3'), ('openai', 'R4'), ('openrouter', 'R2'), ('deepseek', 'R5'), ('llamacpp', 'R1')]
STACKS = {1: 'COL_Prop_Crate1', 3: 'COL_Prop_Stack3', 6: 'COL_Prop_Stack6', 10: 'COL_Prop_Stack10'}

# ---------------------------------------------------------------- lights
# Linear RGB. The status colors are the status tokens of docs/design-system.html.
LIGHTS = dict(
    green=(0.105, 0.672, 0.254), amber=(0.913, 0.434, 0.053), red=(0.871, 0.122, 0.114),
    line_blue=(0.05, 0.3, 1.0), line_red=(1.0, 0.03, 0.01), line_cyan=(0.05, 0.6, 1.0),
    beacon=20.0, light_bar=8.0, line=8.0, station_light_factor=3.0,
    # The weather ball. A higher strength turns paler in AgX, so the strength stays low and the colors pure.
    weather_warm=(1.0, 0.0, 0.0), weather_cold=(0.0, 0.05, 1.0), weather_ball=1.0,
)
STATUS_COLORS = ('green', 'amber', 'red')
LINE_COLORS = {'wide': ('blue', 'red'), 'thin': ('cyan',)}
LINE_WIDTH_M = {'wide': 0.82, 'thin': 0.22}

DUSK = dict(sun_energy=1.6875, sun_color=(1.0, 0.55, 0.35), sun_angle_deg=25, sun_elevation_deg=14,
            world_color=(0.10, 0.14, 0.30), world_strength=1.18125)
# Square to the streets and low, from the map review of November 30, 2026. Before: az 30, el 29.
CAMERA = dict(az=0.0, el=20.0, lens=70.0, margin=0.02)

# Meters added around the parts of a layer before the crop rectangle is taken.
MARGIN_M = dict(status_lamp=4.0, light_bar=4.0, station_light=2.0, line=5.0, effect=5.0, robot=4.0,
                stack=4.0, badge=0.6, machine=1.5, weather_light=5.0)
MACHINE_DOWN_M = 3.0           # how far the box of a machine reaches down, for its shadow on the roof
# Pixel values are on the scale 0 to 255.
# edge_level: the edge check counts a border pixel only when the layer changes it by more than this.
# taper_px: a layer fades to nothing over this many pixels before each side of its crop.
COMPOSE = dict(light_floor=2, object_threshold=6, dilate_px=1, feather_px=1.5, edge_touch_max=0.02,
               sheet_max_px=4096, edge_level=16, taper_px={'full': 12, 'dry': 3})
TOLERANCE = {
    'full': dict(mean=2.0, outlier_level=16, outlier_share=0.005),
    'dry': dict(mean=3.0, outlier_level=16, outlier_share=0.015),
}
SIZE_LIMIT_BYTES = 100_000_000


# ---------------------------------------------------------------- check states
def _check_states():
    """Scene states for the compare of a stacked image with a direct render: name -> [(layer id, frame index)]."""
    import town_graph

    def route(bay, lot, color):
        return [f'Line.Wide.{i}.{color}' for i in town_graph.route('wide', f'P_Hub{bay}', f'P_{lot}')]

    def lamps(lot, color):
        return [f'{lot}.SM_Beacon.{color}', f'{lot}.SM_Terminal_LightBar.{color}']

    idle = [f'Hub.SM_Pad{5 + bay}.{PROVIDERS[bay][0]}.ready' for bay in range(4)]
    states = {
        'single': ['Nimbus.SM_WeatherBall.cold'],    # one layer that is large enough to count at dry size
        'm3_robot_at_work': lamps('News', 'green') + ['News.SM_Pad0.llamacpp.work'] + route(4, 'News', 'blue')
        + idle + ['Comet.SM_Bay0.stack3', 'Nimbus.SM_WeatherBall.cold'],
        'm4_failure_queue': lamps('Paradox', 'amber') + ['Paradox.SM_Bay0.stack10'] + lamps('Agency', 'red')
        + route(0, 'Agency', 'red') + [f'{lot}.SM_Beacon.green' for lot in ('Nimbus', 'Comet', 'News')]
        + ['Nimbus.SM_WeatherBall.warm'],
    }
    return {name: [(layer_id, 0) for layer_id in ids] for name, ids in states.items()}


def __getattr__(name):
    """CHECK_STATES is built on first use, because it needs the line graph, which reads this module."""
    if name == 'CHECK_STATES':
        globals()['CHECK_STATES'] = _check_states()
        return globals()['CHECK_STATES']
    raise AttributeError(name)
