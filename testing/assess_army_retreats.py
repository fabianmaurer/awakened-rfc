"""Compare retreat rules using flat damage, two combat phases, and per-unit morale."""

import argparse
from collections import Counter, deque
from dataclasses import dataclass, field, replace
import random

from land_battle_prototype import (
    BALANCE_TUNING, SIDES, Catalog, city_frontage, cover_effectiveness, deploy, groups, make_units,
    ranged_targets, scenario_field_widths,
)


HP_PER_COMBAT_POINT = 4

# Ranged attack is listed at zero net accuracy. Armor and penetration use the same
# combat points as melee attack. The last two fields are accuracy and volley eligibility.
PROFILES = {
    "UNIT_WARRIOR": (3, 0, 0, 0, False),
    "UNIT_AXEMAN": (5, 0, 1, 0, False),
    "UNIT_SPEARMAN": (3, 2, 0, 0, False),
    "UNIT_PIKEMAN": (4, 2, 0, 0, False),
    "UNIT_SWORDSMAN": (6, 2, 0, 0, False),
    "UNIT_ROME_PRAETORIAN": (6, 3, 0, 0, False),  # Heavy Swordsman stand-in.
    "UNIT_MACEMAN": (7, 0, 2, 0, False),
    "UNIT_CHARIOT": (5, 0, 0, 0, False),
    "UNIT_KNIGHT": (7, 1, 0, 0, False),
    "UNIT_ARCHER": (4, 0, 0, 0, True),
    "UNIT_LONGBOWMAN": (4, 0, 1, 0, True),
    "UNIT_CROSSBOWMAN": (4, 0, 2, 0, True),
    "UNIT_MUSKETMAN": (5, 0, 6, 1, True),
    "UNIT_RIFLEMAN": (6, 0, 8, 1, True),
    "UNIT_TANK": (7, 16, 11, 0, True),
    "UNIT_MODERN_ARMOR": (7, 27, 11, 0, True),
    "UNIT_CATAPULT": (3, 0, 6, -1, True),
}


@dataclass(frozen=True)
class RetreatRules:
    casualties: float = 0.45
    casualty_gap: float = 0.10
    wounded_weight: float = 0.35
    withdrawal_damage_advantage: float = 1.20
    broken: float = 0.60
    pressure: float = 1.35
    retaliation: float = 0.5
    spread: float = 0.15
    recovery: int = 5
    victory_recovery: int = 10
    active_rout_loss: float = 0.05
    broken_rout_loss: float = 0.25
    mutual_casualties: float = 0.55
    rotation_threshold: int = 0
    last_stand: str = ""
    intact_city_cover: int = 2
    city_rout_threshold: float = 0.75
    front_fire_weight: float = 1.50
    mounted_contact_weight: float = 2.0
    gunpowder_melee: float = 0.50
    approach_gap: int = 3


@dataclass
class Army:
    morale: dict = field(default_factory=dict)
    broken: set = field(default_factory=set)
    pinned: set = field(default_factory=set)
    entry_morale: dict = field(default_factory=dict)

    def reinforce(self, units):
        for unit in units:
            self.morale[unit] = unit.hp
            self.entry_morale[unit] = unit.hp

    def survivors(self):
        return [unit for unit in self.morale if unit.hp > 0]

    def eligible(self):
        return [unit for unit in self.survivors() if unit not in self.broken]

    def casualties(self, wounded_weight=0):
        living = self.survivors()
        dead = len(self.morale) - len(living)
        wounded = sum(unit.hp <= 25 for unit in living) if wounded_weight else 0
        return (dead + wounded_weight * wounded) / len(self.morale)


def positions(formation):
    return {unit: (row, lane)
            for row, units in ((0, formation.front), (1, formation.exposed), *formation.support.items())
            for lane, unit in units.items()}


def profile_rating(unit):
    attack, armor, penetration, _, _ = PROFILES[unit.type.kind]
    return attack + armor + penetration


def deployment_rating(unit):
    wound_factor = 10000 - (100 - unit.hp) * unit.type.rules.wound_strength_percent
    return profile_rating(unit) * wound_factor


