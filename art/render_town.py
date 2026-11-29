"""The one entry for Blender: build the town scene and render its layers, stage by stage.

  blender -b --python-exit-code 1 -P art/render_town.py -- --mode dry|full [--stop-after <stage>] [--preview]
      [--only <glob>] [--budget-minutes <n>] [--check-state <name>]

Each stage builds on the scene of the stage before it, then its check runs and prints CHECK <stage> OK.
A failed check stops the run with exit code 1. The model files under BLENDER_ROOT are only read.

The whole chain for one mode, from the repository root. The render continues after each time limit:

  M=dry
  until blender -b --python-exit-code 1 -P art/render_town.py -- --mode $M --budget-minutes 8 2>&1 \
      | tee -a art/out/$M/render.log | grep -q '^RENDER DONE '; do
    grep '^RENDER ' art/out/$M/render.log | tail -n 1 | grep -q '^RENDER PARTIAL ' || break
  done
  python3 art/compose_layers.py --mode $M && python3 art/check_layers.py --mode $M
  for S in single m3_robot_at_work m4_failure_queue; do
    blender -b --python-exit-code 1 -P art/render_town.py -- --mode $M --check-state $S
    python3 art/stack_check.py --mode $M --state $S
  done

Never run two Blender renders at the same time. They would share the same graphics cards.
"""
import os
import sys
import time

START = time.time()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import town_config as cfg

OPTIONS = {'--mode': str, '--stop-after': str, '--preview': None, '--only': str, '--budget-minutes': float,
           '--check-state': str}


def read_options(argv):
    """Read the options after '--'. An unknown option or a missing value stops the script."""
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    opts = {'mode': None, 'stop_after': None, 'preview': False, 'only': None, 'budget_minutes': None,
            'check_state': None}
    i = 0
    while i < len(args):
        name = args[i]
        if name not in OPTIONS:
            raise SystemExit(f'unknown option {name!r}; the options are {" ".join(OPTIONS)}')
        key = name[2:].replace('-', '_')
        kind = OPTIONS[name]
        if kind is None:
            opts[key] = True
            i += 1
            continue
        if i + 1 >= len(args) or args[i + 1].startswith('--'):
            raise SystemExit(f'option {name} needs a value')
        try:
            opts[key] = kind(args[i + 1])
        except ValueError:
            raise SystemExit(f'option {name} has the wrong value {args[i + 1]!r}')
        i += 2
    if opts['mode'] not in cfg.MODES:
        raise SystemExit(f'--mode must be one of {", ".join(cfg.MODES)}')
    return opts


def stage_config(opts):
    """Make the work folder of the mode."""
    os.makedirs(cfg.out_dir(opts['mode']), exist_ok=True)


def check_config(opts):
    """The model folder holds the shared kit, the street parts, and each model file."""
    wanted = ['shared/town_kit.py', 'streets/scripts/street_parts.py', cfg.FILLER_BLEND, cfg.ROBOTS_BLEND,
              cfg.PROPS_BLEND] + [v[0] for v in cfg.LAYOUT.values()]
    missing = [p for p in wanted if not os.path.isfile(os.path.join(cfg.BLENDER_ROOT, p))]
    assert not missing, f'missing under {cfg.BLENDER_ROOT}: {", ".join(missing)}'
    assert os.path.isdir(cfg.out_dir(opts['mode'])), 'the work folder was not made'


def _module(name):
    """Import a stage module late, because the first import of the kit resets Blender."""
    import importlib
    return importlib.import_module(name)


def _stage(module, fn):
    return lambda opts: getattr(_module(module), fn)(opts)


STAGES = [
    ('config', stage_config, check_config),
    ('scene', _stage('town_scene', 'build_scene'), _stage('town_scene', 'check_scene')),
    ('look', _stage('town_scene', 'build_look'), _stage('town_scene', 'check_look')),
    ('parts', _stage('town_parts', 'build_parts'), _stage('town_parts', 'check_parts')),
    ('lines', _stage('town_lines', 'build_lines'), _stage('town_lines', 'check_lines')),
    ('actors', _stage('town_actors', 'build_actors'), _stage('town_actors', 'check_actors')),
    ('plan', _stage('layer_plan', 'build_plan'), _stage('layer_plan', 'check_plan')),
    ('render', _stage('layer_render', 'run_render'), _stage('layer_render', 'check_render')),
]


def main():
    opts = read_options(sys.argv)
    opts['start'] = START
    names = [s[0] for s in STAGES]
    if opts['stop_after'] and opts['stop_after'] not in names:
        raise SystemExit(f'--stop-after must be one of {", ".join(names)}')
    last = None
    for name, build, check in STAGES:
        build(opts)
        check(opts)
        print(f'CHECK {name} OK', flush=True)
        last = name
        if name == opts['stop_after']:
            break
    if opts['preview']:
        if names.index(last) < names.index('scene'):
            raise SystemExit('--preview needs the stage scene or a later one')
        _module('town_scene').preview(opts, last)


if __name__ == '__main__':
    main()
