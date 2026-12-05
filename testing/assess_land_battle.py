"""Run controlled balance comparisons in the standalone land-battle simulator."""

import argparse
from dataclasses import replace
from itertools import combinations
import random

from land_battle_prototype import BALANCE_TUNING, BASELINE, TARGETING_RULES, Catalog, PRESETS, WOODS, groups, simulate


def battle(attackers, defenders, **conditions):
    return dict(conditions, attackers=attackers, defenders=defenders)


def matchups():
    spear_line = [groups("SPEARMAN", 4)]
    combined_line = spear_line + [groups("ARCHER", 4)]
    infantry_line = [groups("INFANTRY", 8)]
    forest_defenders = PRESETS["teutoburg-forest"]["defenders"]
    agincourt = dict(PRESETS["agincourt"], terrain="swamp")
    longbow_line = spear_line + [groups("LONGBOWMAN", 4)]
    mace_line = [groups("MACEMAN", 4), groups("SPEARMAN", 2)]
    return {
        "Mirror / spears and archers": battle(combined_line, combined_line),
        "Ancient / one attacking catapult": battle(combined_line + [groups("CATAPULT", 1)], combined_line),
        "Ancient / one defending catapult": battle(combined_line, combined_line + [groups("CATAPULT", 1)]),
        "Ancient / extra catapult vs extra spear": battle(
            combined_line + [groups("CATAPULT", 1)], combined_line + [groups("SPEARMAN", 1)]
        ),
        "Ancient / four attacking catapults": battle(combined_line + [groups("CATAPULT", 4)], combined_line),
        "Industrial / mirror": battle(infantry_line, infantry_line, era="industrial"),
        "Industrial / one attacking artillery": battle(
            infantry_line + [groups("ARTILLERY", 1)], infantry_line, era="industrial"
        ),
        "Industrial / extra artillery vs extra infantry": battle(
            infantry_line + [groups("ARTILLERY", 1)], [groups("INFANTRY", 9)], era="industrial"
        ),
        "Industrial / artillery replaces one infantry": battle(
            [groups("INFANTRY", 7), groups("ARTILLERY", 1)], infantry_line, era="industrial"
        ),
        "Industrial / three attacking artillery": battle(
            infantry_line + [groups("ARTILLERY", 3)], infantry_line, era="industrial"
        ),
        "Reserves / four vs four": battle(spear_line, spear_line),
        "Reserves / five vs four": battle([groups("SPEARMAN", 5)], spear_line),
        "Reserves / eight vs four": battle([groups("SPEARMAN", 8)], spear_line),
        "Reserves / twelve vs four": battle([groups("SPEARMAN", 12)], spear_line),
        "Reserves / eight split across rounds": battle(
            spear_line, spear_line, reinforcements={"2": {"attackers": spear_line}}
        ),
        "Forest / no Woodsman units": battle(
            [groups("AXEMAN", 6), groups("SPEARMAN", 4)], forest_defenders, terrain="forest"
        ),
        "Forest / one Woodsman unit": battle(
            [groups("AXEMAN", 5), groups("AXEMAN", 1, WOODS[0]), groups("SPEARMAN", 4)],
            forest_defenders, terrain="forest",
        ),
        "Forest / two Woodsman units": battle(
            [groups("AXEMAN", 4), groups("AXEMAN", 1, WOODS[0]), groups("AXEMAN", 1, *WOODS),
             groups("SPEARMAN", 4)],
            forest_defenders, terrain="forest",
        ),
        "Forest / mirror with one Woodsman unit": battle(
            [groups("AXEMAN", 3), groups("AXEMAN", 1, WOODS[0])], [groups("AXEMAN", 4)], terrain="forest"
        ),
        "Agincourt swamp / knights": agincourt,
        "Agincourt swamp / trebuchets instead": dict(
            agincourt, attackers=[groups("MACEMAN", 12), groups("TREBUCHET", 3), groups("CROSSBOWMAN", 2)]
        ),
        "Agincourt swamp / cannons instead": dict(
            agincourt, attackers=[groups("MACEMAN", 12), groups("CANNON", 3), groups("CROSSBOWMAN", 2)]
        ),
        "Third row / four spare longbows": battle(longbow_line + [groups("LONGBOWMAN", 4)], longbow_line),
        "Third row / one Drill II longbow": battle(
            longbow_line + [groups("LONGBOWMAN", 1, "PROMOTION_DRILL1", "PROMOTION_DRILL2"),
                            groups("LONGBOWMAN", 3)], longbow_line
        ),
        "Third row / four Drill II longbows": battle(
            longbow_line + [groups("LONGBOWMAN", 4, "PROMOTION_DRILL1", "PROMOTION_DRILL2")], longbow_line
        ),
        "Second row / spare spearmen": battle(mace_line, mace_line),
        "Second row / Mastery II spearmen": battle(
            [groups("MACEMAN", 4), dict(groups("SPEARMAN", 2), mastery=2)], mace_line
        ),
    }