def record_strength(trace, round_number, phase, armies, formations):
    if trace is None:
        return
    ratings = []
    eligible_counts = []
    for army, formation in zip(armies, formations):
        deployed = positions(formation)
        eligible = army.eligible()
        eligible_counts.append(len(eligible))
        ratings.append(sum(
            profile_rating(unit) * (unit.hp / 100)
            * min(1, army.morale[unit] / army.entry_morale[unit])
            * (1 if unit in deployed else 0.5)
            for unit in eligible
        ))
    total = sum(ratings)
    share = tuple(100 * rating / total for rating in ratings) if total else None
    trace.append((round_number, phase, share, tuple(eligible_counts)))


def damage(source, target, ranged, cover, multiplier=1):
    attack, _, penetration, accuracy, weapon_is_ranged = PROFILES[source.type.kind]
    if weapon_is_ranged and not ranged:
        if source.type.combat_class != "UNITCOMBAT_ARCHER":
            attack *= 2
        penetration = 0
    if not ranged and source.type.kind in ("UNIT_SPEARMAN", "UNIT_PIKEMAN") and target.type.cavalry:
        attack *= 2
    armor = PROFILES[target.type.kind][1]
    damage_after_armor = max(0, attack - max(0, armor - penetration))
    effectiveness = 2 * cover_effectiveness(accuracy - cover) if ranged else 1
    return damage_after_armor * HP_PER_COMBAT_POINT * multiplier * effectiveness


def cover_for(target, defending, terrain, city_cover):
    cover = int("forest" in terrain)
    if defending and PROFILES[target.type.kind][4]:
        cover += city_cover + target.fortify // 25
    return cover


def commit_volley(formations, armies, terrain, city_cover, rules, rng, gap=0):
    shots = Counter()
    splash_by_unit = Counter()
    fired = set()
    for side, formation in enumerate(formations):
        enemy = formations[1 - side]
        assigned = Counter()
        for source, (row, lane) in positions(formation).items():
            if not PROFILES[source.type.kind][4] or source in armies[side].pinned:
                continue
            if source.type.kind == "UNIT_CATAPULT":
                targets = enemy.targets()
                if gap or row != 2 or not targets:
                    continue
                aim = min(targets, key=lambda target_lane: (abs(target_lane - lane), target_lane))
                scatter = rng.randrange(100)
                impact = aim + int(scatter >= 80) - int(scatter < 20)
                if impact in targets:
                    victim = targets[impact]
                    cover = cover_for(victim, side == 0, terrain, city_cover)
                    shots[source, victim] += round(damage(source, victim, True, cover))
                for adjacent in (impact - 1, impact + 1):
                    if adjacent in targets:
                        victim = targets[adjacent]
                        cover = cover_for(victim, side == 0, terrain, city_cover)
                        splash = round(damage(source, victim, True, cover, 0.25))
                        landed = min(max(0, victim.hp - 1 - splash_by_unit[victim]), splash)
                        splash_by_unit[victim] += landed
                        shots[source, victim] += landed
                fired.add(source)
                continue
            choices = []
            for target_row, target_lane, target in ranged_targets(source, lane, row, enemy, terrain, gap):
                cover = cover_for(target, side == 0, terrain, city_cover)
                expected = damage(source, target, True, cover)
                useful = min(expected, max(0, target.hp - assigned[target]))
                screen = formation.front.get(target_lane)
                if target_row == 0:
                    useful *= rules.front_fire_weight + max(0, target.hp - (screen.hp if screen else 0)) / 100
                choices.append(((useful, -target_row, -abs(lane - target_lane), -target_lane), target, expected))
            if not choices:
                continue
            _, target, expected = max(choices, key=lambda choice: choice[0])
            assigned[target] += expected
            shots[source, target] += round(expected * rng.randint(65, 135) / 100)
            fired.add(source)
    return shots, fired


