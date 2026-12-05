"""Author the maintained XL 3000 BC world and its static Python 2.4 geography.

Run with Python 3 from any directory. Never launches Civilization IV.
The original RFC cartography supplies coastlines; this offline conversion also
authors terrain barriers, preserves corridors and emits independent profile data.
"""
from collections import Counter, deque
import argparse
import heapq
import math
from pathlib import Path
import pprint
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / 'Awakened RFC'
DATA = MOD / 'Assets/Python/ScenarioGeographyData'
sys.path.insert(0, str(DATA))
import Earth124x68 as BASE

WIDTH, HEIGHT = 160, 88
NAME = 'Earth160x88'
# Retain the Large start for authoring without exposing it in the scenario menu.
TARGET = ROOT / 'tools/scenario_templates/disabled/Start 1b - 3000 BC - Large World.CivBeyondSwordWBSave'
DESCRIPTION = 'TXT_KEY_ARFC_LARGE_WORLD_DESC'
ATLAS_NAME = 'LargeWorldResources.tsv'
XL_CAPITAL_OVERRIDES = {4: (109, 67)}  # Athens on Attica's outer Aegean coast.
XL_GREEK_CITY_STATES = (('Sparta', (105, 65)), ('Miletos', (112, 70)), ('Byzantion', (110, 73)))
XL_FUTURE_CAPITALS = {(155, 70), (160, 67), (164, 60)}  # Lhasa, Nanzhao, Red River delta.


def resource_free_settlements(profile_values):
    """Keep reviewed XL births and the 800 BC cities free of all dated bonuses."""
    result = {tuple(pos) for key in ('Consts.tCapitals', 'Consts.tReserveCapitals')
              for pos in profile_values[key] if pos}
    result.update(profile_values[key] for key in (
        'NativeAmerica.configureRegions.capital_1', 'NativeAmerica.configureRegions.capital_2',
        'Korea.setup.capital_1', 'Korea.setup.capital_2', 'Korea.setup.capital_3'))
    # Authored 800 BC settlements, including secondary and Independent cities.
    result.update(((36, 57), (95, 76), (109, 67), (110, 59), (111, 54),
                   (118, 62), (118, 65), (123, 65), (124, 69), (128, 65),
                   (137, 77), (142, 62), (145, 65), (150, 65), (165, 76),
                   (166, 70), (172, 71)))
    if NAME == 'Earth200x110':
        from indian_scenarios import CIVS, HARAPPAN_CITIES
        result.update(entry[4] for entry in CIVS)
        result.update(site for _, site, _ in HARAPPAN_CITIES)
    return result


def axis(n, vertical=False):
    old, new = (68, HEIGHT) if vertical else (124, WIDTH)
    if n == old:  # Exclusive range endpoint.
        return new
    return int((n + .5) * new / old)


