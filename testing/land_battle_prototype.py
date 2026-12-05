"""Archived prototype mechanics for the original balance and retreat comparisons."""

import argparse
from collections import Counter
from dataclasses import dataclass, field
import json
from pathlib import Path
import random
import xml.etree.ElementTree as ET


ASSETS = Path(__file__).resolve().parents[1] / "Awakened RFC" / "Assets" / "XML"
SIDES = ("attackers", "defenders")
WIDTHS = {
    "ancient": 4, "classical": 4, "medieval": 6, "renaissance": 6,
    "industrial": 7, "modern": 7, "future": 7,
}
WIDTH_TECHS = frozenset(("TECH_IRON_WORKING", "TECH_FEUDALISM", "TECH_MILITARY_TRADITION", "TECH_MILITARY_SCIENCE"))
TERRAINS = ("open", "hills", "forest", "jungle", "forested-hills", "jungle-hills", "swamp")
WOODS = ("PROMOTION_WOODSMAN1", "PROMOTION_WOODSMAN2")
HILLS = ("PROMOTION_GUERILLA1",)
TARGETING_RULES = ("front first", "best damage", "protect the line")

def scenario_field_widths(scenario):
    if "width_techs" in scenario:
        widths = []
        for side in SIDES:
            known = set(scenario["width_techs"].get(side, ()))
            if known - WIDTH_TECHS:
                raise ValueError(f"Unknown width technologies for {side}: {sorted(known - WIDTH_TECHS)}")
            widths.append(3 + len(known))
        return tuple(widths)
    width = scenario.get("width", WIDTHS[scenario.get("era", "ancient")])
    return width, width