def cavalry_target(source, lane, formation, enemy, opposition, terrain, bounds, contact_weight):
    penalty = 2 if terrain == "swamp" else int("forest" in terrain or "jungle" in terrain)
    reach = max(1, 1 + source.type.flanking_rating("open") - penalty)
    targets = {(row + 1, target_lane): target for target, (row, target_lane) in positions(enemy).items()
               if target in opposition}
    seen = {(0, lane)}
    routes = deque([(0, lane, 0)])
    choices = []
    while routes:
        row, column, distance = routes.popleft()
        for next_row, next_column in ((row + 1, column), (row, column - 1), (row, column + 1), (row - 1, column)):
            slot = next_row, next_column
            if not (0 <= next_row <= 3 and bounds[0] <= next_column <= bounds[1]) or slot in seen:
                continue
            seen.add(slot)
            target = targets.get(slot)
            if target is not None:
                score = min(target.hp, damage(source, target, False, 0))
                screen = formation.front.get(next_column)
                if next_row == 1:
                    score *= 1 + max(0, target.hp - (screen.hp if screen else 0)) / 100
                    if next_column == lane:
                        score *= contact_weight
                choices.append(((score, -distance, -next_row, -next_column), target))
            if distance + 1 < reach and (target is None or target.hp <= 25):
                routes.append((next_row, next_column, distance + 1))
    return max(choices, key=lambda choice: choice[0])[1] if choices else None


def commit_melee(formations, armies, fired, terrain, width, city, rules, rng):
    primary = {}
    strikes = Counter()
    for side, formation in enumerate(formations):
        enemy = formations[1 - side]
        ready = set(armies[side].eligible())
        opposition = set(armies[1 - side].eligible())
        for lane, source in formation.front.items():
            if source not in ready or source in fired:
                continue
            if source.type.cavalry:
                bounds = (1, width) if city or terrain != "open" else (0, width + 1)
                target = cavalry_target(source, lane, formation, enemy, opposition, terrain, bounds,
                                        rules.mounted_contact_weight)
            else:
                direction = 1 if lane <= (width + 1) / 2 else -1
                choices = (enemy.front.get(lane), enemy.front.get(lane + direction), enemy.support[1].get(lane))
                target = next((target for target in choices if target in opposition), None)
            if target is not None:
                primary[source] = target
    incoming = {}
    lanes = {unit: lane for formation in formations for unit, (_, lane) in positions(formation).items()}
    for source, target in primary.items():
        incoming.setdefault(target, []).append(source)
        if source.type.combat_class == "UNITCOMBAT_GUN":
            multiplier = rules.gunpowder_melee
        else:
            multiplier = 0.25 if source.type.kind == "UNIT_CATAPULT" else 0.5 if PROFILES[source.type.kind][4] else 1
        strikes[source, target] = round(damage(source, target, False, 0, multiplier) * rng.randint(75, 125) / 100)
    for target, sources in incoming.items():
        response = rules.gunpowder_melee if target.type.combat_class == "UNITCOMBAT_GUN" else 0.5
        if target in fired:
            choices, multiplier = sources, 0.5 * response
        elif not PROFILES[target.type.kind][4]:
            choices = [source for source in sources if source is not primary.get(target) and lanes[source] != lanes[target]]
            multiplier = 0.5
        elif target not in primary:
            choices, multiplier = sources, response
        else:
            continue
        if choices:
            source = max(choices, key=lambda unit: (damage(unit, target, False, 0), -abs(lanes[unit] - lanes[target]),
                                                    -unit.order))
            strikes[target, source] += round(damage(target, source, False, 0, multiplier) * rng.randint(75, 125) / 100)
    return strikes, incoming


