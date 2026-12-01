"""Screen the trainable land catalogue with fixed lineups and paired seeds."""

import argparse
import random

from simulate_land_battle import Catalog, FRONT, RANGED, SIEGE, groups, read_xml, simulate, xml_number


# Width, common screening line, back line and siege reference for each technology window.
WINDOWS = {
    "ANCIENT": (3, "AXEMAN", "ARCHER", None),
    "CLASSICAL": (4, "SWORDSMAN", "ARCHER", "CATAPULT"),
    "MEDIEVAL": (5, "MACEMAN", "LONGBOWMAN", "TREBUCHET"),
    "RENAISSANCE": (6, "CUIRASSIER", "RIFLEMAN", "CANNON"),
    "INDUSTRIAL": (7, "INFANTRY", "INFANTRY", "ARTILLERY"),
    "MODERN": (7, "MECHANIZED_INFANTRY", "MECHANIZED_INFANTRY", "MOBILE_ARTILLERY"),
    "FUTURE": (7, "AUTONOMOUS_COMBAT_VEHICLE", "AUTONOMOUS_COMBAT_VEHICLE", "MOBILE_ARTILLERY"),
}


def cost(catalog, kind):
    return xml_number(catalog.units["UNIT_" + kind], "iCost")


def compare(catalog, left, right, trials, seed, **ground):
    wins = ties = rounds = 0
    attack_wins = [0, 0]
    hp_margin = 0
    starting = [sum(group["count"] for group in force) * 100 for force in (left, right)]
    for trial in range(seed, seed + trials):
        for side in range(2):
            forces = (left, right) if side == 0 else (right, left)
            result = simulate(dict(ground, attackers=forces[0], defenders=forces[1]), catalog, random.Random(trial))
            wins += result.winner == side
            ties += result.winner is None
            attack_wins[side] += result.winner == 0
            rounds += result.rounds
            hp_margin += (result.surviving_hp[side] / starting[0] - result.surviving_hp[1 - side] / starting[1])
    total = 2 * trials
    return ((wins + 0.5 * ties) / total, hp_margin / total, ties / total, rounds / total,
            tuple(wins / trials for wins in attack_wins))


