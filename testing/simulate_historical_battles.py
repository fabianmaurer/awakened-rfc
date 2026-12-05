"""Run historical-inspired lineups against the archived retreat prototype."""

import argparse
from collections import Counter
import random

from assess_army_retreats import Catalog, RetreatRules, groups, simulate


def troop(kind, count, *promotions, hp=100, fortify_turns=0):
    return dict(groups(kind, count, *promotions), hp=hp, fortify_turns=fortify_turns)


def agincourt_lineup(drill=("PROMOTION_DRILL1", "PROMOTION_DRILL2")):
    return dict(era="medieval", terrain="swamp", forces=(
        [troop("ROME_PRAETORIAN", 8), troop("KNIGHT", 3), troop("CROSSBOWMAN", 4)],
        [troop("ROME_PRAETORIAN", 4), troop("LONGBOWMAN", 9, *drill, fortify_turns=5)],
    ))


def approach_scenarios():
    sides = ("French", "English")
    drill_levels = ((), ("PROMOTION_DRILL1",), ("PROMOTION_DRILL1", "PROMOTION_DRILL2"))
    for label, drill in zip(("No Drill", "Drill I", "Drill II"), drill_levels):
        lineup = agincourt_lineup(drill)
        yield f"Agincourt, {label}, immediate contact", sides, dict(lineup, approach_gap=0)
        yield f"Agincourt, {label}, English hold", sides, lineup
    drilled = agincourt_lineup(drill_levels[-1])
    yield "Agincourt, Drill II, both advance", sides, dict(drilled, defender_holds=False)
    french, english = drilled["forces"]
    no_crossbows = dict(drilled, forces=(french[:2], english))
    yield "Agincourt, crossbows withheld, immediate contact", sides, dict(no_crossbows, approach_gap=0)
    yield "Agincourt, crossbows withheld, English hold", sides, no_crossbows
    yield "Agincourt, crossbows arrive in round three", sides, dict(
        no_crossbows, reinforcements={3: (french[2:], [])})


def scenarios(include_controls):
    hittites = [troop("CHARIOT", 8), troop("SPEARMAN", 3), troop("ARCHER", 3)]
    egypt = [troop("CHARIOT", 4), troop("SPEARMAN", 4), troop("ARCHER", 4)]
    germans = [troop("AXEMAN", 4, "PROMOTION_WOODSMAN1", "PROMOTION_WOODSMAN2"),
               troop("AXEMAN", 4), troop("ARCHER", 6)]
    romans = [troop("ROME_PRAETORIAN", 6), troop("SPEARMAN", 3)]
    bannockburn = dict(era="medieval", terrain="swamp", forces=(
        [troop("KNIGHT", 7), troop("ROME_PRAETORIAN", 5), troop("ARCHER", 4)],
        [troop("PIKEMAN", 10), troop("KNIGHT", 2)],
    ))
    agincourt = agincourt_lineup()
    bunker_hill = dict(era="renaissance", city=True, city_defense=40, forces=(
        [troop("MUSKETMAN", 8)], [troop("MUSKETMAN", 6, fortify_turns=5)],
    ), reinforcements={3: ([troop("MUSKETMAN", 4)], []), 5: ([troop("MUSKETMAN", 4)], [])})
    battles = [
        ("Kadesh", ("Hittites", "Egypt"), dict(forces=(hittites, egypt),
            reinforcements={3: ([], [troop("CHARIOT", 4), troop("SPEARMAN", 3)])})),
        ("Marathon", ("Athens and Plataea", "Persia"), dict(forces=(
            [troop("PIKEMAN", 10)], [troop("SWORDSMAN", 2), troop("SPEARMAN", 8), troop("ARCHER", 8)]))),
        ("Gaugamela", ("Macedon", "Persia"), dict(era="classical", forces=(
            [troop("PIKEMAN", 8), troop("KNIGHT", 4), troop("ARCHER", 4)],
            [troop("SPEARMAN", 8), troop("CHARIOT", 6), troop("KNIGHT", 8), troop("ARCHER", 6)]))),
        ("Teutoburg, formed armies", ("Germanic coalition", "Rome"), dict(
            era="classical", terrain="forest", forces=(germans, romans))),
        ("Hastings", ("Normans", "English"), dict(era="medieval", terrain="hills", forces=(
            [troop("SWORDSMAN", 5), troop("KNIGHT", 4), troop("ARCHER", 7)],
            [troop("ROME_PRAETORIAN", 5), troop("AXEMAN", 5), troop("SPEARMAN", 2)]))),
        ("Bannockburn", ("English", "Scots"), bannockburn),
        ("Agincourt", ("French", "English"), agincourt),
        ("Bunker Hill", ("British", "Provincials"), bunker_hill),
        ("Rorke's Drift", ("Zulu", "British"), dict(era="industrial", city=True, city_defense=40, forces=(
            [troop("SPEARMAN", 18), troop("MUSKETMAN", 4)], [troop("RIFLEMAN", 4, fortify_turns=5)]))),
    ]
    if include_controls:
        english, scots = bannockburn["forces"]
        delayed_english = dict(bannockburn, forces=([english[0], english[2]], scots),
                               reinforcements={5: ([english[1]], [])})
        battles.extend([
            ("Kadesh without relief force", ("Hittites", "Egypt"), dict(forces=(hittites, egypt))),
            ("Teutoburg, Romans starting at 70 HP", ("Germanic coalition", "Rome"), dict(
                era="classical", terrain="forest", forces=(germans, [dict(group, hp=70) for group in romans]))),
            ("Bannockburn on open ground", ("English", "Scots"), dict(bannockburn, terrain="open")),
            ("Agincourt on open ground", ("French", "English"), dict(agincourt, terrain="open")),
            ("Bunker Hill without reserve waves", ("British", "Provincials"), dict(bunker_hill, reinforcements={})),
            ("Bannockburn with English foot delayed", ("English", "Scots"), delayed_english),
            ("Rorke's Drift, all-spear attackers", ("Zulu", "British"), dict(
                era="industrial", city=True, city_defense=40, forces=(
                    [troop("SPEARMAN", 22)], [troop("RIFLEMAN", 4, fortify_turns=5)]))),
        ])
    return battles