def apply_phase(strikes, formations, armies, rules):
    hits = Counter()
    for (_, target), amount in strikes.items():
        hits[target] += amount
    # Actual HP lost is shared among simultaneous hits in proportion to damage.
    actual = {(source, target): amount * min(1, target.hp / hits[target])
              for (source, target), amount in strikes.items() if hits[target]}
    for target, amount in hits.items():
        target.hp = max(0, target.hp - amount)
    direct_loss, relief, credited = Counter(), Counter(), {}
    for (source, target), amount in actual.items():
        reciprocal = actual.get((target, source), 0)
        direct_loss[target] += rules.pressure * max(0, amount - rules.retaliation * reciprocal)
        credit = (amount, -source.order)
        if not target.hp and amount and (target not in credited or credit > credited[target][1]):
            credited[target] = source, credit
    for source, _ in credited.values():
        relief[source] += rules.victory_recovery
    for army, formation in zip(armies, formations):
        slots = positions(formation)
        for unit, (row, lane) in slots.items():
            if unit in army.broken:
                continue
            neighbors = [other for other, (other_row, other_lane) in slots.items()
                         if abs(row - other_row) + abs(lane - other_lane) == 1]
            nearby_loss = sum(direct_loss[other] for other in neighbors) * rules.spread
            nearby_relief = sum(relief[other] for other in neighbors) * rules.spread
            army.morale[unit] = min(100, max(0, army.morale[unit] - direct_loss[unit] - nearby_loss
                                              + relief[unit] + nearby_relief))
            if unit.hp and not army.morale[unit]:
                army.broken.add(unit)
    return sum(actual.values())


def retreat_state(armies, rules, city, after_melee, recent_losses=()):
    reasons = []
    casualties = [army.casualties(rules.wounded_weight) for army in armies] if after_melee else None
    winning_exchange = [False, False]
    if after_melee and rules.withdrawal_damage_advantage and recent_losses:
        loss_shares = [sum(side_losses) for side_losses in zip(*recent_losses)]
        winning_exchange = [
            dealt > taken and dealt >= taken * rules.withdrawal_damage_advantage
            for taken, dealt in zip(loss_shares, reversed(loss_shares))
        ]
    for side, army in enumerate(armies):
        living = army.survivors()
        broken_share = len(army.broken.intersection(living)) / len(living) if living else 0
        if not living:
            reasons.append("destroyed")
        elif broken_share >= (rules.city_rout_threshold if side == 1 and city else rules.broken):
            reasons.append("rout")
        elif after_melee and not winning_exchange[side] and casualties[side] + 1e-9 >= rules.casualties and (
            casualties[side] - casualties[1 - side] + 1e-9 >= rules.casualty_gap
        ):
            reasons.append("withdrawal")
        else:
            reasons.append("")
    if after_melee and not any(reasons) and not any(winning_exchange) and min(casualties) >= rules.mutual_casualties:
        return ["withdrawal", "withdrawal"]
    return reasons


def escape_plan(options, rout, rng):
    """Assign survivors to destinations already found legal for each unit."""
    groups_by_plot = {}
    trapped = [unit for unit, choices in options.items() if not choices]
    remaining = {unit: choices for unit, choices in options.items() if choices}
    if rout:
        for unit, choices in remaining.items():
            friendly = max(friendly for friendly, _ in choices.values())
            nearest = min(distance for owned, distance in choices.values() if owned == friendly)
            candidates = sorted(plot for plot, (owned, distance) in choices.items()
                                if owned == friendly and distance <= nearest + 1)
            groups_by_plot.setdefault(rng.choice(candidates), []).append(unit)
        return groups_by_plot, trapped

    while remaining:
        plots = {}
        for unit, choices in remaining.items():
            for plot in choices:
                plots.setdefault(plot, []).append(unit)
        def rank(plot):
            scores = [remaining[unit][plot] for unit in plots[plot]]
            return len(scores), sum(friendly for friendly, _ in scores), -sum(distance for _, distance in scores), -plot
        plot = max(plots, key=rank)
        groups_by_plot[plot] = plots[plot]
        for unit in plots[plot]:
            del remaining[unit]
    return groups_by_plot, trapped


def rotate_front(formations, armies, threshold):
    rotations = 0
    for formation, army in zip(formations, armies):
        retired = []
        for lane, unit in formation.front.items():
            if army.morale[unit] > threshold:
                continue
            replacements = [other for other in formation.reserves
                            if (other.type.role, other.type.cavalry) == (unit.type.role, unit.type.cavalry)
                            and army.morale[other] >= army.morale[unit] + 25]
            if replacements:
                replacement = max(replacements, key=lambda other: (army.morale[other], other.hp, -other.order))
                formation.reserves.remove(replacement)
                retired.append(unit)
                formation.front[lane] = replacement
                rotations += 1
        formation.reserves.extend(retired)
    return rotations