def screen(catalog, trials, seed):
    techs = {node.findtext("Type"): node for node in read_xml("Technologies/CIV4TechInfos.xml").findall(".//TechInfo")}
    defaults = {node.findtext("Type"): node.findtext("DefaultUnit")[5:]
                for node in read_xml("Units/CIV4UnitClassInfos.xml").findall(".//UnitClassInfo")}
    era_order = list(WINDOWS)
    cases = {}
    for kind, info in catalog.units.items():
        if xml_number(info, "iCost") < 0 or info.findtext("Domain") != "DOMAIN_LAND":
            continue
        tech_names = [info.findtext("PrereqTech"), *(node.text for node in info.findall("TechTypes/PrereqTech"))]
        requirements = [techs[name] for name in tech_names if name in techs]
        if any(xml_number(tech, "bDisable") for tech in requirements):
            continue
        try:
            stats = catalog.stats(kind)
        except ValueError:
            continue
        era = max((tech.findtext("Era")[4:] for tech in requirements), key=era_order.index, default="ANCIENT")
        kind = kind[5:]
        width, line, ranged, siege = WINDOWS[era]
        base = defaults.get(stats.unit_class)
        # Unique units replace their class counterpart; standard units replace an era/role peer.
        peer = base if base and base != kind else {FRONT: line, RANGED: ranged, SIEGE: siege}[stats.role]
        if peer is None:
            raise ValueError(f"No comparison unit for {kind}")
        # Use as many units as can occupy relevant slots, while retaining a shared line.
        count = max(2, width // 2)
        if stats.role == FRONT or era_order.index(era) >= era_order.index("INDUSTRIAL") and stats.role == RANGED:
            shared = [groups(line, width - count), groups(ranged, width)]
        elif stats.role == RANGED:
            shared = [groups(line, width), groups(ranged, width - count)]
        else:
            shared = [groups(line, width), groups(ranged, width)]
        left = [groups(kind, count)] + shared
        right = [groups(peer, count)] + shared
        cases[kind] = era, width, peer, count, left, right

    print(f"{len(cases)} trainable land combat units, {2 * trials} side-swapped battles per matchup and terrain")
    print(f"{'Candidate':<31} {'Reference':<25} {'Cost':>7} {'Open':>7} {'Forest':>7} {'City':>7} {'Open HP':>8}")
    for kind, (_, width, peer, count, left, right) in cases.items():
        metrics = [
            compare(catalog, left, right, trials, seed, width=width, **ground)
            for ground in ({}, {"terrain": "forest"}, {"city": True, "city_defense": 40})
        ]
        price = f"{count * cost(catalog, kind)}/{count * cost(catalog, peer)}"
        scores = " ".join(f"{result[0]:>7.1%}" for result in metrics)
        print(f"{kind:<31} {peer:<25} {price:>7} {scores} {metrics[0][1]:>+8.1%}")
    print()


def probes(catalog, trials, seed):
    ancient = [groups("AXEMAN", 3), groups("ARCHER", 3)]
    medieval = [groups("MACEMAN", 5), groups("LONGBOWMAN", 2)]
    industrial = [groups("INFANTRY", 5)]
    for label, left, right, width in (
        ("Axemen vs spearmen", [groups("AXEMAN", 3)], [groups("SPEARMAN", 3)], 3),
        ("Chariots vs axemen", [groups("CHARIOT", 3)], [groups("AXEMAN", 3)], 3),
        ("Spearmen vs chariots", [groups("SPEARMAN", 3)], [groups("CHARIOT", 3)], 3),
        ("Chariots added vs spears added", ancient + [groups("CHARIOT", 2)], ancient + [groups("SPEARMAN", 2)], 3),
        ("Catapults vs trebuchets", medieval + [groups("CATAPULT", 3)], medieval + [groups("TREBUCHET", 3)], 5),
        ("Trebuchets vs cannons", medieval + [groups("TREBUCHET", 3)], medieval + [groups("CANNON", 3)], 5),
        ("Two catapults per trebuchet", medieval + [groups("CATAPULT", 6)], medieval + [groups("TREBUCHET", 3)], 5),
        ("Horse archers vs archers", [groups("SWORDSMAN", 4), groups("HORSE_ARCHER", 4)],
         [groups("SWORDSMAN", 4), groups("ARCHER", 4)], 4),
        ("Oromo vs muskets", [groups("ETHIOPIAN_OROMO_WARRIOR", 5)], [groups("MUSKETMAN", 5)], 5),
        ("Oromo vs Drill II muskets", [groups("ETHIOPIAN_OROMO_WARRIOR", 5)],
         [groups("MUSKETMAN", 5, "PROMOTION_DRILL1", "PROMOTION_DRILL2")], 5),
        ("AT substitution vs tank mix", industrial + [groups("AT_INFANTRY", 3)],
         industrial + [groups("TANK", 3)], 7),
        ("Infantry substitution vs tank mix", industrial + [groups("INFANTRY", 3)],
         industrial + [groups("TANK", 3)], 7),
        ("AT infantry vs tanks", [groups("AT_INFANTRY", 6)], [groups("TANK", 4)], 7),
        ("Infantry vs tanks", [groups("INFANTRY", 5)], [groups("TANK", 4)], 7),
        ("Tanks vs modern armor", [groups("TANK", 4)], [groups("MODERN_ARMOR", 3)], 7),
        ("Infantry vs modern armor", [groups("INFANTRY", 5)], [groups("MODERN_ARMOR", 3)], 7),
        ("AT infantry vs modern armor", [groups("AT_INFANTRY", 6)], [groups("MODERN_ARMOR", 3)], 7),
        ("Mech infantry and mobile artillery vs modern armor",
         [groups("MECHANIZED_INFANTRY", 5), groups("MOBILE_ARTILLERY", 1)], [groups("MODERN_ARMOR", 5)], 7),
        ("Tanks vs tanks", [groups("TANK", 4)], [groups("TANK", 4)], 7),
        ("Four autonomous vehicles vs three autonomous tanks", [groups("AUTONOMOUS_COMBAT_VEHICLE", 4)],
         [groups("AUTONOMOUS_TANK", 3)], 7),
        ("Autonomous vehicles and mobile artillery vs autonomous tanks",
         [groups("AUTONOMOUS_COMBAT_VEHICLE", 4), groups("MOBILE_ARTILLERY", 2)],
         [groups("AUTONOMOUS_TANK", 4)], 7),
    ):
        report_probe(label, catalog, left, right, trials, seed, width)


def proposal_probes(catalog, trials, seed):
    print(f"New units, {2 * trials} side-swapped battles per matchup and terrain")
    cavalry_screen = [groups("SWORDSMAN", 4)]
    medieval_support = [groups("CROSSBOWMAN", 4)]
    heavy_line = medieval_support + [groups("HEAVY_SWORDSMAN", 4)]
    mace_line = medieval_support + [groups("MACEMAN", 4)]
    for label, left, right, width in (
        ("Light spears vs chariots", [groups("LIGHT_SPEARMAN", 3)], [groups("CHARIOT", 3)], 3),
        ("Light spears vs light cavalry", [groups("LIGHT_SPEARMAN", 3)], [groups("LIGHT_CAVALRY", 3)], 3),
        ("Light spears vs spears, equal production", [groups("LIGHT_SPEARMAN", 7)], [groups("SPEARMAN", 5)], 4),
        ("Light spears vs archers, with axe screens",
         [groups("AXEMAN", 2), groups("LIGHT_SPEARMAN", 3)], [groups("AXEMAN", 2), groups("ARCHER", 2)], 3),
        ("Light cavalry vs chariots, with sword screens",
         cavalry_screen + [groups("LIGHT_CAVALRY", 2)], cavalry_screen + [groups("CHARIOT", 2)], 4),
        ("Light cavalry vs chariots, equal production",
         cavalry_screen + [groups("LIGHT_CAVALRY", 3)], cavalry_screen + [groups("CHARIOT", 4)], 4),
        ("Light cavalry vs steppe horse archers, with sword screens",
         cavalry_screen + [groups("LIGHT_CAVALRY", 4)], cavalry_screen + [groups("HORSE_ARCHER", 4)], 4),
        ("Light cavalry raids an archer line",
         cavalry_screen + [groups("LIGHT_CAVALRY", 2)], cavalry_screen + [groups("ARCHER", 4)], 4),
        ("Chariots raid an archer line",
         cavalry_screen + [groups("CHARIOT", 2)], cavalry_screen + [groups("ARCHER", 4)], 4),
        ("Heavy sword vs sword duel", [groups("HEAVY_SWORDSMAN", 1)], [groups("SWORDSMAN", 1)], 5),
        ("Heavy sword vs mace duel", [groups("HEAVY_SWORDSMAN", 1)], [groups("MACEMAN", 1)], 5),
        ("Heavy sword vs knight duel", [groups("HEAVY_SWORDSMAN", 1)], [groups("KNIGHT", 1)], 5),
        ("Heavy sword vs shield-trained knight duel",
         [groups("HEAVY_SWORDSMAN", 1)], [groups("KNIGHT", 1, "PROMOTION_TRAINING_SHIELDS")], 5),
        ("Heavy swords vs knights in screened armies",
         heavy_line, medieval_support + [groups("KNIGHT", 4)], 5),
        ("Heavy swords vs macemen in screened armies", heavy_line, mace_line, 5),
        ("Heavy swords vs cheaper macemen, similar production",
         heavy_line, medieval_support + [groups("MACEMAN", 5)], 5),
        ("Heavy swords vs macemen and catapults, equal production",
         heavy_line, mace_line + [groups("CATAPULT", 2)], 5),
        ("Heavy swords vs macemen and catapults, full frontage",
         heavy_line, mace_line + [groups("CATAPULT", 4)], 5),
        ("Heavy swords vs macemen and crossbows, extra ranged support",
         heavy_line, mace_line + [groups("CROSSBOWMAN", 2)], 5),
        ("Heavy swords vs muskets", [groups("HEAVY_SWORDSMAN", 4)], [groups("MUSKETMAN", 4)], 5),
        ("Heavy swords vs musket support",
         heavy_line, [groups("MACEMAN", 4), groups("MUSKETMAN", 4)], 5),
    ):
        report_probe(label, catalog, left, right, trials, seed, width)


def report_probe(label, catalog, left, right, trials, seed, width):
    budgets = [sum(group["count"] * cost(catalog, group["unit"][5:]) for group in force) for force in (left, right)]
    print(f"{label} ({budgets[0]}/{budgets[1]} production)")
    for terrain, options in (("open", {}), ("forest", {"terrain": "forest"}),
                             ("city", {"city": True, "city_defense": 40})):
        score, hp, ties, rounds, attack_wins = compare(catalog, left, right, trials, seed, width=width, **options)
        print(f"  {terrain:6} {score:6.1%} score  {hp:+6.1%} HP margin  {ties:5.1%} mutual  {rounds:4.1f} rounds"
              f"  {attack_wins[0]:.0%}/{attack_wins[1]:.0%} wins when attacking (left/right)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=24, help="number of seeds per side and condition")
    parser.add_argument("--seed", type=int, default=1, help="first seed")
    parser.add_argument("--probes-only", action="store_true", help="skip the catalogue screen")
    parser.add_argument("--new-units", "--proposals", dest="new_units", action="store_true",
                        help="run only comparisons for the new unit types")
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be positive")
    catalog = Catalog()
    if args.new_units:
        proposal_probes(catalog, args.trials, args.seed)
        return
    if not args.probes_only:
        screen(catalog, args.trials, args.seed)
    probes(catalog, args.trials, args.seed)
    proposal_probes(catalog, args.trials, args.seed)


if __name__ == "__main__":
    main()