def report(label, sides, battle, catalog, rules, first_seed, trials):
    wins, rounds, deaths = Counter(), 0, [0, 0]
    exits, approach_events = Counter(), Counter()
    for seed in range(first_seed, first_seed + trials):
        armies, losses, duration, _, events = simulate(battle, catalog, random.Random(seed), rules)
        approach_events.update(events)
        rounds += duration
        for side, army in enumerate(armies):
            deaths[side] += len(army.morale) - len(army.survivors())
        if bool(losses[0]) == bool(losses[1]):
            wins["draw"] += 1
            exits["mutual" if losses[0] else "no decision"] += 1
        else:
            loser = int(bool(losses[1]))
            wins[sides[1 - loser]] += 1
            exits[losses[loser]] += 1
    print(f"{label}: {sides[0]} {wins[sides[0]]}, {sides[1]} {wins[sides[1]]}, draws {wins['draw']}"
          f" | {rounds / trials:.2f} rounds | deaths {deaths[0] / trials:.2f} / {deaths[1] / trials:.2f}"
          f" | {dict(sorted(exits.items()))}")
    if approach_events["approach turns"]:
        shots = [approach_events[f"{side} approach shots"] / trials for side in ("attackers", "defenders")]
        hp = [approach_events[f"{side} approach HP lost"] / trials for side in ("attackers", "defenders")]
        print(f"  Approach shots {shots[0]:.2f} / {shots[1]:.2f}, HP lost {hp[0]:.2f} / {hp[1]:.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=22001)
    parser.add_argument("--trials", type=int, default=400)
    parser.add_argument("--controls", action="store_true", help="compare terrain, starting HP, and reinforcement changes")
    parser.add_argument("--agincourt-approach", action="store_true", help="compare approach and Drill at Agincourt")
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be positive")
    catalog, rules = Catalog.load(), RetreatRules()
    print(f"{args.trials} runs per lineup, seeds {args.seed} to {args.seed + args.trials - 1}.")
    print("Forces and fortification are approximate. Deaths are in simulation units before retreat losses.")
    battles = approach_scenarios() if args.agincourt_approach else scenarios(args.controls)
    for label, sides, battle in battles:
        report(label, sides, battle, catalog, rules, args.seed, args.trials)


if __name__ == "__main__":
    main()