def battlefield(scenario, rules, round_number):
    widths = scenario_field_widths(scenario)
    defense = scenario.get("city_defense", 0)
    for turn, remaining in scenario.get("bombardment", {}).items():
        if turn <= round_number:
            defense = remaining
    if not scenario.get("city"):
        return widths, 0
    widths = tuple(city_frontage(width, defense) for width in widths)
    if defense >= 40:
        return widths, rules.intact_city_cover
    if defense:
        return widths, 1
    return widths, 0


def approach(scenario, armies, terrain, rules, rng, events, gap, strength_trace):
    city = scenario.get("city", False)
    widths, city_cover = battlefield(scenario, rules, 1)
    formations = deploy([army.eligible() for army in armies], max(widths), terrain, (), (None, None),
                        city=city, ranged_experiment=True, flexible_ranged_rows=True, rating=deployment_rating,
                        side_widths=widths)
    record_strength(strength_trace, 0, "Before battle", armies, formations)
    prepared_defense = city or any(unit.fortify > 0 for unit in armies[1].morale)
    defender_holds = scenario.get("defender_holds", prepared_defense)
    advancing = armies[:1] if defender_holds else armies
    while gap > 0:
        strikes, fired = commit_volley(formations, armies, terrain, city_cover, rules, rng, gap=gap)
        hp_before = [sum(unit.hp for unit in army.survivors()) for army in armies]
        apply_phase(strikes, formations, armies, rules)
        events["approach turns"] += 1
        for side, (army, formation) in enumerate(zip(armies, formations)):
            events[f"{SIDES[side]} approach shots"] += len(fired.intersection(army.morale))
            events[f"{SIDES[side]} approach HP lost"] += hp_before[side] - sum(unit.hp for unit in army.survivors())
            eligible = set(army.eligible())
            for row in (formation.front, formation.exposed, *formation.support.values()):
                for lane, unit in list(row.items()):
                    if unit not in eligible:
                        del row[lane]
        record_strength(strength_trace, 0, f"Approach {events['approach turns']}", armies, formations)
        reasons = retreat_state(armies, rules, city, after_melee=False)
        if any(reasons):
            return reasons
        for army in advancing:
            for unit in army.morale:
                unit.fortify = 0
        gap -= len(advancing)
    return ["", ""]