def edge(n, vertical=False):
    """First destination cell in a source cell (also exclusive range bounds)."""
    old, new = (68, HEIGHT) if vertical else (124, WIDTH)
    return max(0, min(new, (2 * n * new + old - 1) // (2 * old)))


def footprint(point):
    x, y = point
    return tuple((dx, dy) for dx in range(edge(x), edge(x + 1))
                 for dy in range(edge(y, True), edge(y + 1, True)))


def rectangle(value):
    west, south, east, north = value
    return (edge(west), edge(south, True), edge(east + 1) - 1,
            edge(north + 1, True) - 1)


def corners(value, upper=False):
    if not value:
        return value
    if len(value) == 2 and isinstance(value[0], int):
        return type(value)(edge(n + int(upper), i == 1) - int(upper)
                           for i, n in enumerate(value))
    return type(value)(corners(v, upper) for v in value)


def boxes(value):
    if len(value) == 2 and len(value[0]) == 2 and isinstance(value[0][0], int):
        return (corners(value[0]), corners(value[1], True))
    return tuple(boxes(v) for v in value)


def coordinate(value):
    """Only geographic sequences; turn numbers and weights stay untouched."""
    kind = type(value)
    if not value:
        return value
    if len(value) in (2, 3, 4) and all(isinstance(n, int) for n in value[:2]):
        if len(value) == 3:  # Named city anchor.
            return kind((axis(value[0]), axis(value[1], True), value[2]))
        if len(value) == 4:
            return kind(rectangle(value))
        return kind(axis(n, i % 2 == 1) for i, n in enumerate(value))
    return kind(coordinate(n) for n in value)


# Scalar keys do not encode their axis. Keep this explicit and reviewable.
PY_Y = {
    'Arctic': {4, 6, 10, 12}, 'RiseAndFall': {2},
    'Korea': {2, 4}, 'Victory': {2, 4, 8}, 'Congresses': {3, 4},
    'CvRFCEventHandler': {2}, 'RomanEmpire': set(range(2, 15, 2)),
}
PY_LOWER = {'Arctic': set(range(7, 13)), 'Korea': {3, 4},
            'RomanEmpire': set(range(9, 15)), 'Congresses': {2}}
PY_UPPER = {'Arctic': set(range(1, 7)), 'Korea': {1, 2},
            'RomanEmpire': set(range(3, 9)), 'Congresses': {1, 3, 4}}
RANGE_Y = {'Arctic.range_13', 'Arctic.range_15', 'NativeAmerica.range_2',
           'Korea.range_6', 'RiseAndFall.range_4', 'Barbs.range_2',
           'Stability.range_2', 'CvRFCEventHandler.range_6'}
BOX_KEYS = {'Korea.CITY_NAME_AREA', 'Korea.cityNameMap.areas_1',
            'Caliphate.configureRegions.bounds_1', 'Caliphate.configureRegions.cores_1',
            'Barbs.checkAmericanRaids.lRegions_1', 'RiseAndFall.processAfrica.bounds'}
FOOTPRINT_KEYS = {'RiseAndFall.conquerorFeaturePlots', 'RiseAndFall.conquerorHillPlots',
                  'RiseAndFall.aztecHillPlots', 'RiseAndFall.conquerorBlockedPlots',
                  'Victory.tMediterraneanExceptions'}
NATIVE_Y = {
    'CvCaliphate': {3, 4, 6, 9, 10, 13, 14},
    'CvCity': set(range(2, 19, 2)) | set(range(19, 36)) |
              {38, 39, 41, 44, 45, 48, 49, 52, 53},
    'CvGame': {3, 4, 6},
    'CvPlayer': {n for n in range(1, 33) if (n - 1) % 4 >= 2} |
                {34, 36, 38, 40, 42},
    'CvPlayerAI': {3, 4, 7, 8},
    'CvUnitAI': {2, 4, 6, 8, 10, 12, 13, 15, 16, 18, 20,
                 22, 24, 26, 28, 30, 32, 34},
}
NATIVE_UPPER = {
    'CvCaliphate': {2, 4, 5, 8, 10, 12, 14},
    'CvCity': {35, 37, 39, 41, 43, 45, 47, 49, 51, 53},
    'CvGame': {2, 4},
    'CvPlayer': set(range(2, 33, 2)) | {33, 34},
    'CvPlayerAI': {2, 4, 6, 8, 9},
    'CvUnitAI': {1, 2, 3, 4, 5, 6, 7, 8, 15, 17, 18, 19, 20, 33},
}
NATIVE_LOWER = {
    'CvCaliphate': {1, 3, 6, 7, 9, 11, 13},
    'CvCity': set(range(19, 35)) | {36, 38, 40, 42, 44, 46, 48, 50, 52},
    'CvGame': {1, 3, 5, 6},
    'CvPlayer': set(range(1, 33, 2)),
    'CvPlayerAI': {1, 3, 5, 7},
    'CvUnitAI': {13, 14, 16, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 34},
}


def scalar_bound(n, vertical, number, module, lower, upper):
    if number in upper.get(module, ()):
        return edge(n + 1, vertical) - 1
    if number in lower.get(module, ()):
        return edge(n, vertical)
    return axis(n, vertical)  # Equality against an exact city/plot anchor.


def values():
    result = {}
    for key, value in BASE.VALUES.items():
        if key in ('CityNameManager.tCityMap', 'AIWars.tWarsMap'):
            continue
        module, leaf = key.split('.', 1)
        if key in ('Consts.tPatienceThreshold', 'Consts.tHire'):
            result[key] = value
        elif key in FOOTPRINT_KEYS:
            result[key] = tuple(p for point in value for p in footprint(point))
        elif key in ('Consts.tExceptions', 'Consts.tNormalAreasSubtract'):
            result[key] = tuple(tuple(p for point in ((plane,) if plane and isinstance(plane[0], int) else plane)
                                      for p in footprint(point))
                                for plane in value)
        elif key in BOX_KEYS:
            result[key] = boxes(value)
        elif key == 'UniquePowers.tRussianTopLeft':
            result[key] = corners(value)
        elif key == 'UniquePowers.tRussianBottomRight':
            result[key] = tuple(edge(n, i == 1) for i, n in enumerate(value))
        elif re.search(r'TL(?:_\d+)?$', key):
            result[key] = corners(value)
        elif re.search(r'BR(?:_\d+)?$', key):
            result[key] = corners(value, True)
        elif '.bound_' in key:
            number = int(leaf.split('_')[-1])
            result[key] = scalar_bound(value, number in PY_Y[module], number,
                                       module, PY_LOWER, PY_UPPER)
        elif '.range_' in key:
            # Correct the reference profile's obsolete 168-row loop to this map.
            result[key] = (0, HEIGHT) if key == 'RiseAndFall.range_4' else tuple(
                edge(n, key in RANGE_Y) for n in value)
        elif module == 'Barbs' and leaf.startswith('l') and len(value) == 4 and isinstance(value[0], int):
            result[key] = [axis(value[0]), axis(value[1], True)] + value[2:]
        elif key == 'Caliphate.REGIONS':
            result[key] = tuple((v[0],) + rectangle(v[1:]) for v in value)
        else:
            result[key] = coordinate(value)
    if NAME == 'Earth200x110':
        capitals = list(result['Consts.tCapitals'])
        for civilization, pos in XL_CAPITAL_OVERRIDES.items():
            capitals[civilization] = pos
        result['Consts.tCapitals'] = tuple(capitals)
        # Huge-only regional centres. Turns use the existing RFC calendar;
        # the fourth field is mutable founding-retry state, initially zero.
        result.update({
            # The old Libyan rectangle is entirely Saharan wasteland. Use the
            # open coastal approach west of the Nile instead.
            'Barbs.checkTurn.location_13': (104, 59),
            'Barbs.checkTurn.location_14': (110, 60),
            # The reference's early chariot rectangle has reversed x bounds.
            # Share the eastern limit of the following Near Eastern raid phase.
            'Barbs.checkTurn.location_60': (128, 78),
            'Barbs.GreekCityStates': XL_GREEK_CITY_STATES,
            'Barbs.lMerv': [135, 74, 101, 0],       # 600 BC, river oasis.
            'Barbs.lAnuradhapura': [150, 48, 114, 0],  # 400 BC, northern Sri Lanka.
            'Barbs.lPalembang': [164, 43, 191, 0],  # AD 700, southeast Sumatra.
            'Barbs.lGreatZimbabwe': [111, 27, 231, 0],  # AD 1100, inland cattle/gold belt.
        })
    return result


def native():
    result = {}
    for key, value in BASE.NATIVE.items():
        module, leaf = key.split('.', 1)
        if key == 'Caliphate.realmRegions':
            result[key] = [n for i in range(0, len(value), 5)
                           for n in (value[i],) + rectangle(value[i + 1:i + 5])]
        elif key in ('Crusades.regions', 'Arabia.egypt'):
            result[key] = [n for i in range(0, len(value), 4)
                           for n in rectangle(value[i:i + 4])]
        elif key in ('World.rome', 'World.mecca', 'Jihad.egyptStage', 'Jihad.persiaStage'):
            result[key] = [axis(n, i % 2 == 1) for i, n in enumerate(value)]
        elif 'iAmericanEdge' in key:
            result[key] = [edge(n + 1) - 1 for n in value]
        elif 'iAsianEdge' in key:
            result[key] = [edge(n) for n in value]
        elif key == 'Caliphate.capitalX':
            result[key] = [axis(n) for n in value]
        elif key == 'Caliphate.capitalY':
            result[key] = [axis(n, True) for n in value]
        else:
            number = int(leaf.split('_')[-1])
            vertical = (leaf.startswith('y_') or
                        (leaf.startswith('bound_') and number in NATIVE_Y[module]) or
                        (leaf.startswith('founding_') and number >= 3))
            if leaf.startswith('bound_'):
                result[key] = [scalar_bound(n, vertical, number, module, NATIVE_LOWER, NATIVE_UPPER)
                               for n in value]
            else:
                result[key] = [axis(n, vertical) for n in value]
    if NAME == 'Earth200x110':
        result['World.carthage'] = list(values()['Consts.tCapitals'][6])
        result['World.byzantion'] = list(dict(XL_GREEK_CITY_STATES)['Byzantion'])
    return result


def compact(planes, city_names=False, refinements=None):
    result, shared = [], {}
    xs = [min(123, int((x + .5) * 124 / WIDTH)) for x in range(WIDTH)]
    ys = [min(67, int((y + .5) * 68 / HEIGHT)) for y in range(HEIGHT)]
    projected = tuple(tuple(tuple(plane[67 - ys[HEIGHT - 1 - y]][x] for x in xs)
                            for y in range(HEIGHT)) for plane in planes)
    coast_sources = {}
    if NAME == 'Earth200x110':
        from large_world_coasts import grid_sources
        coast_sources = grid_sources(TARGET.read_text(encoding='utf-8-sig'))
    if city_names and NAME == 'Earth200x110':
        from large_world_city_names import refine
        profile_values = values()
        protected = resource_free_settlements(profile_values)
        protected.update(tuple(value[:2]) for key, value in profile_values.items()
                         if key.startswith('Barbs.l') and isinstance(value, list) and len(value) == 4)
    for civilization, (plane, rows) in enumerate(zip(planes, projected)):
        if NAME == 'Earth200x110':
            if coast_sources:
                coast_rows = [list(row) for row in rows]
                for (x, y), (sx, sy) in coast_sources.items():
                    coast_rows[HEIGHT - 1 - y][x] = plane[67 - sy][sx]
                rows = tuple(tuple(row) for row in coast_rows)
            # Cyprus gains a lowland beside its original summit cell. Keep
            # naming and AI geography on that land instead of the old sea grid.
            row = list(rows[HEIGHT - 1 - 65])
            for x in (114, 115):
                row[x] = 'Salamis' if city_names else plane[67 - 40][71]
            rows = rows[:HEIGHT - 1 - 65] + (tuple(row),) + rows[HEIGHT - 65:]
            from large_world_islands import refine_grids
            rows = refine_grids(rows, plane, city_names, civilization, refinements)
            if city_names:
                rows, changes = refine(rows, civilization, projected, protected)
                if refinements is not None:
                    for x, y, name in changes:
                        refinements.setdefault((x, y), {})[civilization] = name
        if rows in shared:
            result.append(shared[rows])
            continue
        shared[rows] = len(result)
        default = Counter(n for row in rows for n in row).most_common(1)[0][0]
        spans = {}
        for y, row in enumerate(rows):
            x = 0
            while x < WIDTH:
                end = x
                while end + 1 < WIDTH and row[end + 1] == row[x]:
                    end += 1
                if row[x] != default:
                    spans.setdefault(row[x], []).append((y, x, end))
                x = end + 1
        result.append((default, tuple((n, tuple(runs)) for n, runs in sorted(spans.items()))))
    return tuple(result)


def write_data(path, entries):
    text = '# Generated by tools/generate_large_world.py. Python 2.4.\n'
    for key, value in entries.items():
        text += key + ' = ' + pprint.pformat(value, width=110, sort_dicts=False) + '\n'
    path.write_text(text, encoding='ascii')


# EU4-inspired strategic wastelands in RFC's compressed coordinates. These are
# regional barriers, including sparse/cleared cells inside a forest or desert;
# source vegetation and every minor river must not perforate the interiors.
# See docs/LargeWorld.md for the complete EU4 reference-to-region review.
WILDS = (
    ('Sahara: El Djouf, central and east', 'desert', ((47, 31), (49, 36), (55, 37), (63, 36), (69, 36), (70, 30), (65, 28), (57, 29), (51, 30))),
    ('Central Africa and northern Congo', 'rainforest', ((57, 24), (58, 28), (63, 30), (69, 29), (71, 26), (68, 21), (62, 21), (59, 23))),
    ('Guinea interior', 'rainforest', ((52, 26), (54, 29), (58, 29), (59, 26), (56, 24), (53, 25))),
    ('Imatong', 'rainforest', ((69, 25), (70, 28), (72, 28), (73, 25), (71, 24))),
    ('Urgoma', 'mountain', ((73, 25), (74, 28), (76, 27), (76, 24), (74, 23))),
    ('Namib', 'desert', ((61, 13), (61, 18), (64, 20), (65, 17), (64, 12))),
    ('Kalahari', 'desert', ((64, 14), (64, 19), (67, 21), (70, 19), (69, 15), (67, 13))),
    ('Western and eastern Amazonas', 'rainforest', ((27, 24), (28, 29), (33, 31), (39, 30), (42, 26), (40, 21), (34, 20), (29, 22))),
    ('Guyana interior', 'rainforest', ((34, 29), (35, 32), (39, 33), (42, 30), (40, 27), (37, 27))),
    ('Great Basin', 'desert', ((11, 45), (12, 50), (16, 51), (18, 48), (16, 44), (13, 43))),
    ('Columbia and Rocky Mountains', 'mountain', ((8, 51), (10, 58), (13, 60), (17, 56), (18, 51), (15, 47), (12, 48))),
    ('Alaska', 'boreal', ((3, 59), (5, 65), (10, 66), (14, 63), (12, 58), (7, 57))),
    ('Northwest Territories', 'boreal', ((13, 56), (14, 63), (19, 66), (24, 64), (24, 58), (19, 54))),
    ('Nunavut and Baffin', 'polar', ((23, 59), (25, 65), (31, 67), (39, 67), (38, 62), (31, 58))),
    ('Weagamow', 'boreal', ((21, 52), (22, 58), (28, 59), (30, 55), (27, 51))),
    ('Ungava', 'boreal', ((29, 55), (30, 62), (35, 64), (39, 61), (37, 55), (33, 53))),
    ('Adirondacks', 'mountain', ((28, 49), (28, 51), (30, 52), (31, 50), (30, 49))),
    ('Greenland', 'ice', ((37, 55), (40, 56), (43, 61), (42, 66), (38, 67), (36, 62))),
    ('Scandes', 'mountain', ((59, 57), (59, 62), (62, 65), (65, 63), (64, 58), (62, 56))),
    ('Alps west and east', 'mountain', ((56, 46), (58, 49), (62, 49), (64, 47), (61, 46))),
    ('Carpathians', 'mountain', ((65, 49), (67, 52), (70, 51), (70, 48), (68, 47))),
    ('Caucasus', 'mountain', ((74, 45), (76, 47), (80, 47), (81, 45), (78, 44))),
    ('High Atlas', 'mountain', ((49, 35), (51, 38), (54, 38), (56, 36), (53, 34))),
    ('Hakkari', 'mountain', ((76, 42), (77, 45), (80, 45), (81, 43), (79, 41))),
    ('Syrian desert', 'desert', ((76, 35), (77, 38), (80, 38), (81, 35), (79, 34))),
    ('Rub al Khali', 'desert', ((77, 29), (76, 32), (79, 35), (83, 34), (85, 31), (82, 28))),
    ('Nenets and Yamal', 'boreal', ((69, 61), (72, 66), (84, 67), (88, 63), (84, 59), (77, 59))),
    ('Western Siberia', 'boreal', ((81, 56), (81, 63), (86, 66), (92, 64), (93, 58), (87, 55))),
    ('Central Siberia', 'boreal', ((91, 58), (90, 65), (99, 67), (106, 65), (106, 59), (99, 57))),
    ('Eastern Siberia', 'boreal', ((105, 59), (105, 65), (115, 67), (123, 65), (122, 59), (115, 57))),
    ('Tian Shan', 'mountain', ((85, 47), (87, 51), (93, 51), (95, 48), (90, 46))),
    ('Pamir', 'mountain', ((85, 43), (85, 47), (88, 49), (91, 46), (89, 42))),
    ('Himalaya and Arunachal', 'mountain', ((89, 41), (91, 44), (97, 44), (102, 42), (101, 40), (96, 41), (92, 40))),
    ('Changtang', 'mountain', ((92, 44), (92, 47), (98, 48), (101, 46), (99, 43), (96, 43))),
    ('Qilian', 'mountain', ((96, 47), (97, 51), (100, 52), (103, 49), (102, 46))),
    ('Suleiman Range', 'mountain', ((84, 37), (85, 41), (88, 43), (90, 41), (88, 37), (86, 36))),
    ('Changbai', 'mountain', ((108, 50), (108, 53), (111, 55), (112, 52), (111, 49))),
    ('Arakan', 'mountain', ((96, 34), (97, 38), (99, 40), (100, 37), (98, 33))),
    ('Naga Hills', 'mountain', ((98, 39), (98, 41), (101, 42), (102, 40), (100, 38))),
    ('Gaoligong', 'mountain', ((99, 40), (100, 44), (103, 44), (104, 41), (102, 39))),
    ('Annamite Mountains', 'mountain', ((103, 33), (103, 37), (105, 39), (106, 36), (105, 32))),
    ('Borneo interior', 'rainforest', ((104, 25), (105, 29), (108, 29), (110, 27), (109, 24), (106, 24))),
    ('Papua interior', 'rainforest', ((114, 24), (116, 28), (120, 29), (123, 27), (122, 24), (118, 23))),
    ('Western and central Australia', 'desert', ((102, 13), (103, 20), (108, 23), (115, 22), (118, 17), (116, 11), (108, 10))),
)
# Huge World expands remote interiors, not Europe's settlement belt. These
# supplement the EU4-inspired inventory above; they are geographic abstractions,
# not claims that every tile was historically inaccessible. Coastal fringes,
# birth sites, the Sahel and the named route networks remain protected.
HUGE_WILDS = (
    ('Saharan interior extensions', 'desert', ((48, 32), (50, 37), (58, 37), (66, 37), (68, 31), (63, 29), (54, 29))),
    ('Congo southern interior', 'rainforest', ((60, 22), (62, 26), (68, 26), (70, 23), (68, 20), (63, 20))),
    ('Amazon southern interior', 'rainforest', ((28, 23), (31, 28), (39, 28), (42, 25), (40, 19), (34, 19))),
    ('Patagonian interior', 'desert', ((31, 5), (31, 12), (33, 14), (35, 12), (35, 7), (33, 5))),
    ('Canadian shield interior', 'boreal', ((16, 54), (18, 61), (26, 63), (33, 60), (35, 55), (29, 52), (23, 52))),
    ('Alaskan interior extensions', 'boreal', ((4, 57), (5, 64), (12, 65), (15, 61), (13, 56), (9, 55))),
    ('Siberian taiga interior', 'boreal', ((82, 56), (88, 61), (100, 63), (115, 62), (121, 58), (113, 55), (99, 55), (89, 55))),
    ('Gobi interior', 'desert', ((96, 49), (98, 53), (103, 54), (107, 52), (106, 49), (101, 48))),
    ('Australian interior extensions', 'desert', ((103, 12), (103, 21), (110, 24), (116, 22), (118, 17), (116, 10), (109, 10))),
)
# Open strategic routes through the surrounding barriers. These are traversable
# corridors, not prebuilt roads. Coordinates follow RFC's compressed projection.
CORRIDORS = (
    ((53, 28), (54, 32), .55), ((54, 32), (55, 37), .55), # western oasis route
    ((60, 28), (61, 33), .55), ((61, 33), (60, 37), .55), # Djado/Fezzan route
    ((69, 24), (69, 37), .85),                            # Nile
    ((73, 30), (75, 37), .65), ((75, 37), (77, 41), .65), # western Arabia/Levant
    ((78, 38), (86, 42), .65),                           # Persia
    ((83, 47), (90, 49), .6), ((90, 49), (102, 49), .6), # northern Silk Road
    ((90, 44), (99, 45), .55),                           # southern Tarim rim
    ((86, 41), (90, 40), .6), ((90, 40), (98, 37), .65), # Khyber/Ganges/Bengal
    ((25, 18), (28, 29), .65),                           # Andean approaches
    ((28, 27), (34, 27), .55), ((34, 27), (42, 28), .55),# Amazon trunk
    ((60, 23), (65, 23), .6), ((65, 23), (69, 24), .6), # lower Congo/lakes
    ((11, 48), (31, 48), .7),                            # southern Canada
    ((76, 54), (110, 54), .7),                           # southern Siberia
)

# Named route networks, not a guarantee that every coastline is connected.
# Waypoints use reference-map coordinates. Short mountain passes may be opened
# where the enlarged source peaks otherwise sever a documented land route.
HISTORICAL_ROUTES = (
    ('western trans-Saharan', ((51, 36), (54, 32), (53, 27))),
    ('Fezzan-Kanem', ((60, 38), (61, 33), (62, 28))),
    ('Nile', ((68, 35), (69, 30), (69, 25))),
    ('Arabian incense route', ((77, 31), (76, 34), (75, 37), (76, 41))),
    ('Persia-Bactria', ((79, 41), (83, 42), (86, 45))),
    ('western Alpine pass', ((59, 47), (58, 48), (58, 49))),
    ('Brenner approach', ((60, 47), (61, 48), (62, 49))),
    ('Caucasus northern access', ((76, 45), (77, 47), (77, 49))),
    ('northern Tarim and Hexi', ((86, 45), (90, 48), (95, 48), (99, 47), (102, 47), (106, 46))),
    ('southern Tarim', ((90, 48), (90, 45), (95, 45), (99, 47))),
    ('Khyber and Ganges', ((86, 45), (87, 41), (90, 40), (95, 38))),
    ('Bengal-Burma-Yunnan', ((95, 38), (98, 37), (99, 35), (102, 40))),
    ('mainland Southeast Asia', ((99, 35), (102, 34), (103, 36), (103, 38))),
    ('Congo river and lake approaches', ((60, 23), (64, 25), (67, 24), (70, 23))),
    ('Zambezi', ((64, 20), (68, 19), (72, 19))),
    ('Amazon river', ((28, 27), (34, 27), (39, 27))),
    ('Andean north-south', ((25, 29), (26, 25), (28, 20), (30, 15))),
    ('Canadian southern route', ((10, 52), (16, 50), (22, 50), (30, 48))),
    ('southern Siberia', ((76, 54), (90, 54), (101, 54), (113, 54))),
)
HUGE_ROUTES = (
    ('Tibetan valleys and eastern approaches', ((95, 43), (97, 43), (100, 42), (100, 40))),
    ('Tibet-Nepal-Ganges', ((95, 43), (94, 42), (94, 40), (93, 39))),
    ('southern Andes and central Chile', ((30, 15), (30, 13), (30, 10), (31, 8))),
    ('central Andes crossing to the Pampas', ((30, 13), (32, 13), (35, 12))),
    ('Alberta eastern foothills', ((15, 55), (17, 53), (18, 52))),
    ('Great Basin northern passes', ((13, 48), (15, 49), (16, 50), (18, 49))),
    ('central Andean plateau access', ((28, 23), (31, 22), (33, 20))),
)
ROUTE_STEPS = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
SHARED_EDGE_ROUTES = False


def open_routes(plots):
    """Protect connected, narrow paths; avoid water and prefer existing passes."""
    protected, opened_peaks = set(), set()
    def is_land(pos):
        return pos in plots and 'PlotType=3' not in plots[pos] and not any('FEATURE_ICE' in f for f in plots[pos])
    def snap(point):
        center = (axis(point[0]), axis(point[1], True))
        choices = [p for p in plots if is_land(p) and max(abs(p[0]-center[0]), abs(p[1]-center[1])) <= 2]
        if not choices:
            raise ValueError('Route waypoint has no nearby land: ' + str(point))
        return min(choices, key=lambda p: ((p[0]-center[0])**2+(p[1]-center[1])**2, 'PlotType=0' in plots[p], p))
    for name, waypoints in HISTORICAL_ROUTES:
        for a, b in zip(waypoints, waypoints[1:]):
            start, end = snap(a), snap(b)
            queue, costs, previous = [(0, start)], {start: 0}, {start: None}
            while queue:
                cost, pos = heapq.heappop(queue)
                if cost != costs[pos]:
                    continue
                if pos == end:
                    break
                x, y = pos
                for dx, dy in ROUTE_STEPS:
                    neighbor = (x + dx, y + dy)
                    if not is_land(neighbor):
                        continue
                    if (SHARED_EDGE_ROUTES and dx and dy and
                            (is_land((x + dx, y)) or is_land((x, y + dy)))):
                        # Follow land around corners. Diagonal-only isthmuses
                        # between water cells still need the normal Civ4 step.
                        continue
                    sx, sy = (neighbor[0]+.5)*124/WIDTH, (neighbor[1]+.5)*68/HEIGHT
                    if line_distance(sx, sy, a, b) > 3:
                        continue
                    step = 12 if 'PlotType=0' in plots[neighbor] else 1
                    score = cost + step
                    if score < costs.get(neighbor, float('inf')):
                        costs[neighbor], previous[neighbor] = score, pos
                        heapq.heappush(queue, (score, neighbor))
            if end not in previous:
                raise ValueError('Disconnected historical route: ' + name)
            pos = end
            while pos is not None:
                protected.add(pos)
                fields = plots[pos]
                if 'PlotType=0' in fields:
                    fields[fields.index('PlotType=0')] = 'PlotType=1'
                    opened_peaks.add(pos)
                pos = previous[pos]
    print('Historical route tiles: %d; mountain pass tiles opened: %d' % (len(protected), len(opened_peaks)))
    return protected


def ocean_ice(plots, origins):
    """Conservative permanent pack ice, not the seasonal winter maximum."""
    added = 0
    for pos, fields in plots.items():
        if 'PlotType=3' not in fields:
            continue
        x, y = origins[pos]
        arctic = y >= 66 or (y >= 64 and (x <= 37 or x >= 72)) or (y >= 62 and 20 <= x <= 38)
        # Tierra del Fuego reaches source row 3 in this compressed projection.
        # Explicitly preserve its southern sea lane rather than treating every
        # low row as equally far south. Only small Weddell/Ross fringes extend.
        cape_horn = 28 <= x <= 36 and 1 <= y <= 4
        antarctic = not cape_horn and (y <= 1 or (y <= 2 and (39 <= x <= 44 or 110 <= x <= 123)))
        if not (arctic or antarctic) or any('FEATURE_ICE' in f for f in fields):
            continue
        fields[:] = [f for f in fields if not f.startswith('FeatureType=')]
        fields.append('FeatureType=FEATURE_ICE, FeatureVariety=0')
        added += 1
    print('Additional permanent ocean ice:', added)


def line_distance(x, y, start, end):
    ax, ay = start
    dx, dy = end[0] - ax, end[1] - ay
    t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
    return ((x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2) ** .5


def in_polygon(x, y, vertices):
    inside = False
    ax, ay = vertices[-1]
    for bx, by in vertices:
        if ((bx - ax) * (y - ay) == (by - ay) * (x - ax) and
                min(ax, bx) <= x <= max(ax, bx) and min(ay, by) <= y <= max(ay, by)):
            return True
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
        ax, ay = bx, by
    return inside


def barrier_biome(fields, kind):
    if kind in ('desert', 'rainforest', 'boreal', 'polar', 'ice'):
        return True
    if kind == 'mountain':
        # Retain lowland approaches; existing peaks already form most ranges.
        return 'PlotType=1' in fields or 'TerrainType=TERRAIN_SNOW' in fields
    raise ValueError('Unknown wilderness biome: ' + kind)


# Reviewed off-channel alluvial fringes, in the reference projection. Plains
# represent seasonally watered soils/dry grazing here, not a universal fertile
# halo around rivers. The Nile's narrow valley is already represented by its
# river-adjacent floodplains; its outer copies retain underlying desert.
FLOODPLAIN_FRINGES = {
    (53, 31): 'Niger inland delta', (54, 31): 'Niger inland delta',
    (76, 38): 'Mesopotamian alluvium', (76, 41): 'Upper Mesopotamian steppe',
    (77, 38): 'Mesopotamian alluvium', (77, 39): 'Mesopotamian alluvium',
    (77, 40): 'Mesopotamian alluvium',
    (87, 39): 'Indus alluvial fringe',
}


# Coarse river corridors in RFC's compressed reference projection, not a soil
# raster. Only actual river banks qualify. Highlands, marshes, forest resources
# and mineral deposits are filtered separately. Do not turn every river into
# floodplain or use this feature to represent rain-fed black-earth/volcanic soil.
# Named middle/lower reaches follow the alluvial landform distinction in:
# https://www.fao.org/4/y1899e/y1899e07.htm
FLOODPLAIN_CORRIDORS = (
    ('Nile', ((69, 25), (69, 33), (68, 35)), .75),
    ('Tigris-Euphrates', ((76, 42), (77, 40), (78, 38)), 1.1),
    ('Euphrates western branch', ((75, 42), (76, 40), (77, 38)), .65),
    ('Indus', ((88, 42), (87, 38)), 1.),
    ('Ganges', ((90, 40), (93, 39), (96, 38)), 1.),
    ('Brahmaputra-Bengal', ((96, 40), (96, 38), (97, 37)), .8),
    ('Lower Yellow River', ((103, 47), (105, 46), (107, 46)), 1.),
    ('Yangtze', ((100, 43), (104, 43), (108, 43)), .9),
    ('Pearl River', ((104, 40), (106, 40)), .7),
    ('Red River', ((100, 38), (102, 37)), .7),
    ('Mekong', ((102, 37), (103, 35), (105, 32)), .8),
    ('Chao Phraya', ((100, 35), (100, 33)), .7),
    ('Irrawaddy', ((98, 37), (98, 34)), .7),
    ('Po', ((59, 47), (62, 47)), .7),
    ('Danube', ((62, 49), (65, 48), (68, 47)), .75),
    ('Lower Rhine', ((58, 51), (57, 53)), .6),
    ('Rhone', ((57, 48), (57, 45)), .55),
    ('Seine', ((54, 51), (56, 50)), .6),
    ('Dnieper', ((71, 53), (71, 50), (72, 49)), .7),
    ('Lower Volga', ((76, 55), (78, 52), (78, 49)), .7),
    ('Niger', ((53, 30), (55, 32), (57, 29), (59, 28)), .8),
    ('Senegal', ((50, 30), (52, 29)), .6),
    ('Zambezi', ((66, 20), (69, 19), (72, 19)), .7),
    ('Mississippi', ((23, 48), (23, 45), (24, 42), (25, 40)), .9),
    ('Missouri', ((18, 48), (21, 46), (23, 45)), .75),
    ('Ohio', ((24, 46), (27, 47)), .65),
    ('St Lawrence', ((27, 50), (30, 52), (33, 52)), .6),
    ('Orinoco', ((28, 32), (32, 31)), .8),
    ('Amazon', ((28, 27), (34, 27), (39, 27)), .7),
    ('Parana-Paraguay', ((37, 20), (37, 16), (38, 12)), .8),
    ('Murray-Darling', ((116, 16), (115, 13), (113, 11)), .7),
)


def river_banks(plots):
    """Civ4 stores south/east edges, including a neighbour's north/west bank."""
    result = set()
    for (x, y), fields in plots.items():
        if 'isNOfRiver' in fields or 'isNOfRiver=1' in fields:
            result.update(((x, y), (x, y - 1)))
        if 'isWOfRiver' in fields or 'isWOfRiver=1' in fields:
            result.update(((x, y), ((x + 1) % WIDTH, y)))
    return result


def place_floodplains(plots, excluded=()):
    """Author selected alluvial river banks without altering terrain/resources."""
    from large_world_resources import MINERALS
    banks, excluded = river_banks(plots), set(excluded)
    counts, woodland, removed = Counter(), 0, 0
    allowed_terrain = {'TerrainType=TERRAIN_DESERT', 'TerrainType=TERRAIN_PLAINS',
                       'TerrainType=TERRAIN_GRASS'}
    for pos, fields in plots.items():
        feature = next((f for f in fields if f.startswith('FeatureType=')), '')
        existing = feature.startswith('FeatureType=FEATURE_FLOOD_PLAINS')
        legal = (pos in banks and pos not in excluded and 'PlotType=2' in fields
                 and bool(allowed_terrain.intersection(fields)))
        if existing:
            if legal:
                counts['Retained authored floodplains'] += 1
            else:
                fields.remove(feature)
                removed += 1
            continue
        if not legal:
            continue
        # Wetlands, oases and wilderness features keep their separate ecology.
        wooded = feature.startswith(('FeatureType=FEATURE_FOREST,', 'FeatureType=FEATURE_JUNGLE,'))
        if feature and not wooded:
            continue
        bonus = next((f[len('BonusType=BONUS_'):] for f in fields
                      if f.startswith('BonusType=BONUS_')), '')
        if bonus in MINERALS:
            continue
        if wooded:
            if bonus and bonus not in ('WHEAT', 'RICE', 'CORN', 'COTTON', 'SUGAR'):
                continue
            if any(f in fields for f in ('ImprovementType=IMPROVEMENT_LUMBERMILL',
                                          'ImprovementType=IMPROVEMENT_CAMP')):
                continue
        x, y = pos
        rx, ry = (x + .5) * 124 / WIDTH - .5, (y + .5) * 68 / HEIGHT - .5
        for name, path, radius in FLOODPLAIN_CORRIDORS:
            if any(line_distance(rx, ry, a, b) <= radius for a, b in zip(path, path[1:])):
                if feature:
                    fields.remove(feature)
                    woodland += 1
                fields.append('FeatureType=FEATURE_FLOOD_PLAINS, FeatureVariety=0')
                counts[name] += 1
                break
    print('Floodplain placement by corridor:', dict(counts))
    print('Floodplain riparian woodland replaced: %d; invalid/excluded removed: %d' % (woodland, removed))
    return counts


# Regional soil belts, not a universal food bonus. The reference projection is
# deliberately coarse; selected open farmland represents rich soils beyond the
# active alluvial reaches. Preserve every existing feature and all base terrain.
FERTILE_SOIL_REGIONS = (
    ('Central European loess', ((55, 49), (62, 48), (67, 50), (65, 52), (58, 53), (55, 51))),
    ('Pontic black-earth belt', ((68, 49), (73, 49), (77, 51), (76, 54), (71, 54), (68, 52))),
    ('North American prairies', ((17, 45), (23, 44), (25, 48), (22, 52), (18, 53), (16, 50))),
    ('Pampas', ((35, 8), (39, 9), (41, 13), (38, 16), (35, 14))),
    ('Chinese loess margin', ((100, 44), (103, 44), (104, 46), (102, 48), (99, 47))),
)


def place_fertile_soil(plots):
    """Static +1 food feature on selected flat open plains/grassland only."""
    counts = Counter()
    for (x, y), fields in plots.items():
        feature = next((f for f in fields if f.startswith('FeatureType=')), '')
        if feature.startswith('FeatureType=FEATURE_FERTILE_SOIL'):
            counts['Retained fertile soil'] += 1
            continue
        if feature or 'PlotType=2' not in fields or not any(
                f in fields for f in ('TerrainType=TERRAIN_PLAINS', 'TerrainType=TERRAIN_GRASS')):
            continue
        # Stable across dates and regenerations, without consuming gameplay RNG.
        if ((x * 73856093) ^ (y * 19349663)) % 100 >= 40:
            continue
        rx, ry = (x + .5) * 124 / WIDTH - .5, (y + .5) * 68 / HEIGHT - .5
        for name, polygon in FERTILE_SOIL_REGIONS:
            if in_polygon(rx, ry, polygon):
                fields.append('FeatureType=FEATURE_FERTILE_SOIL, FeatureVariety=0')
                counts[name] += 1
                break
    print('Fertile soil placement by region:', dict(counts))
    return counts


def refresh_xl_features(floodplains=False, fertile_soil=False):
    """Update only selected feature lines; preserve all scenario payloads."""
    from indian_scenarios import HARAPPAN_DRYING
    for path in sorted((MOD / 'PublicMaps').glob('Start * XL - *.CivBeyondSwordWBSave')):
        source = path.read_text(encoding='utf-8-sig')
        plots = {}
        pattern = r'BeginPlot\b(.*?)EndPlot'
        for block in re.findall(pattern, source, re.S):
            pos = tuple(map(int, re.search(r'x=(\d+),y=(\d+)', block).groups()))
            surface = re.sub(r'Begin(City|Unit)\b.*?End\1', '', block, flags=re.S)
            plots[pos] = [line.strip() for line in surface.splitlines() if line.strip()]
        excluded = set()
        if '800BC' in path.name:
            excluded = {pos for year, sites in HARAPPAN_DRYING for pos in sites if year <= -800}
        print(path.name)
        if floodplains:
            place_floodplains(plots, excluded)
        if fertile_soil:
            place_fertile_soil(plots)

        def update(match):
            block = match[1]
            pos = tuple(map(int, re.search(r'x=(\d+),y=(\d+)', block).groups()))
            feature = next((f for f in plots[pos] if f.startswith('FeatureType=')), '')
            old = re.search(r'^[ \t]*FeatureType=[^\r\n]*(?:\r?\n)?', block, re.M)
            if old:
                replacement = '\t' + feature + '\n' if feature else ''
                block = block[:old.start()] + replacement + block[old.end():]
            elif feature:
                block = re.sub(r'(^[ \t]*x=\d+,y=\d+[^\r\n]*\r?\n)',
                               lambda m: m[0] + '\t' + feature + '\n', block, count=1, flags=re.M)
            return 'BeginPlot' + block + 'EndPlot'

        path.write_text(re.sub(pattern, update, source, flags=re.S), encoding='utf-8', newline='\n')


def harappan_floodplains(plots):
    """Concentrate the opening cities on a shared, drought-exposed corridor."""
    from indian_scenarios import HARAPPAN_CITIES
    from IndianCivsData import HARAPPAN_CHANNEL, HARAPPAN_FLOODPLAINS
    # Reclaim the upper alluvial block for early farming. The lower riverbank
    # at (139, 60) and (139, 61) retains its two local wetlands.
    reclaimed = {(139, 62): 'TERRAIN_DESERT',
                 (140, 62): 'TERRAIN_GRASS', (141, 62): 'TERRAIN_GRASS',
                 (140, 61): 'TERRAIN_GRASS', (141, 61): 'TERRAIN_PLAINS'}
    for site, terrain in reclaimed.items():
        fields = plots.get(site, [])
        if 'TerrainType=TERRAIN_MARSH' not in fields:
            continue
        fields[:] = [f for f in fields if not f.startswith(
            ('TerrainType=', 'FeatureType=FEATURE_MUD', 'BonusType=BONUS_SWAMP'))]
        fields.append('TerrainType=' + terrain)
        if terrain == 'TERRAIN_DESERT':
            fields.append('FeatureType=FEATURE_FLOOD_PLAINS, FeatureVariety=0')
    for x, y, side, flow in HARAPPAN_CHANNEL:
        fields = plots[x, y]
        river, direction = (('isNOfRiver', 'RiverWEDirection') if side == 0
                            else ('isWOfRiver', 'RiverNSDirection'))
        fields[:] = [f for f in fields if f != river and
                     not f.startswith((river + '=', direction + '='))]
        fields.extend((river, direction + '=' + str(flow)))
    original = ((139, 62), (139, 63), (139, 64), (140, 63),
                (140, 64), (140, 65), (141, 65), (145, 65))
    for site in original + HARAPPAN_FLOODPLAINS:
        fields = plots[site]
        fields[:] = [f for f in fields if not f.startswith(
            ('TerrainType=', 'FeatureType=', 'PlotType='))]
        fields.extend(('PlotType=2', 'TerrainType=TERRAIN_DESERT',
                       'FeatureType=FEATURE_FLOOD_PLAINS, FeatureVariety=0'))
    # Keep nearby pasture/crop bonuses, but remove the broad grassland fallback.
    # These cities must share the floodplain food rather than each having an
    # independent fertile hinterland. Clear woodland here without adding hammers.
    for (x, y), fields in plots.items():
        if not (140 <= x <= 144 and 61 <= y <= 68):
            continue
        if 'TerrainType=TERRAIN_GRASS' in fields:
            fields[:] = ['TerrainType=TERRAIN_PLAINS' if f == 'TerrainType=TERRAIN_GRASS'
                         else f for f in fields if not f.startswith('FeatureType=FEATURE_FOREST')]
    for _, site, _ in HARAPPAN_CITIES:
        fields = plots[site]
        fields[:] = [f for f in fields if not f.startswith('BonusType=')]


def correct_floodplains(plots, origins):
    """Remove invalid features; preserve base terrain except reviewed fringes."""
    valleys, corrected = set(), Counter()
    for (x, y), fields in plots.items():
        if not any(f.startswith('FeatureType=FEATURE_FLOOD_PLAINS') for f in fields):
            continue
        valleys.add((x, y))
        river = ('isNOfRiver' in fields or 'isWOfRiver' in fields or
                 'isNOfRiver' in plots.get((x, y + 1), ()) or
                 'isWOfRiver' in plots.get(((x - 1) % WIDTH, y), ()))
        if river and 'PlotType=2' in fields and any('TerrainType=' + t in fields for t in
                ('TERRAIN_DESERT', 'TERRAIN_PLAINS', 'TERRAIN_GRASS')):
            continue
        fields[:] = [f for f in fields if not f.startswith('FeatureType=FEATURE_FLOOD_PLAINS')]
        if ('PlotType=2' in fields and 'TerrainType=TERRAIN_DESERT' in fields
                and origins[x, y] in FLOODPLAIN_FRINGES):
            fields[fields.index('TerrainType=TERRAIN_DESERT')] = 'TerrainType=TERRAIN_PLAINS'
        terrain = next(f.split('=')[1] for f in fields if f.startswith('TerrainType='))
        corrected[terrain] += 1
    print('Off-river/invalid floodplains replaced:', dict(corrected))
    return valleys


def refine_mountains(plots, source):
    """Reconstruct Huge relief instead of multiplying rectangular peak cells.

    Keep a summit in each original peak cell, but give enlarged outer copies
    hill shoulders where the continuous source relief falls away. No new peaks
    or lowland edits: the original range cores and isolated summits survive.
    """
    summits = {point: (axis(point[0]), axis(point[1], True))
               for point, fields in source.items() if 'PlotType=0' in fields}
    cores = set(summits.values())
    # Link adjacent source summits before trimming. This keeps continuous
    # ridges continuous rather than leaving spaced, isolated peak anchors.
    for (sx, sy), (ax, ay) in summits.items():
        for dx, dy in ((1, 0), (0, 1), (1, 1), (-1, 1)):
            end = summits.get((sx + dx, sy + dy))
            if end is None:
                continue
            bx, by = end
            steps = max(abs(bx - ax), abs(by - ay))
            cores.update((round(ax + (bx - ax) * n / steps),
                          round(ay + (by - ay) * n / steps))
                         for n in range(steps + 1))
    shoulders = set()
    for (x, y), fields in plots.items():
        if 'PlotType=0' not in fields:
            continue
        if (x, y) in cores:
            continue
        fx, fy = (x + .5) * 124 / WIDTH - .5, (y + .5) * 68 / HEIGHT - .5
        left, bottom = math.floor(fx), math.floor(fy)
        support = 0.
        for dx in (0, 1):
            for dy in (0, 1):
                point = ((left + dx) % 124, max(0, min(67, bottom + dy)))
                if 'PlotType=0' in source[point]:
                    support += (1 - abs(fx - left - dx)) * (1 - abs(fy - bottom - dy))
        # Trim the outer quarter of the interpolated peak field; summit
        # anchors and their links take precedence over this shoulder threshold.
        if support < .75:
            fields[fields.index('PlotType=0')] = 'PlotType=1'
            shoulders.add((x, y))
    print('Enlarged mountain edge tiles changed to foothills:', len(shoulders))
    return shoulders


def refine_starts(plots, source, profile_values):
    """Keep births beside their source rivers/shores after edge-based scaling."""
    def river(grid, point):
        x, y = point
        return any(flag in grid.get(pos, ()) for pos, flag in (
            (point, 'isNOfRiver'), (point, 'isWOfRiver'),
            ((x, y + 1), 'isNOfRiver'), ((x - 1, y), 'isWOfRiver')))

    def shore(grid, point, width, radius=1):
        x, y = point
        return any('PlotType=3' in grid.get(((x + dx) % width, y + dy), ())
                   for dx in range(-radius, radius + 1) for dy in range(-radius, radius + 1)
                   if dx or dy)

    resolved = {}
    def resolve(point, settlement=False):
        if not point:
            return point
        if point in resolved:
            return resolved[point]
        center = (axis(point[0]), axis(point[1], True))
        needs_river, needs_shore = river(source, point), shore(source, point, 124)
        choices = []
        for pos in footprint(point):
            fields = plots[pos]
            if not ('PlotType=1' in fields or 'PlotType=2' in fields):
                continue
            if any('_IMPASSABLE' in f or 'FEATURE_ICE' in f for f in fields):
                continue
            if needs_river and not river(plots, pos):
                continue
            if needs_shore and not shore(plots, pos, WIDTH):
                # A one-cell estuary can become two cells wide. Historical
                # cities prefer direct coast, but retain their river when the
                # two edges cannot share a tile in this source footprint.
                if not settlement or not shore(plots, pos, WIDTH, radius=2):
                    continue
            choices.append(pos)
        if not choices:
            raise ValueError('No matching river/shore birth tile in source footprint: ' + str(point))
        result = min(choices, key=lambda p: (needs_shore and not shore(plots, p, WIDTH),
                     (p[0] - center[0]) ** 2 + (p[1] - center[1]) ** 2, p))
        resolved[point] = result
        return result

    for key in ('Consts.tCapitals', 'Consts.tReserveCapitals'):
        profile_values[key] = tuple(resolve(point) for point in BASE.VALUES[key])
    capitals = list(profile_values['Consts.tCapitals'])
    for civilization, pos in XL_CAPITAL_OVERRIDES.items():
        capitals[civilization] = pos
    profile_values['Consts.tCapitals'] = tuple(capitals)
    # These setup routines can replace the ordinary capital table at runtime.
    for key in ('NativeAmerica.configureRegions.capital_1', 'NativeAmerica.configureRegions.capital_2',
                'Korea.setup.capital_1', 'Korea.setup.capital_2', 'Korea.setup.capital_3'):
        profile_values[key] = resolve(BASE.VALUES[key])
    # Historical city foundations suffer the same edge/center mismatch as
    # civilization births. Preserve their dates and owners while moving locally.
    for key, value in BASE.VALUES.items():
        if key.startswith('Barbs.l') and len(value) == 4 and isinstance(value[0], int):
            profile_values[key] = list(resolve(tuple(value[:2]), settlement=True)) + list(value[2:])
    print('Birth/setup river and shore corrections:',
          {point: pos for point, pos in resolved.items()
           if pos != (axis(point[0]), axis(point[1], True))})


def refine_historic_regions(plots):
    """Small authored lowlands inside overly broad enlarged mountain masks."""
    lowlands = {
        'Sichuan basin': ((161, 67), (162, 67), (162, 68), (163, 68), (164, 68), (165, 68)),
        'Wei and middle Yellow River valleys': ((162, 70), (163, 70), (164, 70), (165, 70)),
        'Red River delta': ((163, 60), (164, 60)),
    }
    protected = set()
    for name, points in lowlands.items():
        for pos in points:
            fields = plots[pos]
            old = next(f for f in fields if f.startswith('PlotType='))
            fields[fields.index(old)] = 'PlotType=2'
            protected.add(pos)
        print(name + ' protected lowland tiles:', len(points))
    # A short distributary joins the existing south-flowing Red River at
    # corner (163,60) to the coast at (165,60). The enlarged delta must not
    # separate its historical city tile from both river and coastal access.
    for pos in ((163, 60), (164, 60)):
        fields = plots[pos]
        fields[:] = [f for f in fields if f != 'isNOfRiver' and not f.startswith('RiverWEDirection=')]
        fields.extend(('isNOfRiver', 'RiverWEDirection=1'))
    # The source reduces Cyprus to one uninhabitable summit, while its copper
    # atlas marker lies on Syria. Retain an upland and add one coastal lowland.
    for pos, relief in (((114, 65), 2), ((115, 65), 1)):
        fields = plots[pos]
        fields[:] = [f for f in fields if not f.startswith(('PlotType=', 'TerrainType=', 'FeatureType='))]
        fields.extend(('TerrainType=TERRAIN_PLAINS', 'PlotType=%d' % relief))
        if relief == 1:
            fields.append('FeatureType=FEATURE_FOREST, FeatureVariety=0')
        protected.add(pos)
    return protected


def make_map(profile_values):
    source = (ROOT / 'tools/scenario_templates/disabled/Start 1 - 3000 BC.CivBeyondSwordWBSave').read_text(encoding='utf-8-sig')
    header = source.split('BeginPlot', 1)[0]
    blocks, placements = {}, {}
    for block in re.findall(r'BeginPlot\s*\n(.*?)EndPlot', source, re.S):
        x, y = map(int, re.search(r'x=(\d+),y=(\d+)', block).groups())
        payload = [m.group(0).strip() for m in re.finditer(r'Begin(City|Unit)\b.*?End\1', block, re.S)]
        if payload:
            placements[axis(x), axis(y, True)] = payload
        block = re.sub(r'\s*Begin(?:City|Unit)\b.*?End(?:City|Unit)', '', block, flags=re.S)
        fields = [s.strip() for s in block.splitlines() if s.strip()]
        blocks[x, y] = fields[1:]
    def plot_type(fields):
        return int(next(s.split('=')[1] for s in fields if s.startswith('PlotType=')))
    def usable(fields):
        return plot_type(fields) in (1, 2) and not any('FEATURE_ICE' in s for s in fields)
    baseline = sum(usable(fields) for fields in blocks.values())
    plots, origins = {}, {}
    for x in range(WIDTH):
        for y in range(HEIGHT):
            sx, sy = min(123, int((x + .5) * 124 / WIDTH)), min(67, int((y + .5) * 68 / HEIGHT))
            fields = []
            for s in blocks[sx, sy]:
                # Large World resources are authored independently, after all
                # terrain, routes and sea ice. Never inherit a source deposit.
                if s.startswith('BonusType='):
                    continue
                # Improvements are retained once, not multiplied by resizing.
                if s.startswith('ImprovementType=') and (x, y) != (axis(sx), axis(sy, True)):
                    continue
                if s.startswith(('TeamReveal=', 'Player')):
                    continue
                # Rivers run on cell edges: extend their length but never their width.
                # NOfRiver means the plot is NORTH of its south-edge river.
                if (s == 'isNOfRiver' or s.startswith('RiverWEDirection=')) and y != edge(sy, True):
                    continue
                if (s == 'isWOfRiver' or s.startswith('RiverNSDirection=')) and x != edge(sx + 1) - 1:
                    continue
                fields.append(s)
            plots[x, y], origins[x, y] = fields, (sx, sy)

    if NAME == 'Earth200x110':
        from large_world_coasts import refine as refine_coasts, near as coast_neighbours
        river_reference = {point: list(fields) for point, fields in plots.items()}
        from large_world_city_names import load_sites
        from large_world_islands import SMALL_SHAPES, CARIBBEAN_NAMES, ADDITIONS, JAPAN_CONNECTIONS
        coast_sites = set(placements) | resource_free_settlements(profile_values)
        coast_sites.update((x, y) for civ, x, y, name, variants in load_sites())
        coast_sites.update(set().union(*SMALL_SHAPES.values()))
        coast_sites.update(CARIBBEAN_NAMES)
        coast_sites.update(ADDITIONS)
        coast_sites.update(JAPAN_CONNECTIONS)
        from large_world_resources import XL_RESOURCE_REFUGES
        coast_sites.update(XL_RESOURCE_REFUGES)
        coast_sites.update(((109, 68), (109, 66), (106, 65), (110, 63),
                            (111, 64), (112, 63), (175, 49), (176, 50),
                            (183, 89), (184, 88)))
        birth_shores = set()
        for key in ('Consts.tCapitals', 'Consts.tReserveCapitals'):
            for point in BASE.VALUES[key]:
                if point:
                    birth_shores.update(footprint(point))
        for key in ('NativeAmerica.configureRegions.capital_1', 'NativeAmerica.configureRegions.capital_2',
                    'Korea.setup.capital_1', 'Korea.setup.capital_2', 'Korea.setup.capital_3'):
            birth_shores.update(footprint(BASE.VALUES[key]))
        for key, value in BASE.VALUES.items():
            if key.startswith('Barbs.l') and len(value) == 4 and isinstance(value[0], int):
                birth_shores.update(footprint(tuple(value[:2])))
        # XL also has authored founding sites which have no reference-map entry.
        birth_shores.update(tuple(value[:2]) for key, value in profile_values.items()
                            if key.startswith('Barbs.l') and len(value) == 4
                            and isinstance(value[0], int))
        coast_sites.update(birth_shores)
        for point in birth_shores:
            coast_sites.update(coast_neighbours(point))
        coast_original = refine_coasts(plots, origins, blocks, coast_sites)

    shoulders = refine_mountains(plots, blocks) if NAME == 'Earth200x110' else set()
    historic_sites = refine_historic_regions(plots) if NAME == 'Earth200x110' else set()
    # The coarse Amazon mask overlapped the Bolivian highlands. Keep this small
    # authored Altiplano belt as open upland terrain, with its source relief;
    # it must not turn Potosi and the plateau valleys into tropical wilderness.
    uplands = set()
    if NAME == 'Earth200x110':
        # Fine relief on the enlarged Greek projection. Keep Athens (109,67)
        # flat, distinguish Attic uplands and one Peloponnesian valley, and
        # give Crete a broken upland spine with three usable lowland tiles.
        for pos, relief in (((109, 68), 1), ((109, 66), 1), ((106, 65), 2),
                            ((110, 63), 1), ((111, 64), 1), ((112, 63), 1)):
            fields = plots[pos]
            old = next(f for f in fields if f.startswith('PlotType='))
            fields[fields.index(old)] = 'PlotType=%d' % relief
        # Productive cereal farmland beside Sparta, amid drier uplands.
        fields = plots[106, 65]
        terrain = next(f for f in fields if f.startswith('TerrainType='))
        fields[fields.index(terrain)] = 'TerrainType=TERRAIN_GRASS'
        # The source Venice/Aquileia cell is hills, interrupting the eastern
        # lowland. Flatten only its enlarged footprint, below the Alpine belt.
        for pos in footprint((61, 47)):
            fields = plots[pos]
            if 'PlotType=1' in fields:
                fields[fields.index('PlotType=1')] = 'PlotType=2'
        for point in ((31, 22), (32, 22), (32, 21), (33, 21), (32, 20), (33, 20)):
            for pos in footprint(point):
                fields = plots[pos]
                if 'PlotType=3' in fields:
                    continue
                terrain = next(f for f in fields if f.startswith('TerrainType='))
                fields[fields.index(terrain)] = 'TerrainType=TERRAIN_PLAINS'
                fields[:] = [f for f in fields if not f.startswith('FeatureType=FEATURE_JUNGLE')]
                uplands.add(pos)
        print('Andean plateau terrain tiles:', len(uplands))
    route_sites = open_routes(plots)
    if NAME == 'Earth200x110':
        refine_starts(plots, blocks, profile_values)

    island_regions = {}
    if NAME == 'Earth200x110':
        from large_world_city_names import load_sites
        from large_world_islands import refine
        island_starts = set(placements) | resource_free_settlements(profile_values)
        island_starts.update(tuple(value[:2]) for key, value in profile_values.items()
                             if key.startswith('Barbs.l') and len(value) == 4
                             and isinstance(value[0], int))
        naming_sites = {(x, y) for civ, x, y, name, variants in load_sites()}
        island_regions, removed = refine(
            plots, blocks, origins, island_starts, naming_sites,
            ROOT / 'docs/XLIslandReview.tsv')
        from large_world_coasts import repair_river_mouths
        repair_river_mouths(plots, river_reference)
    ocean_ice(plots, origins)
    if NAME == 'Earth200x110':
        from large_world_coasts import write_review
        write_review(plots, coast_original, ROOT / 'docs/XLCoastlineReview.tsv')

    anchors = list(profile_values['Consts.tCapitals'])
    if NAME == 'Earth200x110':
        anchors.append((141, 64)) # Harappa's separate 3000 BC profile.
    mali_valley = set()
    if NAME == 'Earth200x110':
        # The Sahara mask must not cut the inhabited Niger bend or the Sahel
        # immediately west of the inland delta. Preserve a narrow valley only.
        mali_valley = ({(82, 49), (83, 49), (89, 50), (89, 49), (90, 49), (91, 49)} |
                      {(91, 48)} | {(x, 47) for x in range(91, 97)})
    for key, value in profile_values.items():
        if key.startswith('Barbs.l') and len(value) == 4 and isinstance(value[0], int):
            anchors.append(tuple(value[:2]))
    candidates = []
    for (x, y), fields in plots.items():
        if not usable(fields):
            continue
        if (x, y) in mali_valley:
            continue
        if any(max(abs(x - ax), abs(y - ay)) <= 2 for ax, ay in anchors):
            continue
        sx, sy = origins[x, y]
        if any(line_distance(sx, sy, a, b) <= width for a, b, width in CORRIDORS):
            continue
        # Keep shorelines traversable; do not turn a peninsula into a wall.
        if any(plot_type(plots.get(((x + dx) % WIDTH, y + dy), ['PlotType=3'])) == 3
               for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
            continue
        for name, kind, vertices in WILDS:
            # Mountain polygons use destination-cell centers, avoiding another
            # source-sized staircase. Retain the newly authored foothills.
            px, py = sx, sy
            if kind == 'mountain' and NAME == 'Earth200x110':
                if (x, y) in shoulders:
                    continue
                px, py = (x + .5) * 124 / WIDTH - .5, (y + .5) * 68 / HEIGHT - .5
            if in_polygon(px, py, vertices) and barrier_biome(fields, kind):
                candidates.append((x, y, name))
                break
    # Births and historical settlement sites retain access. Villages inside a
    # wasteland move to accessible fringes; resources are authored afterward.
    protected = set(placements) | route_sites | uplands | historic_sites
    if NAME == 'Earth200x110':
        # A refined lake/sea shore can expose a formerly coastal naming site to
        # the inland wilderness mask. Keep authored towns habitable as before.
        protected.update(naming_sites)
        protected.update(XL_RESOURCE_REFUGES)
    for key in FOOTPRINT_KEYS - {'Victory.tMediterraneanExceptions', 'RiseAndFall.conquerorBlockedPlots'}:
        protected.update(profile_values[key])
    event_sites = set(anchors)
    candidate_sites = {(x, y) for x, y, region in candidates}
    safe = {pos for pos, fields in plots.items() if usable(fields) and pos not in candidate_sites and
            any(plot_type(plots.get(((pos[0] + dx) % WIDTH, pos[1] + dy), ['PlotType=3'])) == 3
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)))}
    # Only connected open land is a destination: a protected capital's small
    # clearing inside a wasteland must not count as its own access route.
    queue = deque(safe)
    while queue:
        x, y = queue.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                neighbor = ((x + dx) % WIDTH, y + dy)
                if (neighbor in plots and neighbor not in safe and neighbor not in candidate_sites
                        and usable(plots[neighbor])):
                    safe.add(neighbor)
                    queue.append(neighbor)
    for site in sorted(event_sites):
        protected.add(site)
        if not usable(plots[site]):
            continue
        queue, previous = deque([site]), {site: None}
        reached = None
        while queue:
            pos = queue.popleft()
            if pos in safe:
                reached = pos
                break
            x, y = pos
            for neighbor in (((x + dx) % WIDTH, y + dy)
                             for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy):
                if neighbor not in previous and neighbor in plots and usable(plots[neighbor]):
                    previous[neighbor] = pos
                    queue.append(neighbor)
        if reached is None:
            raise ValueError('No land access to historical site at ' + str(site))
        while reached is not None:
            protected.add(reached)
            safe.add(reached)
            reached = previous[reached]
    candidates = [entry for entry in candidates if entry[:2] not in protected]
    barrier_sites = {(x, y) for x, y, region in candidates}
    # Include newly opened historical access paths when relocating resources.
    accessible = safe | protected
    relocations = []
    for pos, fields in plots.items():
        if pos not in barrier_sites:
            continue
        for field in list(fields):
            if not field.startswith('ImprovementType='):
                continue
            prefix = field.split('=')[0] + '='
            destinations = []
            for target, target_fields in plots.items():
                if target not in accessible or target in barrier_sites or target in placements or not usable(target_fields):
                    continue
                if any(s.startswith(prefix) for s in target_fields):
                    continue
                dx, dy = abs(target[0] - pos[0]), abs(target[1] - pos[1])
                distance = min(dx, WIDTH - dx) ** 2 + dy ** 2
                if distance > 22 ** 2:
                    continue
                if (origins[pos][0] < 44) != (origins[target][0] < 44):
                    continue
                destinations.append((distance, target))
            if not destinations:
                raise ValueError('No nearby compatible fringe tile for %s at %s' % (field, pos))
            target = min(destinations)[1]
            target_fields = plots[target]
            target_fields.append(field)
            fields.remove(field)
            relocations.append((field, pos, target))
    before = sum(usable(fields) for fields in plots.values())
    barriers = Counter()
    kinds = dict((name, kind) for name, kind, polygon in WILDS)
    for x, y, region in candidates:
        fields = plots[x, y]
        terrain = next(s for s in fields if s.startswith('TerrainType='))
        kind = kinds[region]
        replacement = {'desert': 'TERRAIN_DESERT', 'ice': 'TERRAIN_SNOW', 'polar': 'TERRAIN_SNOW'}.get(kind, terrain.split('=')[1])
        if kind == 'rainforest' and replacement != 'TERRAIN_MARSH':
            replacement = 'TERRAIN_GRASS'
        fields[fields.index(terrain)] = 'TerrainType=' + replacement + '_IMPASSABLE'
        fields[:] = [s for s in fields if not s.startswith('FeatureType=')]
        if kind == 'mountain':
            fields[fields.index(next(s for s in fields if s.startswith('PlotType=')))] = 'PlotType=0'
        else:
            # Normal vegetation/ice remains the gameplay feature. The DLL adds
            # FEATURE_IMPASSABLE as display-only fog over impassable terrain.
            feature = None
            if replacement == 'TERRAIN_SNOW':
                feature = 'ICE'
            elif replacement == 'TERRAIN_MARSH':
                feature = 'MUD'
            elif kind == 'rainforest':
                feature = 'JUNGLE'
            elif kind == 'boreal':
                feature = 'FOREST'
            if feature:
                fields.append('FeatureType=FEATURE_%s, FeatureVariety=%d' % (feature, int(feature == 'FOREST')))
        barriers[region] += 1
    if NAME == 'Earth200x110':
        # Jerusalem sits in the Judean hills, west of the drier Jordan Valley.
        relief = {(118, 62): ('PLAINS', 1), (120, 63): ('PLAINS', 2)}
        # The Lhasa tributary and farmable pockets south of the plateau uplands.
        relief.update({(154, 69): ('GRASS', 2), (155, 69): ('GRASS', 2),
                       (155, 70): ('PLAINS', 2), (156, 71): ('PLAINS', 2)})
        # Lake Erhai and the small basin below it, enclosed by the Yunnan ranges.
        relief.update({(160, 68): ('COAST', 3), (160, 67): ('GRASS', 2),
                       (160, 66): ('GRASS', 2)})
        for pos, (terrain, plot) in relief.items():
            fields = plots[pos]
            fields[:] = [f for f in fields if not f.startswith(('TerrainType=', 'PlotType=', 'FeatureType='))]
            fields.extend(('TerrainType=TERRAIN_' + terrain, 'PlotType=%d' % plot))
        for y in range(68, 71):
            plots[155, y].extend(('isWOfRiver', 'RiverNSDirection=2'))
    # Every major birth must remain a legal land start, including future civs.
    for pos in profile_values['Consts.tCapitals']:
        if not usable(plots[pos]) or any('_IMPASSABLE' in s for s in plots[pos]):
            raise ValueError('Invalid civilization start: ' + str(pos))
    if NAME == 'Earth200x110':
        for pos in resource_free_settlements(profile_values) | event_sites | XL_FUTURE_CAPITALS:
            if not usable(plots[pos]) or any('_IMPASSABLE' in s for s in plots[pos]):
                raise ValueError('Invalid historical/setup site: ' + str(pos))
    # Resource history is a separate final authoring pass. It sees the finished
    # geography, including opened mountain passes and permanent ocean ice.
    review = NAME == 'Earth200x110'
    if review:
        # Peten/Belize and adjoining humid lowlands should surround the Maya
        # start with tropical forest. Resizing inherited an oversized clearing
        # south of the Yucatan jungle. Agriculture is cleared by the atlas below.
        maya_lowlands = ({(x, 57) for x in range(33, 37)} |
                        {(33, 58)} | {(x, 56) for x in range(35, 39)})
        for pos in maya_lowlands - resource_free_settlements(profile_values):
            fields = plots[pos]
            if (plot_type(fields) not in (1, 2) or
                    any(f.startswith('ImprovementType=') or '_IMPASSABLE' in f for f in fields)):
                continue
            fields[:] = [f for f in fields if not f.startswith('FeatureType=')]
            fields.append('FeatureType=FEATURE_JUNGLE, FeatureVariety=0')
        # Complete humid forest belts in the southern Western Ghats and
        # Bengal/Assam. Retain the drier Deccan and northwest's existing cover.
        india_wet_forests = {(145, 51), (145, 50), (146, 49),
                             (154, 64), (154, 63), (156, 64), (157, 64)}
        for pos in india_wet_forests - resource_free_settlements(profile_values):
            fields = plots[pos]
            if (plot_type(fields) not in (1, 2) or
                    not any(f in fields for f in ('TerrainType=TERRAIN_GRASS', 'TerrainType=TERRAIN_PLAINS')) or
                    any(f.startswith(('FeatureType=', 'ImprovementType=')) for f in fields)):
                continue
            fields.append('FeatureType=FEATURE_JUNGLE, FeatureVariety=0')
    valleys = correct_floodplains(plots, origins) if review else set()
    if review:
        valleys.update(((154, 69), (155, 69), (155, 70), (160, 66), (160, 67)))
    from large_world_resources import place_resources, FIELDS
    event_fisheries = ()
    if review:
        # These two founding events install fishing boats on an existing bonus.
        # Reserve their coastal beds before placing the general resource atlas.
        event_fisheries = (
            ('CRAB', 'Gadir crab', profile_values['Barbs.plot_1']),
            ('CLAM', 'Karalis shellfish', profile_values['Barbs.plot_2']),
        )
    place_resources(plots, origins, axis, DATA, NAME, ATLAS_NAME,
                    review=review, protected=protected, valleys=valleys,
                    event_fisheries=event_fisheries,
                    island_regions=island_regions,
                    settlements=(resource_free_settlements(profile_values) | XL_FUTURE_CAPITALS) if review else ())
    if review:
        # Open dry savanna replaces the Sahara's southern encroachment;
        # preserve genuine river floodplains and the inland delta's marsh.
        for pos in mali_valley:
            fields = plots[pos]
            if ('TerrainType=TERRAIN_DESERT' in fields and
                    not any(f.startswith('FeatureType=FEATURE_FLOOD_PLAINS') for f in fields)):
                fields[fields.index('TerrainType=TERRAIN_DESERT')] = 'TerrainType=TERRAIN_PLAINS'
        # Seasonal woodland marks the savanna/Guinean forest transition.
        # Keep the wetter coastal rainforest farther south intact.
        mali_woodlands = {(79, 48), (80, 48), (79, 47), (80, 47),
                          (87, 47), (88, 47), (85, 46), (86, 46)}
        for pos in mali_woodlands:
            fields = plots[pos]
            fields[:] = ['FeatureType=FEATURE_FOREST, FeatureVariety=0'
                         if f.startswith('FeatureType=FEATURE_JUNGLE') else f for f in fields]
        # Humid maritime/coastal Southeast Asia retains rainforest, including
        # wooded hills. Inland monsoon patches use deciduous forest instead.
        # Place this cover after the atlas so existing resource sites stay fixed.
        # Leave marshes, crop clearings and drier eastern islands alone.
        southeast_asia_forests = {
            'JUNGLE': {
                (158, 58), (158, 59), (159, 58), (159, 59), (161, 57),
                (163, 53), (164, 53), (165, 58), (165, 59), (166, 58),
                (166, 53), (166, 54), (166, 56), (167, 54), (167, 55), (167, 56),
                (163, 47), (163, 48), (164, 48),
                (158, 48), (159, 48), (159, 47), (160, 44), (161, 43), (162, 43),
                (168, 40), (169, 40), (169, 41), (170, 40), (170, 41),
                (175, 58), (176, 50), (175, 49), (175, 45), (175, 43),
            },
            'FOREST': {(163, 55), (164, 55), (163, 56), (164, 56),
                       (165, 56), (163, 57), (163, 60), (164, 60)},
        }
        for feature, sites in southeast_asia_forests.items():
            for pos in sites - resource_free_settlements(profile_values):
                fields = plots[pos]
                if (plot_type(fields) not in (1, 2) or
                        not any(f in fields for f in ('TerrainType=TERRAIN_GRASS', 'TerrainType=TERRAIN_PLAINS')) or
                        any(f.startswith(('FeatureType=', 'ImprovementType=')) for f in fields) or
                        any('BonusType=BONUS_' + bonus in fields for bonus in FIELDS)):
                    continue
                fields.append('FeatureType=FEATURE_%s, FeatureVariety=0' % feature)
        # Uruk has no starting culture. Keep its western farm in the first ring
        # rather than two tiles away after scaling the standard map.
        plots[123, 62].remove('ImprovementType=IMPROVEMENT_FARM')
        plots[124, 62].append('ImprovementType=IMPROVEMENT_FARM')
    for old, new in [('grid width=124', 'grid width=%d' % WIDTH), ('grid height=68', 'grid height=%d' % HEIGHT),
                     ('num plots written=8432', 'num plots written=%d' % (WIDTH * HEIGHT)),
                     ('Description=TXT_KEY_RHYES_WB_DESC', 'Description=' + DESCRIPTION)]:
        header = header.replace(old, new)
    # Explicit initial starts; the existing RiseAndFall setup supplies their units.
    if NAME == 'Earth200x110':
        header = re.sub(r'Calendar=CALENDAR_DEFAULT[ \t]*', 'Calendar=CALENDAR_DEFAULT\n\tSpeed=GAMESPEED_XL', header, count=1)
    players = re.findall(r'BeginPlayer\s*\n.*?EndPlayer', header, re.S)
    for i, player in enumerate(players):
        changed = re.sub(r'(StartingX=)(\d+)', lambda m: m[1] + str(axis(int(m[2]))), player)
        changed = re.sub(r'(StartingY=)(\d+)', lambda m: m[1] + str(axis(int(m[2]), True)), changed)
        if i < 4 or (NAME == 'Earth200x110' and i in XL_CAPITAL_OVERRIDES):
            x, y = profile_values['Consts.tCapitals'][i]
            changed = changed.replace('EndPlayer', '\tStartingX=%d\n\tStartingY=%d\nEndPlayer' % (x, y))
        if NAME == 'Earth200x110' and i == 1:
            changed = changed.replace('CIVILIZATION_INDIA', 'CIVILIZATION_HARAPPA')
            changed = changed.replace('LEADER_ASOKA', 'LEADER_HARAPPAN_COUNCIL')
            changed = changed.replace('PLAYERCOLOR_PURPLE', 'PLAYERCOLOR_ORANGE')
            changed = re.sub(r'StartingX=\d+', 'StartingX=141', changed)
            changed = re.sub(r'StartingY=\d+', 'StartingY=64', changed)
        header = header.replace(player, changed, 1)
    if NAME == 'Earth200x110':
        teams = list(re.finditer(r'BeginTeam\b.*?EndTeam', header, re.S))
        team = teams[1]
        header = header[:team.start()] + team[0].replace('TECH_MYSTICISM', 'TECH_AGRICULTURE') + header[team.end():]
    if NAME == 'Earth200x110':
        harappan_floodplains(plots)
        place_floodplains(plots)
        place_fertile_soil(plots)
    output = [header.rstrip() + '\n']
    for (x, y), fields in plots.items():
        output.append('BeginPlot\n\tx=%d,y=%d\n\t%s\nEndPlot\n' %
                      (x, y, '\n\t'.join(fields + placements.get((x, y), []))))
    output.append('BeginSign\nEndSign\n' if 'BeginSign' in source else '')
    from indian_scenarios import apply_indian_civs, reserve_xl_successors
    text = apply_indian_civs(''.join(output), NAME == 'Earth200x110')
    if NAME == 'Earth200x110':
        text = reserve_xl_successors(text)
    TARGET.write_text(text, encoding='utf-8', newline='\n')
    print('Reference passable land: %d; enlarged before barriers: %d; final: %d (%+.2f%%)' %
          (baseline, before, before - len(candidates), 100 * ((before - len(candidates)) / baseline - 1)))
    print('Impassable additions:', dict(barriers))
    print('Improvements moved to nearby fringes:', len(relocations))
    if relocations:
        print('Longest relocation: %.1f tiles' % max(((a[0]-b[0])**2+(a[1]-b[1])**2)**.5
                                                    for field, a, b in relocations))
    return {s.split('=')[1] for fields in plots.values() for s in fields if s.startswith('TerrainType=') and '_IMPASSABLE' in s}


def terrain_xml(used):
    path = MOD / 'Assets/XML/Terrain/CIV4TerrainInfos.xml'
    text = path.read_text(encoding='utf-8')
    # Keep existing appended terrain IDs stable when a map stops using a biome.
    used = set(used) | set(re.findall(r'<Type>(TERRAIN_[A-Z]+_IMPASSABLE)</Type>', text))
    text = re.sub(r'\s*<TerrainInfo>\s*<Type>TERRAIN_[A-Z]+_IMPASSABLE</Type>.*?</TerrainInfo>', '', text, flags=re.S)
    additions = []
    for name in sorted(used):
        original = name.removesuffix('_IMPASSABLE')
        block = re.search(r'<TerrainInfo>\s*<Type>' + original + r'</Type>.*?</TerrainInfo>', text, re.S)[0]
        block = block.replace('<Type>' + original + '</Type>', '<Type>' + name + '</Type>')
        block = re.sub(r'<Description>.*?</Description>', '<Description>TXT_KEY_ARFC_IMPASSABLE_LAND</Description>', block)
        block = re.sub(r'<Civilopedia>.*?</Civilopedia>', '<Civilopedia>TXT_KEY_ARFC_IMPASSABLE_LAND_PEDIA</Civilopedia>', block)
        block = block.replace('<bImpassable>0', '<bImpassable>1').replace('<bFound>1', '<bFound>0')
        block = block.replace('<bFoundCoast>1', '<bFoundCoast>0').replace('<bFoundFreshWater>1', '<bFoundFreshWater>0')
        block = re.sub(r'<iYield>\d+</iYield>', '<iYield>0</iYield>', block)
        additions.append('\t\t' + block + '\n')
    text = text.replace('\t</TerrainInfos>', ''.join(additions) + '\t</TerrainInfos>')
    path.write_text(text, encoding='utf-8', newline='\n')


def feature_xml():
    """One display-only fog feature; normal plot features remain unchanged."""
    path = MOD / 'Assets/XML/Terrain/CIV4FeatureInfos.xml'
    text = path.read_text(encoding='utf-8')
    retired = 'DEEP_DESERT|DEEP_JUNGLE|REMOTE_FOREST|FROZEN_WILDERNESS'
    text = re.sub(r'\s*<FeatureInfo>\s*<Type>FEATURE_(?:' + retired + r')</Type>.*?</FeatureInfo>', '', text, flags=re.S)
    block = re.search(r'<FeatureInfo>\s*<Type>FEATURE_FALLOUT</Type>.*?</FeatureInfo>', text, re.S)[0]
    for tag, value in (('Type', 'FEATURE_IMPASSABLE'), ('Description', 'TXT_KEY_ARFC_IMPASSABLE_LAND'),
                       ('Civilopedia', 'TXT_KEY_ARFC_IMPASSABLE_LAND_PEDIA'), ('ArtDefineTag', 'ART_DEF_FEATURE_IMPASSABLE')):
        block = re.sub('<' + tag + '>.*?</' + tag + '>', '<' + tag + '>' + value + '</' + tag + '>', block, flags=re.S)
    for tag in ('YieldChanges', 'RiverYieldChange', 'HillsYieldChange', 'FootstepSounds', 'TerrainBooleans'):
        block = re.sub(r'<' + tag + r'(?:\s*/>|>.*?</' + tag + r'>)', '<' + tag + '/>', block, flags=re.S)
    for tag in ('iAppearance', 'iDisappearance', 'iGrowth', 'iTurnDamage', 'iHealthPercent', 'iDefense',
                'bNoCoast', 'bNoRiver', 'bNoAdjacent', 'bRequiresFlatlands', 'bRequiresRiver', 'bAddsFreshWater'):
        block = re.sub('<' + tag + '>.*?</' + tag + '>', '<' + tag + '>0</' + tag + '>', block)
    for tag in ('bImpassable', 'bNoCity', 'bNoImprovement', 'bNukeImmune'):
        block = re.sub('<' + tag + '>.*?</' + tag + '>', '<' + tag + '>1</' + tag + '>', block)
    block = re.sub('<iAdvancedStartRemoveCost>.*?</iAdvancedStartRemoveCost>', '<iAdvancedStartRemoveCost>-1</iAdvancedStartRemoveCost>', block)
    # Preserve feature IDs when later display features (e.g. gold) follow fog.
    existing = r'<FeatureInfo>\s*<Type>FEATURE_IMPASSABLE</Type>.*?</FeatureInfo>'
    if re.search(existing, text, re.S):
        text = re.sub(existing, lambda _: block, text, flags=re.S)
    else:
        text = re.sub(r'\s*</FeatureInfos>', '\n\t\t' + block + '\n\t</FeatureInfos>', text)
    path.write_text(text, encoding='utf-8', newline='\n')
    path = MOD / 'Assets/XML/Art/CIV4ArtDefines_Feature.xml'
    text = path.read_text(encoding='utf-8')
    text = re.sub(r'\s*<FeatureArtInfo>\s*<Type>ART_DEF_FEATURE_(?:DEEP_DESERT|DEEP_JUNGLE|FROZEN_WILDERNESS)</Type>.*?</FeatureArtInfo>', '', text, flags=re.S)
    block = re.search(r'<FeatureArtInfo>\s*<Type>ART_DEF_FEATURE_FALLOUT</Type>.*?</FeatureArtInfo>', text, re.S)[0]
    block = block.replace('ART_DEF_FEATURE_FALLOUT', 'ART_DEF_FEATURE_IMPASSABLE')
    block = re.sub(r'<ModelFile>.*?</ModelFile>', '<ModelFile>Art/Terrain/Features/Wasteland/ImpassableFog.nif</ModelFile>', block)
    button = ',Art/Interface/Buttons/BaseTerrain/Desert.dds,Art/Interface/Buttons/BaseTerrain_TerrainFeatures_Atlas.dds,2,1'
    for tag in ('Button', 'VarietyButton'):
        block = re.sub('<' + tag + '>.*?</' + tag + '>', '<' + tag + '>' + button + '</' + tag + '>', block)
    # The engine uses the plot's normal feature variety when drawing an
    # additional entity. Support all three forest varieties, like herd overlays.
    variety = re.search(r'<FeatureVariety>.*?</FeatureVariety>', block, re.S)[0]
    block = block.replace(variety, '\n'.join([variety] * 3))
    existing = r'<FeatureArtInfo>\s*<Type>ART_DEF_FEATURE_IMPASSABLE</Type>.*?</FeatureArtInfo>'
    if re.search(existing, text, re.S):
        text = re.sub(existing, lambda _: block, text, flags=re.S)
    else:
        text = re.sub(r'\s*</FeatureArtInfos>', '\n\t\t' + block + '\n\t</FeatureArtInfos>', text)
    path.write_text(text, encoding='utf-8', newline='\n')


def main():
    global WIDTH, HEIGHT, NAME, TARGET, DESCRIPTION, ATLAS_NAME, WILDS, HISTORICAL_ROUTES, SHARED_EDGE_ROUTES
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--huge', action='store_true', default=True,
                        help='Compatibility flag: XL is now the default and only maintained map.')
    parser.add_argument('--city-names-only', action='store_true',
                        help='Refresh naming grids and profile only; leave terrain/resources unchanged.')
    parser.add_argument('--floodplains-only', action='store_true',
                        help='Refresh only floodplain placement on both maintained XL maps.')
    parser.add_argument('--fertile-soil-only', action='store_true',
                        help='Add fertile soil on selected open tiles in both maintained XL maps.')
    args = parser.parse_args()
    if args.floodplains_only or args.fertile_soil_only:
        if args.city_names_only:
            parser.error('Feature-only refresh cannot combine with --city-names-only')
        WIDTH, HEIGHT = 200, 110
        refresh_xl_features(args.floodplains_only, args.fertile_soil_only)
        return
    if args.huge:
        WIDTH, HEIGHT = 200, 110
        NAME = 'Earth200x110'
        TARGET = MOD / 'PublicMaps/Start 1 XL - 3000BC.CivBeyondSwordWBSave'
        DESCRIPTION = 'TXT_KEY_ARFC_HUGE_WORLD_DESC'
        ATLAS_NAME = 'HugeWorldResources.tsv'
        WILDS = WILDS + HUGE_WILDS
        HISTORICAL_ROUTES = HISTORICAL_ROUTES + HUGE_ROUTES
        # Continuous shared-edge paths avoid corner-only gaps through the
        # enlarged peak blocks. Keep passes narrow rather than flattening ranges.
        SHARED_EDGE_ROUTES = True
    v = values()
    if not args.city_names_only:
        used = make_map(v)
        write_data(DATA / (NAME + 'Values.py'), {'VALUES': v})
        write_data(DATA / (NAME + 'Native.py'), {'VALUES': native()})
    if NAME == 'Earth200x110':
        from large_world_city_names import validate_sites
        validate_sites(TARGET.read_text(encoding='utf-8-sig'))
    refinements = {}
    grids = {
        'SETTLEMENTS': compact(BASE.SETTLERS),
        'CITY_NAMES': compact(BASE.VALUES['CityNameManager.tCityMap'], city_names=True,
                              refinements=refinements),
        'WAR_MAPS': compact(BASE.VALUES['AIWars.tWarsMap'])}
    if NAME == 'Earth200x110':
        grids['CITY_NAME_REFINEMENTS'] = refinements
    write_data(DATA / (NAME + 'Grids.py'), grids)
    # Emit continent rectangles using full source-cell extents as well.
    wrapper = ('# Generated by tools/generate_large_world.py. Python 2.4.\n'
               'from {name}Values import VALUES\n'
               'from {name}Native import VALUES as NATIVE\n'
               'from {name}Grids import SETTLEMENTS, CITY_NAMES, WAR_MAPS\n'
               'from SparseGrids import expand\n\n'
               'WIDTH = {width}\nHEIGHT = {height}\nAREA_COUNT = 3\nAREAS = ').format(name=NAME, width=WIDTH, height=HEIGHT)
    areas = [(group,) + rectangle((west, south, east, north))
             for group, west, south, east, north in BASE.AREAS]
    wrapper += pprint.pformat(areas, width=110) + '\n\n'
    wrapper += ("SETTLERS = expand(WIDTH, HEIGHT, SETTLEMENTS)\n"
                "VALUES['CityNameManager.tCityMap'] = expand(WIDTH, HEIGHT, CITY_NAMES)\n"
                "VALUES['AIWars.tWarsMap'] = expand(WIDTH, HEIGHT, WAR_MAPS)\n")
    if NAME == 'Earth200x110':
        wrapper += ('from Earth200x110Grids import CITY_NAME_REFINEMENTS\n'
                    "VALUES['CityNameManager.XLNames'] = CITY_NAME_REFINEMENTS\n")
    (DATA / (NAME + '.py')).write_text(wrapper, encoding='ascii')
    if not args.city_names_only:
        terrain_xml(used)
        feature_xml()


if __name__ == '__main__':
    main()