def assess_city_morale(catalog, first_seed, trials, morale_loss):
    line = [groups("MACEMAN", 3), groups("CROSSBOWMAN", 3)]
    garrison = [groups("MACEMAN", 3), dict(groups("CROSSBOWMAN", 3), fortify_turns=5)]
    siege = line + [groups("TREBUCHET", 3)]
    scenarios = {
        "Field control / even": battle(line, line),
        "City / even, no defenses": battle(line, line, city=True),
        "City / even, 40% defenses": battle(line, line, city=True, city_defense=40),
        "City / siege vs dug-in, no defenses": battle(siege, garrison, city=True),
        "City / siege vs dug-in, 40% defenses": battle(siege, garrison, city=True, city_defense=40),
        "City / siege vs dug-in with reserves": battle(
            siege, garrison + [groups("MACEMAN", 3)], city=True
        ),
        "City / strong assault, no defenses": battle(
            [groups("RIFLEMAN", 6), groups("CANNON", 3)], garrison, city=True
        ),
    }
    proposed = replace(BALANCE_TUNING, city_defender_morale_loss=morale_loss)
    print(f"{trials} trials per rule and scenario, paired seeds {first_seed} to {first_seed + trials - 1}")
    print(f"Each column shows the result at 18 morale loss, then at {morale_loss}.")
    print(f"{'Lineup':<41} {'Defense wins':>14} {'Mean rounds':>14} {'Living defenders':>17}")
    for label, scenario in scenarios.items():
        defenders_win = [0, 0]
        rounds = [0, 0]
        defenders_left = [0, 0]
        for seed in range(first_seed, first_seed + trials):
            for index, rules in enumerate((BALANCE_TUNING, proposed)):
                winner, duration, remaining = simulate(
                    scenario, catalog, random.Random(seed), verbose=False, rules=rules
                )
                defenders_win[index] += int(winner == 1)
                rounds[index] += duration
                defenders_left[index] += remaining[1]
        win_comparison = f"{defenders_win[0]} -> {defenders_win[1]}"
        round_comparison = f"{rounds[0] / trials:.2f} -> {rounds[1] / trials:.2f}"
        survivor_comparison = f"{defenders_left[0] / trials:.2f} -> {defenders_left[1] / trials:.2f}"
        print(f"{label:<41} {win_comparison:>14} {round_comparison:>14} {survivor_comparison:>17}")