def simulate(scenario, catalog, rng, rules, strength_trace=None):
    armies = [Army(), Army()]
    terrain = scenario.get("terrain", "open")
    city = scenario.get("city", False)
    previous = (None, None)
    quiet_rounds = 0
    events = Counter()
    last_stand = ""
    recent_losses = deque(maxlen=2)
    for army, initial_groups in zip(armies, scenario["forces"]):
        army.reinforce(make_units(initial_groups, catalog, rules=BALANCE_TUNING))
    gap = scenario.get("approach_gap", rules.approach_gap)
    if gap > 0:
        reasons = approach(scenario, armies, terrain, rules, rng, events, gap, strength_trace)
        if any(reasons):
            return armies, reasons, 0, "approach", events
    for round_number in range(1, 25):
        if last_stand or round_number == 1:
            arrivals = ((), ())
        else:
            arrivals = scenario.get("reinforcements", {}).get(round_number, ((), ()))
        for army, groups_arriving in zip(armies, arrivals):
            army.reinforce(make_units(groups_arriving, catalog, len(army.morale), BALANCE_TUNING))
        widths, city_cover = battlefield(scenario, rules, round_number)
        width = max(widths)
        formations = deploy([army.eligible() for army in armies], width, terrain, (), previous,
                            city=city, ranged_experiment=True, flexible_ranged_rows=True, rating=deployment_rating,
                            side_widths=widths)
        if rules.rotation_threshold:
            events["rotations"] += rotate_front(formations, armies, rules.rotation_threshold)
        previous = tuple(formation.front for formation in formations)
        if round_number == 1 and gap <= 0:
            record_strength(strength_trace, 0, "Before battle", armies, formations)
        if any(arrivals):
            record_strength(strength_trace, round_number, "Reinforcements", armies, formations)
        if rules.withdrawal_damage_advantage:
            starting_units = [army.eligible() for army in armies]
            starting_hp = [sum(unit.hp for unit in units) for units in starting_units]
        strikes, fired = commit_volley(formations, armies, terrain, city_cover, rules, rng)
        hp_lost = apply_phase(strikes, formations, armies, rules)
        record_strength(strength_trace, round_number, "Volley", armies, formations)
        reasons = retreat_state(armies, rules, city, after_melee=False)
        if (city and rules.last_stand == "any" and not last_stand and reasons == ["", "rout"]
                and armies[1].eligible()):
            last_stand = "rout"
            events["last stands"] += 1
            continue
        if any(reasons):
            phase = "volley"
            if last_stand and reasons[0] and reasons[1] == "rout":
                reasons[1] = ""
            break
        strikes, incoming = commit_melee(formations, armies, fired, terrain, width, city, rules, rng)
        hp_lost += apply_phase(strikes, formations, armies, rules)
        record_strength(strength_trace, round_number, "Melee", armies, formations)
        if rules.withdrawal_damage_advantage:
            recent_losses.append(tuple(
                (hp - sum(unit.hp for unit in units)) / max(1, hp)
                for hp, units in zip(starting_hp, starting_units)
            ))
        reasons = retreat_state(armies, rules, city, after_melee=True, recent_losses=recent_losses)
        if last_stand:
            phase = "melee"
            if reasons[0] and reasons[1] != "destroyed":
                reasons[1] = ""
            elif not reasons[0] and not reasons[1]:
                reasons[1] = last_stand
            break
        if any(reasons):
            if (rules.last_stand and city and not reasons[0] and armies[1].eligible()
                    and (reasons[1] == "withdrawal" or (rules.last_stand == "any" and reasons[1] == "rout"))):
                last_stand = reasons[1]
                events["last stands"] += 1
            else:
                phase = "melee"
                break
        quiet_rounds = quiet_rounds + 1 if not hp_lost and (round_number == 1 or not any(arrivals)) else 0
        if quiet_rounds >= 2:
            phase = "stalemate"
            break
        engaged = set().union(*(army.eligible() for army in armies))
        for army in armies:
            for unit in army.eligible():
                army.morale[unit] = min(100, army.morale[unit] + rules.recovery)
            army.pinned = {unit for unit in army.eligible() if PROFILES[unit.type.kind][4]
                           and any(source in engaged for source in incoming.get(unit, ()))}
    else:
        phase = "stalemate"
    return armies, reasons, round_number, phase, events


def scenarios():
    def units(kind, count, hp=100):
        return [dict(groups(kind, count), hp=hp)]

    spears, axes, bows = units("SPEARMAN", 3), units("AXEMAN", 3), units("ARCHER", 3)
    swords = units("SWORDSMAN", 3)
    return {
        "Even infantry": dict(forces=(spears, spears)),
        "Even infantry, wider front": dict(forces=(spears * 2, spears * 2), era="medieval"),
        "Armored infantry vs warriors": dict(forces=(swords, units("WARRIOR", 6))),
        "Axemen vs spears": dict(forces=(axes, spears)),
        "Spears vs chariots": dict(forces=(spears, units("CHARIOT", 3))),
        "Pikes vs knights": dict(forces=(units("PIKEMAN", 3), units("KNIGHT", 3))),
        "Macemen vs heavy swordsmen": dict(forces=(units("MACEMAN", 3), units("ROME_PRAETORIAN", 3))),
        "Lightly armed charge vs rifles": dict(forces=(units("WARRIOR", 4), units("RIFLEMAN", 4))),
        "Lightly armed charge, with reserves": dict(forces=(units("WARRIOR", 8), units("RIFLEMAN", 4))),
        "Spears vs unfortified garrison": dict(forces=(spears, units("WARRIOR", 3) + bows), width=3, city=True),
        "Town assault with cover": dict(forces=(swords + units("CROSSBOWMAN", 3), spears + bows),
                                        city=True, city_defense=40, era="medieval"),
        "Missiles vs armored front": dict(forces=(spears + bows, swords + units("CROSSBOWMAN", 3)), terrain="forest"),
        "Wounded line, fresh reserves": dict(forces=(units("SPEARMAN", 4), units("SPEARMAN", 4, hp=60)),
                                             reinforcements={2: ((), spears)}),
        "Wounded line, no reinforcement": dict(forces=(units("SPEARMAN", 4), units("SPEARMAN", 4, hp=60))),
        "Steel vs tanks": dict(forces=(swords, units("TANK", 3))),
        "Impenetrable armor control": dict(forces=(units("MODERN_ARMOR", 3), units("MODERN_ARMOR", 3))),
    }


