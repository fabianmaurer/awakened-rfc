"""Compare Roman expansion, production and losses at matching calendar dates."""

import argparse
from collections import Counter
from pathlib import Path
from statistics import median

from analyze_observer import records


ROME = 'CIVILIZATION_ROME'
BARBARIAN = 'CIVILIZATION_BARBARIAN'
DEADLINES = (-250, -1, 200, 390, 590)


def outside_italy(city):
    x, y = city['x'], city['y']
    return not (94 <= x <= 102 and 66 <= y <= 77 and (x, y) not in {(94, 68), (94, 69), (94, 70)})


def western_or_northern_frontier(city):
    x, y = city['x'], city['y']
    return (79 <= x <= 93 and 65 <= y <= 83) or (79 <= x <= 112 and 78 <= y <= 96)


def read_run(path, start, end):
    issues = []
    meta = {}
    states = {}
    trace = {}
    events = Counter()
    captures = []
    last_year = None
    for row in records(path, issues):
        kind = row.get('kind')
        if kind == 'metadata':
            meta = row
        if kind == 'python_exception':
            issues.append(f"Python exception at turn {row.get('turn')}")
        if kind == 'turn':
            last_year = row['year']
        if not start <= row.get('year', start - 1) <= end:
            continue
        year = row['year']
        if kind == 'naval_campaigns':
            trace[year] = row['players'][0]
        if kind != 'turn':
            continue
        if any(check.get('severity') == 'error' for check in row.get('checks', [])):
            issues.append(f"Observer check failed at turn {row['turn']}")
        players = {p['id']: p for p in row['players']}
        rome = next((p for p in players.values() if p['civilization'] == ROME), {})
        states[year] = rome
        for event in row['events']:
            name = event['event']
            if name == 'cityBuilt' and event.get('owner_civilization') == ROME:
                events['founded'] += 1
            if name == 'unitBuilt' and event.get('settler'):
                events['settlers trained'] += 1
            if name == 'cityAcquired':
                if event.get('new_owner_civilization') == ROME and event.get('conquest'):
                    events['conquered'] += 1
                    captures.append((event['year'], event['name']))
                if event.get('old_owner_civilization') == ROME:
                    if not event.get('conquest'):
                        events['other transfers out'] += 1
                    elif event.get('new_owner_civilization') == BARBARIAN:
                        events['cities lost to barbarians'] += 1
                    else:
                        events['cities lost to civilizations'] += 1
            if name == 'papal_decision' and event.get('player') == 7 and event.get('choice_name') == 'cede_rome':
                events['papal cessions'] += 1
            if name == 'combatResult' and 'roman_combat' in event:
                winner, loser = (players.get(event[key][0], {}) for key in ('winner', 'loser'))
                if loser.get('civilization') == ROME:
                    label = 'barbarian defeats' if winner.get('barbarian') else 'other defeats'
                    events[label] += 1

    return meta, states, trace, events, captures, issues, last_year


def report(path, start, end):
    meta, states, trace, events, captures, issues, last_year = read_run(path, start, end)
    if not states:
        print(f'{path.parent.name}: no matching turns')
        return
    print(f"Seed {meta.get('seed')} through {max(states)}"
          f" ({meta.get('runtime_fingerprint', '')[:12]})")
    if meta.get('resume_sha256'):
        print(f"  Checkpoint {meta['resume_sha256'][:12]}")
    for deadline in DEADLINES:
        if min(states) <= deadline <= min(end, last_year):
            year = max(year for year in states if year <= deadline)
            rome = states[year]
            cities = rome.get('city_details', [])
            print(f"  {deadline}: {len(cities)} cities, {sum(map(outside_italy, cities))} outside Italy,"
                  f" {sum(map(western_or_northern_frontier, cities))} on western/northern fronts,"
                  f" {rome.get('land', 0)} land, {rome.get('known_techs', 0)} techs, era {rome.get('era')}")
    alive = [p for p in states.values() if p.get('cities')]
    if alive:
        first_city = min(year for year, p in states.items() if p.get('cities'))
        first_collapse = next((year for year, p in sorted(states.items())
                               if year > first_city and not p.get('cities')), None)
        peak = max(alive, key=lambda p: p['cities'])
        max_outside = max(sum(map(outside_italy, p['city_details'])) for p in alive)
        max_frontier = max(sum(map(western_or_northern_frontier, p['city_details'])) for p in alive)
        overloaded = sum(p['administration']['overload100'] > 0 for p in alive)
        max_penalty = max(p['administration']['production_penalty100'] for p in alive) / 100
        capital_yield = [c['production'] for p in alive for c in p['city_details'] if (c['x'], c['y']) == (97, 71)]
        print(f"  Peak {peak['cities']} cities, {max_outside} outside Italy,"
              f" {max_frontier} on western/northern fronts;"
              f" administrative overload on {overloaded}/{len(alive)} turns,"
              f" peak production penalty {max_penalty:g}%")
        if capital_yield:
            print(f"  Median capital production {median(capital_yield):g}")
        if first_collapse is not None:
            print(f"  First lost all cities at {first_collapse}")
    if trace:
        active = [year for year, p in trace.items() if p.get('imperium_romanum')]
        empire_end = min((year for year, p in trace.items() if active and year > min(active)
                          and not p.get('imperium_romanum')), default=None)
        first_admin_tech = {}
        for year in sorted(trace):
            for tech in trace[year].get('administration_techs', []):
                first_admin_tech.setdefault(tech, year)
        city_order_turns = [order for p in trace.values() for order in p.get('city_orders', [])]
        if empire_end is not None:
            print(f"  Imperium Romanum first inactive at {empire_end}"
                  f" (era {states.get(empire_end, {}).get('era')},"
                  f" stability {states.get(empire_end, {}).get('stability')})")
        if city_order_turns:
            print(f"  Settler production on {sum(order[3] == 2 for order in city_order_turns)}"
                  f"/{len(city_order_turns)} city-turns")
        if first_admin_tech:
            print('  Administration techs first seen ' +
                  ', '.join(f'{tech} ({year})' for tech, year in first_admin_tech.items()))
    print('  Events ' + ', '.join(f'{name} {value}' for name, value in sorted(events.items())))
    print('  Captures ' + ', '.join(f'{name} ({year})' for year, name in captures))
    for issue in dict.fromkeys(issues):
        print(f'  {issue}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', type=Path, nargs='+')
    parser.add_argument('--from-year', type=int, default=-505)
    parser.add_argument('--through', type=int, default=390)
    args = parser.parse_args()
    for folder in args.folders:
        print(folder.name)
        paths = {p.parent: p for p in folder.rglob('turns.jsonl')}
        paths.update((p.parent, p) for p in folder.rglob('turns.jsonl.gz'))
        for path in sorted(paths.values()):
            report(path, args.from_year, args.through)


if __name__ == '__main__':
    main()
