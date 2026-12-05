"""Score the ancient milestones in testing/README.md from observer snapshots."""

import argparse
from collections import defaultdict
from pathlib import Path

from analyze_observer import records


UPPER_EGYPT = (108, 114, 50, 55)
LOWER_EGYPT = (109, 116, 56, 60)
AEGEAN = (105, 114, 63, 72)
PERSIAN_HEARTLAND = (128, 136, 60, 68)
PUNIC_FOOTHOLDS = ((81, 88, 65, 68), (93, 95, 67, 69), (96, 98, 65, 66))
ITALY = (94, 101, 69, 76)
ITALIAN_ISLAND_CELLS = {(94, 69), (94, 70)}
ATHENS = (109, 67)
BABYLON = (123, 65)
CARTHAGE = (94, 63)
ROME = (97, 71)
DEADLINES = (-1500, -400, -250, -1)


def city_count(sites, bounds):
    west, east, south, north = bounds
    return sum(west <= x <= east and south <= y <= north for x, y in sites)


def checkpoint_scores(year, record, roman_conquests):
    cities = {
        p['civilization'].removeprefix('CIVILIZATION_'): {(city['x'], city['y']) for city in p['city_details']}
        for p in record['players'] if p.get('major')
    }
    if year == -1500:
        egypt = cities.get('EGYPT', set())
        return {'Egypt: Upper and Lower Nile': bool(city_count(egypt, UPPER_EGYPT) and city_count(egypt, LOWER_EGYPT))}
    if year == -400:
        greece = cities.get('GREECE', set())
        persia = cities.get('PERSIA', set())
        return {
            'Greece: Athens and two Aegean cities': ATHENS in greece and city_count(greece, AEGEAN) >= 3,
            'Persia: heartland and Babylon': BABYLON in persia and city_count(persia, PERSIAN_HEARTLAND) > 0,
            'Guardrail: Rome holds Athens by 400 BC': ATHENS in cities.get('ROME', set()),
        }
    rome = cities.get('ROME', set())
    if year == -250:
        carthage = cities.get('CARTHAGE', set())
        return {
            'Carthage: capital and western foothold': CARTHAGE in carthage and any(city_count(carthage, area) for area in PUNIC_FOOTHOLDS),
            'Rome: capital and two Italian cities': ROME in rome and city_count(rome - ITALIAN_ISLAND_CELLS, ITALY) >= 3,
            'Guardrail: Rome holds Carthage by 250 BC': CARTHAGE in rome,
        }
    egypt = city_count(rome, LOWER_EGYPT) > 0
    held_conquests = roman_conquests & rome
    conquered = bool({ATHENS, CARTHAGE} & held_conquests or city_count(held_conquests, LOWER_EGYPT))
    return {
        'Rome: Carthage': CARTHAGE in rome,
        'Rome: Athens': ATHENS in rome,
        'Rome: Lower Egypt': egypt,
        'Rome: full Mediterranean milestone': {ROME, CARTHAGE, ATHENS} <= rome and egypt and conquered,
    }


def score_run(path):
    issues = []
    checkpoints = {}
    metadata = {}
    first_year = last_year = None
    first_error = float('inf')
    roman_conquests = set()
    for record in records(path, issues):
        kind = record.get('kind')
        if kind == 'metadata':
            metadata = record
            continue
        if kind == 'python_exception':
            first_error = min(first_error, record.get('turn', -1))
        for check in record.get('checks', []):
            if check.get('severity') == 'error':
                first_error = min(first_error, check.get('turn', record['turn']))
        if kind != 'turn':
            continue
        year = record['year']
        if first_year is None:
            first_year = year
        last_year = year
        if year > DEADLINES[-1]:
            break
        roman_conquests.update((e['x'], e['y']) for e in record['events']
                               if e['event'] == 'cityAcquired' and e['conquest']
                               and e.get('new_owner_civilization') == 'CIVILIZATION_ROME')
        for deadline in DEADLINES:
            if year <= deadline:
                checkpoints[deadline] = record
    if (issues or not metadata.get('autoplay') or metadata.get('resume_turn') is not None
            or metadata.get('record_interval') != 1 or first_year is None):
        return metadata, {}, {}
    scores = {}
    flagged = {}
    for deadline, record in checkpoints.items():
        if first_year <= deadline <= last_year:
            results = flagged if record['turn'] >= first_error else scores
            results.update(checkpoint_scores(deadline, record, roman_conquests))
    return metadata, scores, flagged


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Observer run or batch directory')
    args = parser.parse_args()
    paths = {p.parent: p for p in args.folder.rglob('turns.jsonl')}
    paths.update((p.parent, p) for p in args.folder.rglob('turns.jsonl.gz'))
    groups = defaultdict(lambda: defaultdict(dict))
    for path in sorted(paths.values()):
        meta, scores, flagged = score_run(path)
        if not scores and not flagged:
            print(f'{path.parent.name}: no eligible checkpoints')
            continue
        scenario = Path(meta['scenario']).name
        seed_key = meta['seed']
        for label, results in (('clean', scores), ('observer flagged gameplay errors', flagged)):
            group = (scenario, meta['runtime_fingerprint'], label)
            for name, result in results.items():
                seed_results = groups[group][name]
                if seed_key in seed_results:
                    parser.error(f'Duplicate seed {seed_key} for {name} in {group}')
                seed_results[seed_key] = result
    for (scenario, fingerprint, label), milestones in groups.items():
        print(f'\n{scenario} ({fingerprint}, {label})')
        for name, results in milestones.items():
            print(f'  {name}: {sum(results.values())}/{len(results)}')
    return 0 if groups else 1


if __name__ == '__main__':
    raise SystemExit(main())