def decision_scenarios():
    line = [groups("SWORDSMAN", 4), groups("ARCHER", 3)]
    assault = [groups("SWORDSMAN", 4), groups("CROSSBOWMAN", 3), groups("CATAPULT", 2)]
    garrison = [groups("SWORDSMAN", 4), dict(groups("ARCHER", 3), fortify_turns=5)]
    siege = dict(forces=(assault, garrison), city=True, era="medieval")
    knights = [groups("KNIGHT", 4)]
    infantry = [groups("SWORDSMAN", 4)]
    bows = [groups("ARCHER", 4)]
    weak = [dict(groups("SWORDSMAN", 4), hp=25)]
    even = [groups("SPEARMAN", 6)]
    drill = ("PROMOTION_DRILL1", "PROMOTION_DRILL2")
    screens = [groups("SPEARMAN", 4)]
    trained_archers = [groups("ARCHER", 4, *drill)]
    supporting_fire = dict(forces=(screens + trained_archers, screens + trained_archers),
                           city=True, era="medieval", city_defense=40)
    return {
        "Even infantry": dict(forces=(even, even), era="medieval"),
        "Even tanks, no damage": scenarios()["Impenetrable armor control"],
        "City garrison, 0% defense": dict(siege, city_defense=0),
        "City garrison, 20% defense": dict(siege, city_defense=20),
        "City garrison, 40% defense": dict(siege, city_defense=40),
        "City defenses fall during battle": dict(siege, city_defense=40, bombardment={2: 20, 3: 0}),
        "Spears vs unfortified garrison": dict(scenarios()["Spears vs unfortified garrison"], width=4),
        "Cavalry vs infantry head-on": dict(forces=(knights, infantry)),
        "Cavalry vs wounded screen": dict(forces=(knights, weak + bows)),
        "Cavalry vs wounded screen in forest": dict(forces=(knights, weak + bows), terrain="forest"),
        "Reserve rotation under fire": dict(forces=(line + line, assault + assault), era="medieval"),
        "Reserve rotation, even melee": dict(forces=(even + even, even + even), era="medieval"),
        "City deep-fire archery duel": supporting_fire,
        "Even city melee": dict(forces=(even, even), city=True, era="medieval"),
    }


