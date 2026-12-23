"""Saved colonies. One file per colony in saves/: a line of JSON for the start screen, then the packed world.

The world is saved as it stands, except for what is happening this very moment: a job is a running generator and
cannot be stored, so people start their current order again after loading. Whatever they carry stays in their hands.
Only this game's own classes are accepted when reading, so a save file cannot run other code.
"""
import io
import json
import pickle
import shutil
import zlib
from datetime import datetime
from pathlib import Path

from . import VERSION

FOLDER = Path(__file__).resolve().parents[1] / 'saves'
FORMAT = 1
PLAIN = {('random', 'Random'), ('collections', 'deque')}


class Reader(pickle.Unpickler):
    def find_class(self, module, name):
        found = None
        if (module, name) in PLAIN or module.startswith('sphincter.') and '.' not in name:
            found = super().find_class(module, name)
        if not isinstance(found, type) or (module, name) not in PLAIN and found.__module__ != module:
            raise pickle.UnpicklingError(f'{module}.{name} does not belong in a save')
        return found


def new_file():
    """A fresh name, so a new colony never lands on an older one."""
    stem = datetime.now().strftime('colony_%Y%m%d_%H%M%S')
    path, n = FOLDER / f'{stem}.sav', 2
    while path.exists():
        path, n = FOLDER / f'{stem}_{n}.sav', n+1
    return path


def write(w, path, view=None):
    """Saves to path. The save it replaces is kept beside it as .bak."""
    head = dict(format=FORMAT, version=VERSION, saved=datetime.now().isoformat(timespec='seconds'),
                time=round(w.time), crew=[c.name for c in w.colonists])
    data = zlib.compress(pickle.dumps({'world': w, 'view': view or {}}, protocol=5), 1)
    path.parent.mkdir(exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_bytes(json.dumps(head).encode('utf-8') + b'\n' + data)
    if path.exists():
        shutil.copyfile(path, path.with_suffix('.bak'))      # a copy, so there is a readable save at all times
    tmp.replace(path)


def header(path):
    """What the start screen shows, or None if this is no save we can read."""
    try:
        with open(path, 'rb') as f:
            head = json.loads(f.readline(20000))
        return head if head['format'] == FORMAT and head['crew'] and head['saved'] and head['time'] >= 0 else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def saved():
    """[(path, header)] of every colony, last saved first."""
    found = [(p, header(p) or header(p.with_suffix('.bak'))) for p in FOLDER.glob('*.sav')]
    return sorted([(p, h) for p, h in found if h], key=lambda t: t[1]['saved'], reverse=True)


def read(path):
    """(world, view, True if the last save was damaged and the one before it was used)."""
    try:
        return (*_read(path), False)
    except Exception:
        older = path.with_suffix('.bak')
        if not older.exists():
            raise
        return (*_read(older), True)


def _read(path):
    head, _, data = path.read_bytes().partition(b'\n')
    head = json.loads(head)
    if head['format'] != FORMAT:
        raise ValueError('This save is from another version of the game')
    found = Reader(io.BytesIO(zlib.decompress(data))).load()
    w = found['world']
    if head['version'] != VERSION:
        _catch_up(w)
    _resume(w)
    return w, found['view']


def _catch_up(w):
    """Gives a colony from an older version whatever has been added to the game since."""
    from .colonist import Colonist
    from .haul import Cart
    from .world import World

    def fill(old, new):
        for key, value in vars(new).items():
            if key not in vars(old):
                setattr(old, key, value)
    fill(w, World(w.seed))
    for stack in [*w.items.values(),*(c.carry for c in w.colonists),*(v.cargo for v in w.carts if hasattr(v,'cargo'))]:
        if stack and getattr(stack,'kind',None)=='charcoal':
            stack.kind = 'coal'
    for c in w.colonists:
        fill(c, Colonist(c.row, 0, 0))
    for v in w.carts:
        fill(v, Cart(v.name, 0, 0))


def _resume(w):
    w.reserved.clear()
    for c in w.colonists:
        order, trade = c.order or c.doing, c.trade
        c.end_job(w)
        c.furniture = None
        c.order, c.trade, c.think = order, trade, 0.0