def city_frontage(width, defense):
    if defense >= 40:
        return max(2, width // 2)
    if defense > 0:
        return max(2, width * 3 // 5)
    return max(2, width * 3 // 4)


@dataclass(frozen=True)
class BalanceRules:
    wound_strength_percent: int = 100
    adjacent_collateral: bool = False
    gunpowder_inward: bool = False
    ranged_pressure_percent: int = 100
    hold_front: bool = False
    shared_frontage: bool = False
    off_lane_damage_percent: int = 100
    city_defender_morale_loss: int = 18


BASELINE = BalanceRules()
BALANCE_TUNING = BalanceRules(wound_strength_percent=25, adjacent_collateral=True,
                              gunpowder_inward=True, ranged_pressure_percent=50, hold_front=True,
                              shared_frontage=True, off_lane_damage_percent=50)


def groups(unit, count, *promotions):
    return {"unit": "UNIT_" + unit, "count": count, "promotions": promotions}


PRESETS = {
    "teutoburg-forest": {
        "era": "classical",
        "terrain": "forest",
        "attackers": [
            groups("AXEMAN", 4), groups("AXEMAN", 2, *WOODS),
            groups("SPEARMAN", 3), groups("SPEARMAN", 1, WOODS[0]),
        ],
        "defenders": [groups("ROME_PRAETORIAN", 6, "PROMOTION_COMBAT1")],
    },
    "agincourt": {
        "era": "medieval",
        "attackers": [groups("MACEMAN", 12), groups("KNIGHT", 3), groups("CROSSBOWMAN", 2)],
        "defenders": [groups("MACEMAN", 4), dict(groups("LONGBOWMAN", 8), fortify_turns=5)],
    },
    "legions-vs-axemen": {
        "attackers": [groups("ROME_PRAETORIAN", 4, "PROMOTION_COMBAT1", "PROMOTION_COMBAT2")],
        "defenders": [groups("AXEMAN", 12)],
    },
    "forest-specialists": {
        "terrain": "forest",
        "attackers": [
            groups("AXEMAN", 4), groups("AXEMAN", 1, *WOODS),
            groups("SPEARMAN", 1, WOODS[0]), groups("ARCHER", 3),
        ],
        "defenders": [groups("ROME_PRAETORIAN", 6)],
    },
    "siege-support": {
        "attackers": [groups("SPEARMAN", 4), groups("ARCHER", 4), groups("CATAPULT", 2)],
        "defenders": [groups("AXEMAN", 4), groups("ARCHER", 2)],
    },
    "cavalry-flanks": {
        "era": "medieval",
        "attackers": [groups("MACEMAN", 6), groups("KNIGHT", 2), groups("HORSE_ARCHER", 3)],
        "defenders": [groups("PIKEMAN", 5), groups("CROSSBOWMAN", 3)],
    },
    "reinforcements": {
        "attackers": [groups("AXEMAN", 4), groups("ARCHER", 2)],
        "defenders": [groups("SPEARMAN", 4), groups("ARCHER", 3)],
        "reinforcements": {"2": {"attackers": [groups("AXEMAN", 3), groups("CATAPULT", 2)]}},
    },
}


def read_xml(path):
    root = ET.parse(ASSETS / path).getroot()
    for element in root.iter():
        element.tag = element.tag.split("}")[-1]
    return root


def xml_number(element, key):
    return int(element.findtext(key, "0") or "0")


@dataclass
class Catalog:
    units: dict
    promotions: dict
    defines: dict

    @classmethod
    def load(cls):
        units = read_xml("Units/CIV4UnitInfos.xml").findall(".//UnitInfo")
        promotions = read_xml("Units/CIV4PromotionInfos.xml").findall(".//PromotionInfo")
        defines = read_xml("GlobalDefines.xml").findall(".//Define")
        return cls(
            {entry.findtext("Type"): entry for entry in units},
            {entry.findtext("Type"): entry for entry in promotions},
            {entry.findtext("DefineName"): xml_number(entry, "iDefineIntVal")
             for entry in defines if entry.find("iDefineIntVal") is not None},
        )


@dataclass(frozen=True)
class UnitType:
    kind: str
    promotion_names: tuple
    base_strength: int
    combat_class: str
    unit_class: str
    role: int
    cavalry: bool
    second_row_melee: bool
    values: dict
    modifiers: dict
    training_defense: dict
    rules: BalanceRules

    @classmethod
    def from_xml(cls, catalog, kind, promotion_names, mastery, rules):
        unit = catalog.units[kind]
        strength = 5 if kind == "UNIT_LONGBOWMAN" else xml_number(unit, "iCombat")
        if (unit.findtext("Domain") != "DOMAIN_LAND" or strength <= 0
                or xml_number(unit, "bSuicide") or xml_number(unit, "bHiddenNationality")):
            raise ValueError(f"{kind} is outside land-battle eligibility")
        combat_class = unit.findtext("Combat")
        unit_class = unit.findtext("Class")
        mounted = combat_class == "UNITCOMBAT_MOUNTED"
        ranged_mounted = mounted and (unit_class == "UNITCLASS_HORSE_ARCHER" or kind in {
            "UNIT_MONGOL_KESHIK", "UNIT_ARABIA_CAMELARCHER", "UNIT_KHMER_BALLISTA_ELEPHANT",
        })
        siege_engine = combat_class == "UNITCOMBAT_SIEGE" and kind != "UNIT_MACHINE_GUN"
        role = 2 if siege_engine else int(
            combat_class == "UNITCOMBAT_ARCHER" or ranged_mounted or kind == "UNIT_MACHINE_GUN"
        )
        promotions = [catalog.promotions[name] for name in promotion_names]
        entries = [unit] + promotions
        values = Counter()
        modifiers = Counter()
        training_defense = Counter()
        for entry in entries:
            for key in (
                "iCombatPercent", "iCityAttack", "iCityDefense", "iHillsAttack", "iHillsDefense",
                "iWithdrawalProb", "iCollateralDamage",
                "iCollateralDamageLimit", "iCollateralDamageMaxUnits", "bNoDefensiveBonus",
                "bRiver", "bIgnoreBuildingDefense", "iWithdrawalChange", "iCollateralDamageChange",
            ):
                values[key] += xml_number(entry, key)
            for key in (
                "FeatureAttacks", "FeatureDefenses", "TerrainAttacks", "TerrainDefenses",
                "UnitCombatMods", "UnitClassAttackMods", "UnitClassDefenseMods", "DomainMods",
            ):
                for modifier in entry.findall(f"{key}/*"):
                    if len(modifier) == 2:
                        modifiers[key, modifier[0].text] += int(modifier[1].text)
                        if entry.findtext("Type") in WOODS and key == "FeatureDefenses":
                            training_defense[modifier[0].text] += int(modifier[1].text)
            if entry.findtext("Type") in HILLS:
                training_defense["hills"] += xml_number(entry, "iHillsDefense")
        return cls(kind, promotion_names, strength, combat_class, unit_class, role,
                   mounted and unit_class != "UNITCLASS_WAR_ELEPHANT",
                   kind == "UNIT_JAPAN_SAMURAI" or (unit_class == "UNITCLASS_SPEARMAN" and mastery >= 2),
                   values, modifiers, training_defense, rules)

    def flanking_rating(self, terrain):
        if self.role == 2:
            return 0
        front_reach = self.combat_class == "UNITCOMBAT_MELEE" or (
            self.combat_class == "UNITCOMBAT_GUN" and self.rules.gunpowder_inward
        )
        rating = {
            "UNIT_LONGBOWMAN": 1, "UNIT_MONGOL_KESHIK": 1, "UNIT_CARTHAGE_NUMIDIAN_CAVALRY": 1,
            "UNIT_ETHIOPIAN_OROMO_WARRIOR": 1, "UNIT_AMERICAN_NAVY_SEAL": 1,
            "UNIT_MODERN_ARMOR": 1, "UNIT_AUTONOMOUS_TANK": 1,
            "UNIT_MALI_SKIRMISHER": 2, "UNIT_CHINA_CHOKONU": 2, "UNIT_MACHINE_GUN": 3,
        }.get(self.kind, int(front_reach))
        woods = "forest" in terrain or "jungle" in terrain
        if self.cavalry:
            rating += int(not woods and terrain != "swamp") + int("PROMOTION_FLANKING2" in self.promotion_names)
        if woods and "PROMOTION_WOODSMAN3" in self.promotion_names:
            rating += 1
        return rating + sum(name.startswith("PROMOTION_DRILL") for name in self.promotion_names)

    def armor(self):
        return {
            "UNITCLASS_SPEARMAN": 2, "UNITCLASS_PIKEMAN": 2, "UNITCLASS_SWORDSMAN": 3,
            "UNITCLASS_MACEMAN": 2, "UNITCLASS_KNIGHT": 3,
        }.get(self.unit_class, 0)


@dataclass(eq=False)
class Unit:
    type: UnitType
    hp: int
    order: int
    fortify: int = 0
    river: bool = False

    def strength(self, modifier=0, terrain="open", in_front=False):
        modifier += self.type.values["iCombatPercent"]
        base = self.type.base_strength * 100
        if modifier >= 0:
            effective = base * (100 + modifier) // 100
        else:
            effective = base * 100 // (100 - modifier)
        wound_penalty = (100 - self.hp) * self.type.rules.wound_strength_percent
        current = effective * (10000 - wound_penalty) // 10000
        if terrain == "swamp" and self.type.cavalry and self.type.role == 0:
            current = current * 75 // 100
        if in_front and self.type.role:
            current //= 4 if self.type.role == 2 else 2
        return max(1, current)

    def label(self):
        return f"{self.type.kind[5:]}#{self.order + 1}({self.hp}HP)"


@dataclass
class Formation:
    front: dict = field(default_factory=dict)
    support: dict = field(default_factory=dict)
    reserves: list = field(default_factory=list)
    exposed: dict = field(default_factory=dict)

    def targets(self):
        return dict(sorted({**self.front, **self.exposed}.items()))


def on_wings(units):
    cavalry = [unit for unit in units if unit.type.cavalry]
    center = [unit for unit in units if not unit.type.cavalry]
    return cavalry[::2] + center + cavalry[1::2][::-1]


def terrain_specialists(front, wooded, extra):
    if extra <= 0:
        return []
    advanced = next((unit for unit in front if WOODS[1] in unit.type.promotion_names), None) if wooded else None
    training = WOODS if wooded else HILLS
    if extra == 2 and advanced is not None:
        other = next((unit for unit in front if unit is not advanced
                      and any(promotion in unit.type.promotion_names for promotion in training)), None)
        if other is not None:
            return [other, advanced]
    return [unit for unit in front if any(promotion in unit.type.promotion_names for promotion in training)][:1]


def form_line(units, width, terrain, fortified=(), previous_front=None, city=False, ranged_experiment=False,
              flexible_ranged_rows=False, rating=None, side_width=None):
    if side_width is None:
        side_width = width
    def priority(unit):
        score = unit.strength(terrain=terrain) if rating is None else rating(unit)
        return -score, unit.order

    ordered = sorted(units, key=priority)
    melee, ranged, siege = ([unit for unit in ordered if unit.type.role == role] for role in range(3))
    held = {lane: unit for lane, unit in (previous_front or {}).items()
            if unit.hp >= 50 and unit.type.role == 0}
    if held:
        melee.sort(key=lambda unit: unit not in held.values())
    wooded = "forest" in terrain or "jungle" in terrain
    penalty = 0 if city else (2 if wooded or terrain == "swamp" else int("hills" in terrain))
    core_width = max(2, side_width - penalty)
    surplus = min(side_width - core_width, len(melee) - core_width)
    trained = [] if terrain == "swamp" else terrain_specialists(melee, wooded, surplus)
    wings = []
    if not city and not penalty and len(melee) > side_width:
        wings = [unit for unit in melee if unit.type.cavalry][:min(2, len(melee) - side_width)]
    core = [unit for unit in melee if unit not in trained and unit not in wings]
    reserves = core[core_width:]
    core = core[:core_width]
    screens = len(core) + len(trained)
    wing_count = min(2, max(0, len(ranged) - screens)) if screens and not city else 0
    ranged_wings = [unit for unit in ranged if unit in fortified][:wing_count]
    ranged = [unit for unit in ranged if unit not in ranged_wings]
    ranged_candidates = ranged + [
        unit for unit in reserves if unit.type.second_row_melee
        or (flexible_ranged_rows and unit.type.combat_class == "UNITCOMBAT_GUN")
    ]
    ranged_candidates.sort(key=priority)
    second_row = ranged_candidates[:screens]
    reserves = [unit for unit in reserves if unit not in second_row]
    ranged = [unit for unit in ranged if unit not in second_row]
    deep_reach = 2 if ranged_experiment else 3
    deep_ranged = [unit for unit in ranged if unit.type.flanking_rating(terrain) >= deep_reach]
    third_row = (siege + deep_ranged)[:screens]
    back = {1: second_row, 2: third_row}
    extras = [unit for unit in ranged + siege if unit not in third_row]
    vacancies = core_width - len(core)
    if not flexible_ranged_rows:
        core += extras[:vacancies]
    reserves += extras[vacancies:]

    core_start = 1 + (width - len(core)) // 2
    start = 1 + (width - len(core) - len(trained)) // 2
    left_trained = core_start - start
    core = on_wings(core)
    if held:
        pinned = [held.get(lane) for lane in range(core_start, core_start + len(core))]
        pinned = [unit if unit in core else None for unit in pinned]
        available = iter(unit for unit in core if unit not in pinned)
        core = [unit if unit is not None else next(available) for unit in pinned]
    front_units = trained[:left_trained] + core + trained[left_trained:]
    if wings:
        start -= 1
        front_units = wings[:1] + front_units + wings[1:]
    front = dict(enumerate(front_units, start))
    if flexible_ranged_rows and vacancies:
        regular_width = core_width + len(trained)
        first_regular = 1 + (width - regular_width) // 2
        open_lanes = sorted(
            (lane for lane in range(first_regular, first_regular + regular_width) if lane not in front),
            key=lambda lane: (abs(2 * lane - width - 1), lane),
        )
        front.update(zip(open_lanes, extras[:vacancies]))
        front = dict(sorted(front.items()))
    exposed = {}
    for unit, lane in zip(ranged_wings, (min(front, default=start) - 1, max(front, default=start - 1) + 1)):
        if 0 <= lane <= width + 1:
            exposed[lane] = unit
        else:
            reserves.append(unit)
    return Formation(front, back, reserves, exposed)


def target_lane(lane, unit, enemy, width, terrain, row=0):
    if lane in enemy.exposed:
        return lane
    if not enemy.front:
        return None
    if row == 2 and unit.type.role == 2:
        return min(enemy.front, key=lambda position: (abs(position - lane), position))
    direction = 1 if lane <= width // 2 else -1
    rating = unit.type.flanking_rating(terrain)
    if row and unit.type.role == 0:
        reach = 0
    else:
        reach = min(2, max(0, rating - 3 if row == 2 else rating))
    for distance in range(reach + 1):
        target = lane + distance * direction
        if target in enemy.front:
            return target
    return None


def ranged_targets(source, lane, row, enemy, terrain, gap=0):
    reach = source.type.flanking_rating(terrain)
    rows = ((0, enemy.targets()), (1, enemy.support[1]), (2, enemy.support[2]))
    return [(target_row, target_lane, target)
            for target_row, targets in rows
            for target_lane, target in targets.items()
            if gap + 2 * (max(0, row - 1) + target_row) + abs(target_lane - lane) <= reach]


def deploy(armies, width, terrain, fortified, previous_fronts, city=False, ranged_experiment=False,
           flexible_ranged_rows=False, rating=None, side_widths=None):
    if side_widths is None:
        side_widths = width, width
    formations = [form_line(armies[0], width, terrain, previous_front=previous_fronts[0],
                            city=city, ranged_experiment=ranged_experiment,
                            flexible_ranged_rows=flexible_ranged_rows, rating=rating, side_width=side_widths[0]),
                  form_line(armies[1], width, terrain, fortified, previous_fronts[1],
                            city=city, ranged_experiment=ranged_experiment,
                            flexible_ranged_rows=flexible_ranged_rows, rating=rating, side_width=side_widths[1])]
    while True:
        changed = False
        for side, formation in enumerate(formations):
            enemy = formations[1 - side]
            for lane, unit in list(formation.front.items())[::-1]:
                if flexible_ranged_rows and unit.type.role == 1:
                    reach = unit.type.flanking_rating(terrain)
                    has_target = any(abs(lane - target) <= reach for target in enemy.targets())
                else:
                    has_target = target_lane(lane, unit, enemy, width, terrain) is not None
                if not has_target:
                    formation.reserves.append(formation.front.pop(lane))
                    changed = True
            if formation.exposed:
                wings = (min(formation.front) - 1, max(formation.front) + 1) if formation.front else ()
                for lane, unit in list(formation.exposed.items()):
                    if lane not in wings or target_lane(lane, unit, enemy, width, terrain, row=1) is None:
                        formation.reserves.append(formation.exposed.pop(lane))
                        changed = True
        if not changed:
            break
    for side, formation in enumerate(formations):
        first_lane = 1 + (width - side_widths[side]) // 2
        screens = [lane for lane, unit in formation.front.items()
                   if first_lane <= lane < first_lane + side_widths[side] and unit.type.role == 0]
        for role in (2, 1):
            candidates = formation.support[role]
            formation.reserves.extend(candidates[len(screens):])
            row = on_wings(candidates[:len(screens)])
            start = (len(screens) - len(row)) // 2
            formation.support[role] = dict(zip(screens[start:], row))
    while True:
        changed = False
        for side, formation in enumerate(formations):
            enemy = formations[1 - side]
            for role in (2, 1):
                units = formation.support[role]
                for lane, unit in list(units.items()):
                    support_volley = unit.type.role == 1 or (
                        flexible_ranged_rows and unit.type.combat_class == "UNITCOMBAT_GUN"
                    )
                    if ranged_experiment and support_volley:
                        has_target = bool(ranged_targets(unit, lane, role, enemy, terrain))
                    else:
                        has_target = target_lane(lane, unit, enemy, width, terrain, row=role) is not None
                    if has_target:
                        continue
                    formation.reserves.append(unit)
                    del units[lane]
                    changed = True
        if not ranged_experiment or not changed:
            break
    return formations


@dataclass(frozen=True)
class Conditions:
    width: int
    terrain: str
    terrain_type: str
    city: bool
    city_defense: int
    natural_city_defense: int
    hill_defense: int
    river_penalty: int
    rules: BalanceRules


def match_strength(attacker, defender, conditions, opening, attacker_front, defender_front):
    attack = attacker.type
    defense = defender.type
    modifier = defender.fortify if opening and defense.role in (1, 2) else 0
    if not defense.values["bNoDefensiveBonus"]:
        if "hills" in conditions.terrain:
            modifier += conditions.hill_defense
        if conditions.city:
            modifier += (conditions.natural_city_defense if attack.values["bIgnoreBuildingDefense"]
                         else conditions.city_defense)
    if conditions.city:
        modifier += defense.values["iCityDefense"] - attack.values["iCityAttack"]
    if "hills" in conditions.terrain:
        modifier += (defense.values["iHillsDefense"] - defense.training_defense["hills"]
                     - attack.values["iHillsAttack"])
    feature = ("FEATURE_FOREST" if "forest" in conditions.terrain else
               "FEATURE_JUNGLE" if "jungle" in conditions.terrain else None)
    if feature:
        modifier += (defense.modifiers["FeatureDefenses", feature] - defense.training_defense[feature]
                     - attack.modifiers["FeatureAttacks", feature])
    else:
        modifier += (defense.modifiers["TerrainDefenses", conditions.terrain_type]
                     - attack.modifiers["TerrainAttacks", conditions.terrain_type])
    modifier += defense.modifiers["UnitCombatMods", attack.combat_class]
    modifier -= attack.modifiers["UnitCombatMods", defense.combat_class]
    modifier += defense.modifiers["UnitClassDefenseMods", attack.unit_class]
    modifier -= attack.modifiers["UnitClassAttackMods", defense.unit_class]
    modifier += defense.modifiers["DomainMods", "DOMAIN_LAND"]
    modifier -= attack.modifiers["DomainMods", "DOMAIN_LAND"]
    if attacker.river and not attack.values["bRiver"]:
        modifier -= conditions.river_penalty
    return (attacker.strength(terrain=conditions.terrain, in_front=attacker_front),
            defender.strength(modifier, conditions.terrain, in_front=defender_front))


def strike_damage(source, target, attacking, row, target_front, conditions, rng, opening):
    attacker, defender = (source, target) if attacking else (target, source)
    attacker_front, defender_front = (row == 0, target_front) if attacking else (target_front, row == 0)
    attack, defense = match_strength(attacker, defender, conditions, opening, attacker_front, defender_front)
    total = attack + defense
    attack_damage = (48 * attack + total // 2) // total
    damage = attack_damage if attacking else 48 - attack_damage
    if row:
        damage = damage * (50, 45, 70)[source.type.role] // 100
    if source.type.role == 2:
        spread = 75
    elif row or source.type.role == 1:
        spread = 50
    else:
        spread = 25
    return min(65, max(1, (damage * rng.randint(100 - spread, 100 + spread) + 50) // 100))


def cover_effectiveness(net_accuracy):
    if net_accuracy < 0:
        return 1 / (2 - net_accuracy)
    return (1 + net_accuracy) / (2 + net_accuracy)


def ranged_damage(source, target, conditions, attacking):
    gunpowder = source.type.combat_class == "UNITCOMBAT_GUN"
    base = 64 if gunpowder else 44
    piercing = 3 if gunpowder else int(source.type.unit_class == "UNITCLASS_CROSSBOWMAN")
    armor = max(0, target.type.armor() - piercing)
    cover = 0
    if attacking:
        cover = int(conditions.terrain != "open") + int(conditions.city_defense > 0) + target.fortify // 25
    accuracy = int(gunpowder)
    health_and_combat = source.strength(terrain=conditions.terrain) / (source.type.base_strength * 100)
    return base * health_and_combat * 2 / (2 + armor) * cover_effectiveness(accuracy - cover)


def pick_ranged_target(source, lane, row, formation, enemy, conditions, attacking, planned, targeting):
    shots = ranged_targets(source, lane, row, enemy, conditions.terrain)
    best = None
    for target_row, target_lane, target in shots:
        damage = ranged_damage(source, target, conditions, attacking)
        useful_damage = min(damage, max(0, target.hp - planned[target]))
        score = useful_damage
        if targeting == "protect the line" and target_row == 0:
            screen = formation.front.get(target_lane)
            screen_hp = screen.hp if screen is not None else 0
            score *= 1 + max(0, target.hp - screen_hp) / 100
        front_first = targeting == "front first" and target_row == 0 and useful_damage > 0
        rank = (front_first, score, -target_row, -abs(lane - target_lane), -target_lane)
        if best is None or rank > best[0]:
            best = (rank, target, damage)
    return best


def plan_strikes(formation, enemy, conditions, rng, attacking, opening, targeting=None):
    damage_by_unit = Counter()
    planned_ranged_damage = Counter()
    melee_damage = Counter()
    strongest = {}
    targets = enemy.targets()
    for row, units in ((0, formation.front), (2, formation.support[2]), (1, formation.support[1]),
                       (1, formation.exposed)):
        for lane, source in units.items():
            if targeting and ((row > 0 and source.type.role == 1) or source.type.combat_class == "UNITCOMBAT_GUN"):
                shot = pick_ranged_target(source, lane, row, formation, enemy, conditions, attacking,
                                          planned_ranged_damage, targeting)
                if shot is not None:
                    _, target, expected_damage = shot
                    planned_ranged_damage[target] += expected_damage
                    spread = 25 if source.type.combat_class == "UNITCOMBAT_GUN" else 50
                    damage = min(65, max(1, round(expected_damage * rng.randint(100 - spread, 100 + spread) / 100)))
                    damage_by_unit[target] += damage
                    strongest[target] = max(strongest.get(target, 0), damage)
                continue
            aim = target_lane(lane, source, enemy, conditions.width, conditions.terrain, row=row)
            impact = aim
            if row == 2 and source.type.role == 2:
                scatter = rng.randrange(100)
                impact += int(scatter >= 80) - int(scatter < 20)
            direct = impact in targets
            target = impact if direct else aim
            damage = strike_damage(source, targets[target], attacking, row, target in enemy.front,
                                   conditions, rng, opening)
            if row == 0 and source.type.role == 0 and aim != lane:
                damage = max(1, damage * conditions.rules.off_lane_damage_percent // 100)
            if targeting and source.type.role != 2:
                damage = max(1, damage * 2 // (2 + targets[target].type.armor()))
            if direct:
                victim = targets[impact]
                damage_by_unit[victim] += damage
                if row == 0 and source.type.role == 0:
                    melee_damage[victim] += damage
                if damage > strongest.get(victim, 0):
                    strongest[victim] = damage
            stats = source.type.values
            collateral = (damage * (stats["iCollateralDamage"] + stats["iCollateralDamageChange"]) + 150) // 300
            if collateral <= 0:
                continue
            neighbors = sorted((position for position in targets if position != impact),
                               key=lambda position: (abs(position - impact), position))
            for position in neighbors[:stats["iCollateralDamageMaxUnits"]]:
                if (conditions.rules.adjacent_collateral or not direct) and abs(position - impact) > 1:
                    break
                victim = targets[position]
                hp = victim.hp
                room = min(hp - 1, stats["iCollateralDamageLimit"] - (100 - hp))
                damage_by_unit[victim] += max(0, min(room - damage_by_unit[victim], collateral))
    return damage_by_unit, strongest, melee_damage


def make_units(specs, catalog, first_id=0, rules=BASELINE):
    units = []
    for spec in specs:
        count, hp = spec.get("count", 1), spec.get("hp", 100)
        fortify = spec.get("fortify", 0)
        fortify_turns = spec.get("fortify_turns", 0)
        if not isinstance(count, int) or count <= 0 or not isinstance(hp, int) or not 1 <= hp <= 100:
            raise ValueError("each unit group needs a positive count and HP from 1 to 100")
        if not isinstance(fortify, int) or fortify < 0:
            raise ValueError("fortify must be a nonnegative defense percentage")
        if not isinstance(fortify_turns, int) or fortify_turns < 0:
            raise ValueError("fortify_turns must be a nonnegative integer")
        if "fortify" not in spec:
            fortify = fortify_turns * 10
        mastery = spec.get("mastery", 0)
        if not isinstance(mastery, int) or not 0 <= mastery <= 3:
            raise ValueError("mastery must be an integer from 0 to 3")
        stats = UnitType.from_xml(catalog, spec["unit"], tuple(dict.fromkeys(spec.get("promotions", ()))),
                                  mastery, rules)
        units.extend(Unit(stats, hp, first_id + len(units), min(50, fortify), bool(spec.get("river", False)))
                     for _ in range(count))
    return units


def describe_formation(name, formation):
    print(f"  {name}")
    for label, row in (("Front", formation.front), ("Ranged", formation.support[1]),
                       ("Wings", formation.exposed), ("Third", formation.support[2])):
        print(f"    {label:<6} " + ("  ".join(f"{lane}={unit.label()}" for lane, unit in row.items()) or "—"))
    reserves = Counter(unit.type.kind[5:] for unit in formation.reserves)
    print("    Reserve " + (", ".join(f"{count} {kind}" for kind, count in sorted(reserves.items())) or "—"))


def simulate(scenario, catalog, rng, verbose, fortified_wings=True, hold_front=False, rules=BASELINE, targeting=None):
    terrain = scenario.get("terrain", "open")
    if terrain not in TERRAINS:
        raise ValueError(f"terrain must be one of {', '.join(TERRAINS)}")
    city_defense = int(scenario.get("city_defense", 0))
    city = bool(scenario.get("city", city_defense))
    side_widths = scenario_field_widths(scenario)
    if city:
        side_widths = tuple(city_frontage(width, city_defense) for width in side_widths) if "width_techs" in scenario else (3, 3)
    conditions = Conditions(
        max(side_widths),
        terrain, scenario.get("terrain_type", "TERRAIN_GRASS"), city,
        city_defense, int(scenario.get("natural_city_defense", 0)),
        catalog.defines["HILLS_EXTRA_DEFENSE"], catalog.defines["RIVER_ATTACK_MODIFIER"], rules,
    )
    armies = [make_units(scenario.get(side, ()), catalog, rules=rules) for side in SIDES]
    if not all(armies):
        raise ValueError("both sides need at least one starting unit")
    next_unit_id = [len(army) for army in armies]
    morale = [100, 100]
    reinforcement_budget = [18, 18]
    fortified = set()
    previous_fronts = (None, None)
    round_number = 0
    while True:
        round_number += 1
        arrivals = scenario.get("reinforcements", {}).get(str(round_number), {})
        for side, name in enumerate(SIDES):
            new_units = make_units(arrivals.get(name, ()), catalog, next_unit_id[side], rules)
            next_unit_id[side] += len(new_units)
            armies[side].extend(new_units)
            if round_number > 1:
                boost = min(reinforcement_budget[side], len(new_units) * 3)
                reinforcement_budget[side] -= boost
                morale[side] = min(100, morale[side] + boost)
        if round_number == 1 and fortified_wings:
            fortified = {unit for unit in armies[1] if unit.fortify > 0 and unit.type.combat_class == "UNITCOMBAT_ARCHER"}
        formations = deploy(armies, conditions.width, conditions.terrain, fortified, previous_fronts,
                            city=city, ranged_experiment=targeting is not None, side_widths=side_widths)
        if hold_front or rules.hold_front:
            previous_fronts = tuple(formation.front for formation in formations)
        if verbose:
            print(f"Round {round_number} · {terrain} · morale {morale[0]} / {morale[1]}")
            for name, formation in zip(SIDES, formations):
                describe_formation(name, formation)
        opening = round_number == 1
        damage_to_defenders = plan_strikes(formations[0], formations[1], conditions, rng, True, opening,
                                           targeting[0] if targeting else None)
        damage_to_attackers = plan_strikes(formations[1], formations[0], conditions, rng, False, opening,
                                           targeting[1] if targeting else None)
        planned = damage_to_attackers, damage_to_defenders
        pressure, losses = [0, 0], [0, 0]
        exposed_to_fire = [formation.targets() for formation in formations]
        frontage = max(len(formation.front) for formation in formations)
        for side in range(len(SIDES)):
            hits, strongest, melee_damage = planned[side]
            targets = list(exposed_to_fire[side].items())
            if targeting:
                for row in (1, 2):
                    targets.extend(formations[side].support[row].items())
            for lane, unit in targets:
                damage = min(unit.hp, hits[unit])
                stats = unit.type.values
                withdrawal = max(0, min(100, stats["iWithdrawalProb"] + stats["iWithdrawalChange"]))
                if damage == unit.hp and unit in strongest and withdrawal and rng.randrange(100) < withdrawal:
                    damage -= 1
                if rules.ranged_pressure_percent == 100:
                    pressure[side] += damage
                else:
                    melee_share = damage * melee_damage[unit] // max(1, hits[unit])
                    pressure[side] += melee_share + (damage - melee_share) * rules.ranged_pressure_percent // 100
                if verbose and damage:
                    print(f"  {SIDES[side]} lane {lane}: {unit.label()} takes {damage}")
                unit.hp -= damage
                losses[side] += int(not unit.hp)
            pressure[side] //= frontage if rules.shared_frontage else len(exposed_to_fire[side])
            armies[side] = [unit for unit in armies[side] if unit.hp]
        for side in range(len(SIDES)):
            baseline_loss = rules.city_defender_morale_loss if conditions.city and side == 1 else 18
            morale[side] -= (baseline_loss + pressure[side] // 2 + max(0, pressure[side] - pressure[1 - side])
                             + 30 * losses[side] // len(exposed_to_fire[side]))
        if verbose:
            print(f"  Morale {morale[0]} / {morale[1]}; casualties {losses[0]} / {losses[1]}\n")
        if not armies[0] or not armies[1] or min(morale) <= 0:
            winner = int(not armies[0] or (bool(armies[1]) and morale[1] >= morale[0]))
            return winner, round_number, [len(army) for army in armies]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", nargs="?", help="built-in scenario name or path to a JSON scenario")
    parser.add_argument("--list", action="store_true", help="list built-in scenarios")
    parser.add_argument("--seed", type=int, default=1, help="first simulator seed (default: 1)")
    parser.add_argument("--terrain", choices=TERRAINS, help="override the scenario's terrain")
    parser.add_argument("--no-fortified-wings", action="store_true", help="disable the experimental defender wing slots")
    parser.add_argument("--hold-front", action="store_true", help="keep regular front-line units at 50% HP or above")
    parser.add_argument("--balance-tuning", action="store_true", help="apply the proposed battle-balance rules")
    parser.add_argument("--trials", type=int, default=1, help="number of trials on consecutive seeds")
    args = parser.parse_args()
    if args.list:
        print("\n".join(PRESETS))
        return
    if not args.scenario or args.trials < 1:
        parser.error("supply a scenario and a positive trial count")
    try:
        scenario = PRESETS.get(args.scenario)
        if scenario is None:
            scenario = json.loads(Path(args.scenario).read_text(encoding="utf-8"))
        if args.terrain:
            scenario = dict(scenario, terrain=args.terrain)
        catalog = Catalog.load()
        wins = Counter()
        rounds = 0
        retreats = Counter()
        for trial in range(args.trials):
            winner, length, survivors = simulate(scenario, catalog, random.Random(args.seed + trial),
                                                 verbose=args.trials == 1, fortified_wings=not args.no_fortified_wings,
                                                 hold_front=args.hold_front,
                                                 rules=BALANCE_TUNING if args.balance_tuning else BASELINE)
            wins[SIDES[winner]] += 1
            rounds += length
            retreats[SIDES[1 - winner]] += survivors[1 - winner]
        if args.trials == 1:
            print(f"{SIDES[winner].capitalize()} win. Survivors {survivors[0]} / {survivors[1]} (attacker / defender).")
        else:
            print(f"{args.trials} trials, seeds {args.seed}–{args.seed + args.trials - 1}")
            for side in SIDES:
                print(f"  {side.capitalize()}: {wins[side]} wins ({wins[side] / args.trials:.1%}), "
                      f"{retreats[side]} total survivors in defeats")
            print(f"  Mean duration: {rounds / args.trials:.2f} rounds")
    except (KeyError, ValueError, OSError, ET.ParseError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