def assess(first_seed, trials, catalog, rules, detail=False, battles=None):
    summary = Counter()
    if detail:
        print(f"{'Scenario':<36} {'W/D/R/X/M/S':>16} {'Rounds':>6} {'Def ends':>8} {'Deaths A/D':>12}")
    for name, scenario in (battles if battles is not None else scenarios()).items():
        result = Counter()
        for seed in range(first_seed, first_seed + trials):
            armies, reasons, rounds, phase, events = simulate(scenario, catalog, random.Random(seed), rules)
            result.update(events)
            result["rounds"] += rounds
            result["attacker deaths"] += len(armies[0].morale) - len(armies[0].survivors())
            result["defender deaths"] += len(armies[1].morale) - len(armies[1].survivors())
            retreats = [side for side, reason in enumerate(reasons) if reason]
            if not retreats:
                result["stalemate"] += 1
            elif len(retreats) == 2:
                result["mutual"] += 1
            else:
                side = retreats[0]
                result["defender exits"] += side
                result[reasons[side]] += 1
                if reasons[side] == "withdrawal":
                    result["withdrawal dead share"] += armies[side].casualties()
                if reasons[side] == "rout":
                    living = armies[side].survivors()
                    broken = len(armies[side].broken.intersection(living))
                    result["rout losses"] += broken * rules.broken_rout_loss + (len(living) - broken) * rules.active_rout_loss
                    result["rout survivors"] += len(living)
                    result["bloodless rout"] += int(armies[side].casualties() == 0)
                    result["volley rout"] += int(phase == "volley")
                    result["opening rout"] += int(phase == "volley" and rounds == 1)
            result["trials"] += 1
        summary.update(result)
        if detail:
            counts = "/".join(str(result[key]) for key in ("withdrawal", "bloodless rout", "rout", "destroyed", "mutual", "stalemate"))
            deaths = f"{result['attacker deaths'] / trials:.2f}/{result['defender deaths'] / trials:.2f}"
            print(f"{name:<36} {counts:>16} {result['rounds'] / trials:>6.2f} "
                  f"{result['defender exits']:>8} {deaths:>12}")
            if result["last stands"] or result["rotations"]:
                print(f"  Last stands {result['last stands']}, front-line rotations {result['rotations']}")
    return summary


def strength_demo(catalog, seed, rules):
    case = dict(width=3, forces=(
        [groups("ROME_PRAETORIAN", 3), groups("LONGBOWMAN", 3)],
        [groups("SWORDSMAN", 8)],
    ))
    trace = []
    _, reasons, _, _, _ = simulate(case, catalog, random.Random(seed), rules, strength_trace=trace)
    before_contact = [point for point in trace if point[0] == 0]
    final_by_round = {point[0]: point for point in trace if point[0] > 0}
    print(f"Seed {seed}. Three Heavy Swordsmen and three Longbowmen vs eight Swordsmen.")
    print("Strength shares are shown as combined arms / Swordsmen.")
    for number, phase, shares, _ in before_contact + list(final_by_round.values()):
        label = f"Round {number}" if number else phase
        split = f"{shares[0]:.1f}% / {shares[1]:.1f}%" if shares else "No fighting strength"
        print(f"{label:<14} {split}")
    for side, reason in zip(("Combined arms", "Swordsmen"), reasons):
        if reason:
            print(f"{side}: {reason}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--trials", type=int, default=100)
    parser.add_argument("--decisions", action="store_true", help="compare rotation, last stands, and intact city cover")
    parser.add_argument("--strength-demo", action="store_true", help="print one battle's strength shares by round")
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be positive")
    catalog = Catalog.load()
    base = RetreatRules()
    if args.strength_demo:
        strength_demo(catalog, args.seed, base)
        return
    variants = {
        "Deaths only": replace(base, wounded_weight=0),
        "40% weight for severe wounds": replace(base, wounded_weight=0.40),
        "35% weight for severe wounds": base,
        "35% weight for severe wounds, 50% broken to rout": replace(base, broken=0.50, city_rout_threshold=0.50),
    }
    if args.decisions:
        variants = {
            "Baseline decisions": base,
            "No mutual withdrawal rule": replace(base, mutual_casualties=2),
            "Reserve rotations at 40 morale": replace(base, rotation_threshold=40),
            "Last stand for orderly city withdrawal": replace(base, last_stand="withdrawal"),
            "Last stand for any defeated city garrison": replace(base, last_stand="any"),
            "City rout threshold at 60%": replace(base, city_rout_threshold=0.60),
            "One point of intact city cover": replace(base, intact_city_cover=1),
        }
    print("W/D/R/X/M/S = withdrawals / bloodless routs (subset of R) / routs / destroyed / mutual / stalemate")
    for name, rules in variants.items():
        print(f"\n{name}")
        summary = assess(args.seed, args.trials, catalog, rules, detail=True,
                         battles=decision_scenarios() if args.decisions else None)
        print("Total", dict(summary))


if __name__ == "__main__":
    main()