def assess_targeting(catalog, first_seed, trials):
    drill = "PROMOTION_DRILL1"
    trained_bows = [groups("LONGBOWMAN", 3, drill)]
    archers = [groups("ARCHER", 3, drill, "PROMOTION_DRILL2")]
    crossbows = [groups("CROSSBOWMAN", 3, drill, "PROMOTION_DRILL2")]
    swords = [groups("SWORDSMAN", 3)]
    spears = [groups("SPEARMAN", 3)]
    axes = [groups("AXEMAN", 3)]
    knights = [groups("KNIGHT", 3)]
    scenarios = {
        "Even city lines": battle(swords + trained_bows, swords + trained_bows, city=True),
        "Healthy army vs exposed support": battle(swords + trained_bows, axes + crossbows, city=True),
        "Wounded front vs exposed support": battle(
            [dict(groups("SWORDSMAN", 3), hp=45)] + trained_bows, swords + crossbows, city=True
        ),
        "Thin front vs full front": battle(
            [groups("SWORDSMAN", 2)] + trained_bows, spears + crossbows, city=True
        ),
        "Cover behind armored front": battle(
            swords + trained_bows, swords + [dict(group, fortify_turns=5) for group in crossbows],
            city=True, city_defense=20,
        ),
        "Mixed armor across the line": battle(
            swords + trained_bows,
            [groups("SWORDSMAN", 1), groups("AXEMAN", 1), groups("SPEARMAN", 1)] + crossbows, city=True,
        ),
        "Unarmored reserve lines": battle(
            axes * 2 + archers * 2, axes * 2 + trained_bows * 2, era="medieval",
        ),
        "Mixed armed reserves": battle(
            swords * 2 + trained_bows * 2, knights + axes + crossbows * 2, era="medieval",
        ),
        "Forest and fortified archers": battle(
            swords + trained_bows, spears + [dict(group, fortify_turns=3) for group in archers],
            terrain="forest",
        ),
        "Gunpowder with support": battle(
            [groups("MUSKETMAN", 3)] + trained_bows, swords + crossbows, city=True,
        ),
        "No reachable support": battle(spears + [groups("ARCHER", 3)], axes + [groups("ARCHER", 3)], city=True),
    }
    for pair in combinations(TARGETING_RULES, 2):
        total_wins = [0, 0]
        total_losses = [0, 0]
        print(f"\n{pair[0]} vs {pair[1]} ({2 * trials} battles per scenario, policies swapped between armies)")
        print(f"{'Scenario':<34} {'Wins':>13} {'Casualties per battle':>24}")
        for label, scenario in scenarios.items():
            wins, losses = [0, 0], [0, 0]
            starting = [sum(group["count"] for group in scenario[side]) for side in ("attackers", "defenders")]
            for seed in range(first_seed, first_seed + trials):
                for swap in (0, 1):
                    order = pair[::-1] if swap else pair
                    winner, _, survivors = simulate(
                        scenario, catalog, random.Random(seed), verbose=False, rules=BALANCE_TUNING, targeting=order
                    )
                    wins[winner ^ swap] += 1
                    for side in (0, 1):
                        losses[side ^ swap] += starting[side] - survivors[side]
            for index in (0, 1):
                total_wins[index] += wins[index]
                total_losses[index] += losses[index]
            print(f"{label:<34} {wins[0]:>5} / {wins[1]:<5}    {losses[0] / (2*trials):>6.2f} / {losses[1] / (2*trials):.2f}")
        total = 2 * trials * len(scenarios)
        print(f"{'All scenarios':<34} {total_wins[0]} / {total_wins[1]}"
              f"        {total_losses[0] / total:.2f} / {total_losses[1] / total:.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1, help="first seed in each batch")
    parser.add_argument("--trials", type=int, default=100, help="number of trials per lineup")
    parser.add_argument("--hold-front", action="store_true", help="keep regular front-line units at 50% HP or above")
    parser.add_argument("--balance-tuning", action="store_true", help="apply the proposed battle-balance rules")
    parser.add_argument("--city-morale", nargs="?", const=12, type=int, choices=range(1, 19), metavar="LOSS",
                        help="compare city defender morale loss at 18 and LOSS (default: 12)")
    parser.add_argument("--targeting", action="store_true", help="compare ranged targeting rules with armor and cover")
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be positive")
    catalog = Catalog.load()
    if args.targeting:
        assess_targeting(catalog, args.seed, args.trials)
        return
    if args.city_morale is not None:
        assess_city_morale(catalog, args.seed, args.trials, args.city_morale)
        return
    rules = BALANCE_TUNING if args.balance_tuning else BASELINE
    print(f"Trials per lineup: {args.trials}; seeds {args.seed} to {args.seed + args.trials - 1}")
    print(f"{'Lineup':<48} {'A wins':>6} {'D wins':>6} {'Rounds':>7} {'A left':>7} {'D left':>7}")
    for label, scenario in matchups().items():
        wins = [0, 0]
        rounds = 0
        survivors = [0, 0]
        for seed in range(args.seed, args.seed + args.trials):
            winner, duration, remaining = simulate(scenario, catalog, random.Random(seed), verbose=False,
                                                  hold_front=args.hold_front, rules=rules)
            wins[winner] += 1
            rounds += duration
            survivors[0] += remaining[0]
            survivors[1] += remaining[1]
        print(f"{label:<48} {wins[0]:>6} {wins[1]:>6} {rounds / args.trials:>7.2f} "
              f"{survivors[0] / args.trials:>7.2f} {survivors[1] / args.trials:>7.2f}")


if __name__ == "__main__":
    main()
