"""Reads the read-only zpy master roster (schema 1.0 and 1.1 rows) and picks a crew.

The file is only ever read. Learned skills, fatigue, carried items and so on live on the colonist.
"""
import csv
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, 'toons', 'universal_characters_master.csv')

# The five ratings the README starts with, plus the ones the test-ground rifle borrows for aiming.
FIVE = ('strength', 'stamina', 'technical_aptitude', 'focus', 'learning')
RIFLE = ('perception', 'coordination')
BODY = ('recovery',)        # how fast stamina comes back (v0.5.2)
SCHEMAS = ('1.0', '1.1')


def load(path=MASTER):
    rows = []
    with open(path, newline='', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            if (row.get('schema_version') or '').strip() not in SCHEMAS:
                continue
            if not (row.get('character_id') or '').strip():
                continue
            rows.append(row)
    return rows


def rating(row, key, default=50):
    """A 1-99 rating; blanks and bad cells fall back to the middle."""
    try:
        value = int(float(row.get(key) or default))
    except ValueError:
        value = default
    return max(1, min(99, value))


def number(row, key, default):
    try:
        return float(row.get(key) or default)
    except ValueError:
        return default


def pick_crew(rows, n, seed, species=None):
    pool = [r for r in rows if not species or (r.get('species') or '').strip().lower() in species]
    rng = random.Random(seed * 31 + 7)
    return rng.sample(pool, min(n, len(pool)))
