"""Simulate the current Awakened RFC land battle rules outside Civ IV."""

import argparse
from collections import Counter, deque
from dataclasses import dataclass, field, replace
from functools import cache
import json
from math import floor
from pathlib import Path
import random
import re
import xml.etree.ElementTree as ET

from land_battle_prototype import (
    ASSETS, PRESETS, SIDES, TERRAINS, WIDTHS, WIDTH_TECHS, city_frontage, groups, read_xml, xml_number,
)


DLL = ASSETS.parents[1] / "CvGameCoreDLL"
FRONT, RANGED, SIEGE, WING = range(4)
# Match CvLandBattle.cpp.
MORALE_DAMAGE_MULTIPLIER = 1.70
BARBARIAN_ENTRY_MORALE_PERCENT = 90
MELEE, BOW, MOUNTED_BOW, GUN, VEHICLE, ENGINE = (
    "MELEE_WEAPON", "BOW_WEAPON", "MOUNTED_BOW_WEAPON", "GUN_WEAPON", "VEHICLE_WEAPON", "SIEGE_WEAPON",
)
DRILL = tuple(f"PROMOTION_DRILL{rank}" for rank in range(1, 5))


@dataclass(frozen=True)
class Profile:
    attack: int
    armor: int = 0
    penetration: int = 0
    accuracy: int = 0
    cover: int = 0
    reach: int = 1
    weapon: str = MELEE


class Catalog:
    def __init__(self):
        self.units = {node.findtext("Type"): node for node in read_xml("Units/CIV4UnitInfos.xml").findall(".//UnitInfo")}
        self.promotions = {node.findtext("Type"): node for node in
                           read_xml("Units/CIV4PromotionInfos.xml").findall(".//PromotionInfo")}
        source = (DLL / "CvLandBattle.cpp").read_text(encoding="utf-8")
        table = source.split("static const Entry aProfiles[] = {", 1)[1].split("};", 1)[0]
        rows = re.findall(r'\{\s*"(UNIT_\w+)",\s*\{([^{}]+)\}\s*\}', table)
        if not rows or len(rows) != table.count('"UNIT_'):
            raise ValueError("Could not read the DLL land combat profile table")
        self.profiles = {}
        for kind, values in rows:
            attack, armor, pen, accuracy, cover, reach, weapon = values.replace(" ", "").split(",")
            self.profiles[kind] = Profile(int(attack), int(armor), int(pen), int(accuracy), int(cover), int(reach), weapon)
        self.mastery = re.findall(r'\{"(UNIT_\w+)",\s*(\d+),\s*MASTERY_(\w+),\s*(-?\d+)\}',
                                  (DLL / "UnitMasteryData.inc").read_text(encoding="utf-8"))

    @cache
    def stats(self, kind, extra_promotions=(), mastery=0, civilization=None):
        info = self.units[kind]
        base_attack = xml_number(info, "iCombat")
        promotions = frozenset(extra_promotions) | {
            node.findtext("PromotionType") for node in info.findall("FreePromotions/FreePromotion")
            if xml_number(node, "bFreePromotion")
        }
        entries = [self.promotions[name] for name in promotions]
        if (info.findtext("Domain") != "DOMAIN_LAND" or base_attack <= 0 or xml_number(info, "bSuicide")
                or xml_number(info, "bHiddenNationality") or any(xml_number(p, "iKamikazePercent") for p in entries)):
            raise ValueError(f"{kind} is outside land-battle eligibility")
        bonuses = Counter()
        for unit, level, effect, amount in self.mastery:
            if unit == kind and int(level) <= mastery:
                bonuses[effect] += int(amount)
        profile = self.profiles.get(kind, Profile(base_attack))
        weapon = profile.weapon
        combat = info.findtext("Combat")
        unit_class = info.findtext("Class")
        mounted = combat == "UNITCOMBAT_MOUNTED"
        cavalry = mounted and unit_class != "UNITCLASS_WAR_ELEPHANT"
        training = {
            "CHARGE": weapon == MELEE,
            "SHIELDS": weapon in (MELEE, GUN, VEHICLE),
            "FLANK": cavalry and weapon == MELEE,
            "RANGE": weapon not in (MELEE, ENGINE),
            "MARKSMAN": weapon != MELEE,
            "ENTRENCH": not mounted and weapon != ENGINE,
            "KESHIK": kind == "UNIT_MONGOL_KESHIK",
        }
        active = frozenset(effect for effect, allowed in training.items()
                           if allowed and "PROMOTION_TRAINING_" + effect in promotions)
        profile = replace(profile,
                          armor=profile.armor + bonuses["BATTLE_ARMOR"] + ("SHIELDS" in active),
                          penetration=profile.penetration + bonuses["BATTLE_PENETRATION"],
                          accuracy=profile.accuracy + bonuses["BATTLE_ACCURACY"] + ("MARKSMAN" in active),
                          cover=profile.cover + bonuses["BATTLE_COVER"],
                          reach=profile.reach + bonuses["BATTLE_REACH"] + ("FLANK" in active) + ("RANGE" in active))
        city_attack = xml_number(info, "iCityAttack") + sum(xml_number(p, "iCityAttack") for p in entries)
        if mounted and civilization == "CIVILIZATION_DELHI":
            city_attack += 25
        return Stats(kind, unit_class, combat, profile, promotions, active, bonuses, cavalry,
                     sum(xml_number(p, "iCombatPercent") for p in entries),
                     city_attack + bonuses["CITY_ATTACK"],
                     xml_number(info, "iCityDefense") + sum(xml_number(p, "iCityDefense") for p in entries)
                     + bonuses["CITY_DEFENSE"],
                     not xml_number(info, "bNoDefensiveBonus"))


@dataclass(frozen=True)
class Stats:
    kind: str
    unit_class: str
    combat: str
    profile: Profile
    promotions: frozenset
    training: frozenset
    mastery: Counter
    cavalry: bool
    combat_bonus: int
    city_attack: int
    city_defense: int
    can_fortify: bool

    @property
    def role(self):
        return SIEGE if self.profile.weapon == ENGINE else FRONT if self.profile.weapon == MELEE else RANGED

    @property
    def melee_cavalry(self):
        return self.cavalry and self.role == FRONT

    @property
    def support_melee(self):
        return self.kind == "UNIT_JAPAN_SAMURAI" or self.mastery["SUPPORT_ROW"] > 0

    @property
    def screens_siege(self):
        return self.kind == "UNIT_MECHANIZED_INFANTRY" or (
            self.combat == "UNITCOMBAT_GUN" and self.profile.weapon == GUN)

    @property
    def melee_share(self):
        if self.role == FRONT:
            return 1.0
        return 0.25 if self.profile.weapon in (ENGINE, MOUNTED_BOW) else 0.5


@dataclass(eq=False)
class Unit:
    stats: Stats
    hp: int
    order: int
    fortify_turns: int
    fortify_cover: int
    fortified_archer: bool
    morale: int
    front_lane: int = -1
    pinned: bool = False

    @property
    def ready(self):
        return self.hp > 0 and self.morale > 0

    @property
    def rating(self):
        profile = self.stats.profile
        return (profile.attack + profile.armor + profile.penetration) * self.hp

    def label(self):
        return f"{self.stats.kind[5:]}#{self.order + 1}({self.hp}HP/{self.morale}M)"


@dataclass(frozen=True)
class Ground:
    terrain: str
    city: bool
    city_defense: int
    width: int

    @property
    def wooded(self):
        return "forest" in self.terrain or "jungle" in self.terrain

    @property
    def marsh(self):
        return self.terrain == "swamp"

    @property
    def penalty(self):
        return 0 if self.city else 2 if self.wooded or self.marsh else int("hills" in self.terrain)

    @property
    def open_mounted(self):
        return not self.city and self.terrain == "open"


def field_widths(scenario):
    if "width_techs" in scenario:
        widths = []
        for side in SIDES:
            techs = set(scenario["width_techs"].get(side, ()))
            if techs - WIDTH_TECHS:
                raise ValueError(f"Unknown width technologies for {side}: {sorted(techs - WIDTH_TECHS)}")
            widths.append(3 + len(techs))
        return widths
    width = scenario.get("width")
    if width is None:
        width = WIDTHS[scenario["era"]] if "era" in scenario else 3
    if not isinstance(width, int) or not 3 <= width <= 7:
        raise ValueError("Field width must be an integer from 3 to 7")
    return width, width


def make_units(specs, catalog, side, first_id, opening, fortified_wings):
    units = []
    for spec in specs:
        count, hp, mastery = spec.get("count", 1), spec.get("hp", 100), spec.get("mastery", 0)
        turns = spec.get("fortify_turns", spec.get("fortify", 0) // 10)
        if any(not isinstance(value, int) for value in (count, hp, mastery, turns)):
            raise ValueError("Count, HP, mastery and fortify turns must be integers")
        if count < 1 or not 1 <= hp <= 100 or not 0 <= mastery <= 3 or turns < 0:
            raise ValueError("Use positive count, 1–100 HP, 0–3 mastery and nonnegative fortify turns")
        civilization = spec.get("civilization")
        stats = catalog.stats(spec["unit"], tuple(sorted(set(spec.get("promotions", ())))), mastery, civilization)
        morale = max(1, hp * BARBARIAN_ENTRY_MORALE_PERCENT // 100) if civilization == "CIVILIZATION_BARBARIAN" else hp
        fortified = bool(fortified_wings and side == 1 and opening and turns and stats.can_fortify
                         and stats.combat == "UNITCOMBAT_ARCHER")
        units.extend(Unit(stats, hp, first_id + len(units), turns, int(turns >= 3) + int(turns >= 5),
                          fortified, morale) for _ in range(count))
    return units


def reach(unit, ground):
    stats = unit.stats
    rating = stats.profile.reach
    if stats.role == SIEGE:
        return rating
    if stats.role != FRONT or stats.cavalry:
        rating += sum(promotion in stats.promotions for promotion in DRILL)
        rating += ground.wooded and "PROMOTION_WOODSMAN3" in stats.promotions
    if stats.cavalry:
        rating += "PROMOTION_FLANKING2" in stats.promotions
        rating = max(int(stats.melee_cavalry), rating - (2 if ground.marsh else int(ground.wooded)))
    return rating


def fire_reaches(unit, ground, rating, source_row, target_row, lane_gap, gap=0):
    if unit.stats.profile.weapon == MOUNTED_BOW and ground.open_mounted:
        lane_gap = max(0, lane_gap - 1)
    return gap + lane_gap + 2 * max(0, source_row + target_row - 1) <= rating


def cavalry_on_wings(units):
    mounted = [unit for unit in units if unit.stats.cavalry]
    return mounted[::2] + [unit for unit in units if not unit.stats.cavalry] + mounted[1::2][::-1]


@dataclass(frozen=True)
class Slot:
    unit: Unit
    row: int
    lane: int


@dataclass
class Formation:
    width: int
    ground: Ground
    rows: list = field(default_factory=lambda: [{} for _ in range(4)])
    rear: list = field(default_factory=lambda: [[], []])
    reserves: list = field(default_factory=list)

    def can_strike(self, unit, row, lane, enemy):
        source = FRONT if row == WING else row
        rating = reach(unit, self.ground)
        for index, targets in enumerate(enemy.rows):
            depth = FRONT if index == WING else index
            for target in targets:
                distance = abs(lane - target)
                if unit.stats.role == SIEGE:
                    possible = depth == FRONT if source == SIEGE else distance == 0 and depth <= RANGED
                elif unit.stats.role == RANGED:
                    possible = fire_reaches(unit, self.ground, rating, source, depth, distance) or (
                        source == FRONT and distance == 0 and depth <= RANGED)
                elif source == RANGED:
                    possible = depth == FRONT and distance == 0
                elif unit.stats.melee_cavalry:
                    possible = depth + 1 + distance <= rating
                else:
                    possible = ((depth <= RANGED and distance == 0) or
                                (depth == FRONT and target == lane + (1 if 2 * lane <= self.ground.width + 1 else -1)))
                if possible:
                    return True
        return False

    def trim(self, enemy, row):
        front = self.rows[FRONT]
        changed = False
        for lane in reversed(tuple(self.rows[row])):
            unit = self.rows[row][lane]
            wing = row != WING or (front and lane in (min(front) - 1, max(front) + 1))
            if not wing or not self.can_strike(unit, row, lane, enemy):
                self.reserves.append(self.rows[row].pop(lane))
                changed = True
        return changed

    def finish(self, enemy):
        first = 1 + (self.ground.width - self.width) // 2
        screened = [lane for lane in self.rows[FRONT] if first <= lane < first + self.width]
        for row, units in zip((RANGED, SIEGE), self.rear):
            self.reserves.extend(units[len(screened):])
            deployed = cavalry_on_wings(units[:len(screened)])
            start = (len(screened) - len(deployed)) // 2
            self.rows[row] = dict(zip(screened[start:], deployed))
            self.trim(enemy, row)

    def slots(self):
        return [Slot(unit, FRONT if row == WING else row, lane)
                for row, units in enumerate(self.rows) for lane, unit in units.items()]


def form_line(army, width, ground):
    formation = Formation(width, ground)
    roles = [[unit for unit in army if unit.ready and unit.stats.role == role] for role in range(3)]
    previous = {unit.front_lane: unit for unit in roles[FRONT] if unit.front_lane >= 0 and unit.hp >= 50}
    held = set(previous.values())
    roles[FRONT].sort(key=lambda unit: (unit not in held, -unit.rating, unit.order))
    def rank(unit):
        return -unit.rating, unit.order

    for units in roles[1:]:
        units.sort(key=rank)

    terrain_width = max(2, width - ground.penalty)
    extra = 0 if ground.marsh else min(width - terrain_width, max(0, len(roles[FRONT]) - terrain_width))
    trained = []
    if extra:
        basic = {"PROMOTION_WOODSMAN1", "PROMOTION_WOODSMAN2"} if ground.wooded else {"PROMOTION_GUERILLA1"}
        advanced = next((unit for unit in roles[FRONT] if "PROMOTION_WOODSMAN2" in unit.stats.promotions), None)
        if extra == 2 and advanced:
            other = next((unit for unit in roles[FRONT] if unit is not advanced and unit.stats.promotions & basic), None)
            if other:
                trained = [other, advanced]
        if not trained:
            trained = [unit for unit in roles[FRONT] if unit.stats.promotions & basic][:1]
    wing_count = min(2, max(0, len(roles[FRONT]) - terrain_width)) if not ground.city and not ground.penalty else 0
    wings = [unit for unit in roles[FRONT] if unit.stats.melee_cavalry][:wing_count]
    line = [unit for unit in roles[FRONT] if unit not in trained and unit not in wings]
    core, reserves = line[:terrain_width], formation.reserves
    reserves.extend(line[terrain_width:])
    screens = len(core) + len(trained)

    ranged = roles[RANGED]
    horse_count = min(2 - len(wings), max(0, len(ranged) - (screens == 0))) if ground.open_mounted else 0
    exposed = [unit for unit in ranged if unit.stats.profile.weapon == MOUNTED_BOW and not unit.pinned][:horse_count]
    ranged = [unit for unit in ranged if unit not in exposed]
    extra_ranged = min(2 - len(wings) - len(exposed), max(0, len(ranged) - screens)) if not ground.city and screens else 0
    exposed.extend([unit for unit in ranged if unit.stats.combat == "UNITCOMBAT_GUN" or unit.fortified_archer][:extra_ranged])
    ranged = [unit for unit in ranged if unit not in exposed]
    second = sorted(ranged + [unit for unit in reserves if unit.stats.support_melee], key=rank)
    second = second[:min(terrain_width, max(screens, len(second) - max(0, terrain_width - screens)))]
    reserves[:] = [unit for unit in reserves if unit not in second]
    ranged = [unit for unit in ranged if unit not in second]
    siege_vacancies = max(0, min(terrain_width - len(core), len(roles[SIEGE]) - screens))
    siege_screens = [unit for unit in ranged if unit.stats.screens_siege][:siege_vacancies]
    core.extend(siege_screens)
    ranged = [unit for unit in ranged if unit not in siege_screens]
    third_candidates = roles[SIEGE] + [
        unit for unit in ranged if unit.stats.profile.weapon != MOUNTED_BOW and reach(unit, ground) >= 2
    ]
    third = third_candidates[:screens + len(siege_screens)]
    formation.rear = [second, third]
    for unit in ranged + roles[SIEGE]:
        if unit not in third:
            (core if len(core) < terrain_width else reserves).append(unit)

    first_core = 1 + (ground.width - len(core)) // 2
    first = 1 + (ground.width - len(core) - len(trained)) // 2
    pinned = [previous.get(first_core + index) for index in range(len(core))]
    pinned = [unit if unit in core else None for unit in pinned]
    free = iter(unit for unit in cavalry_on_wings(core) if unit not in pinned)
    core = [unit if unit is not None else next(free) for unit in pinned]
    left = first_core - first
    front = trained[:left] + wings[:1] + core + trained[left:] + wings[1:]
    first -= bool(wings)
    formation.rows[FRONT] = dict(enumerate(front, first))
    for lane in (first - 1, first + len(front)):
        if exposed and 0 <= lane <= ground.width + 1:
            formation.rows[WING][lane] = exposed.pop(0)
    reserves.extend(exposed)
    return formation


def deploy(armies, widths, ground):
    attack, defense = (form_line(army, width, ground) for army, width in zip(armies, widths))
    while any([attack.trim(defense, FRONT), defense.trim(attack, FRONT),
               attack.trim(defense, WING), defense.trim(attack, WING)]):
        pass
    attack.finish(defense)
    defense.finish(attack)
    return attack, defense


def cover(target, defending, ground):
    unit = target.unit
    stats = unit.stats
    value = stats.profile.cover + int("forest" in ground.terrain)
    if stats.profile.weapon == MOUNTED_BOW and ground.open_mounted and not unit.pinned:
        value += 1
    if defending and stats.role != FRONT:
        value += int(ground.city_defense > 0) + int(ground.city_defense >= 40) + unit.fortify_cover
    if defending and unit.fortify_cover and "ENTRENCH" in stats.training:
        value += 1
    return value


def damage(source, target, ground, attacking, ranged, protection=0, share=1.0, roll=100):
    src, dst = source.unit.stats, target.unit.stats
    attack, pen = src.profile.attack, src.profile.penetration
    if not ranged:
        attack += "CHARGE" in src.training
        if src.role != FRONT and src.profile.weapon != VEHICLE:
            if src.profile.weapon in (GUN, ENGINE):
                attack *= 2
            pen = 0
        if ((dst.combat == "UNITCOMBAT_MOUNTED" and src.unit_class in (
                "UNITCLASS_SPEARMAN", "UNITCLASS_LIGHT_SPEARMAN", "UNITCLASS_PIKEMAN"))
                or (src.kind == "UNIT_GREEK_PHALANX" and dst.unit_class == "UNITCLASS_CHARIOT")):
            attack *= 2
    bonus = src.combat_bonus + (src.city_attack if ground.city and attacking else 0)
    armor_bonus = dst.city_defense if ground.city and attacking else 0
    effective_attack = attack * max(0, 100 + bonus) * roll / 10000.0
    armor = dst.profile.armor * max(0, 100 + armor_bonus) / 100.0
    net = src.profile.accuracy + (ground.open_mounted and "KESHIK" in src.training) - protection
    effectiveness = 1.0 if not ranged else 2 * (net + 1) / (net + 2) if net >= 0 else 2 / (2 - net)
    siege_bonus = src.mastery["SIEGE_DAMAGE"] if ranged and dst.role == SIEGE else 0
    return (4 * max(0.0, effective_attack - max(0.0, armor - pen)) * effectiveness + siege_bonus) * share


def plan_fire(slots, ground, gap, rng):
    strikes, fired = [], set()
    for side, own in enumerate(slots):
        enemy = slots[1 - side]
        screens = {slot.lane: slot.unit.hp for slot in own if slot.row == FRONT and slot.unit.ready}
        expected, splash = Counter(), Counter()
        for source in own:
            unit, role = source.unit, source.unit.stats.role
            support = role == FRONT and source.row == RANGED and unit.stats.support_melee
            if (not unit.ready or unit.pinned or (role == FRONT and not support)
                    or (role == SIEGE and source.row != SIEGE)):
                continue
            rating = 0 if support else reach(unit, ground)
            if role == SIEGE and gap > rating:
                continue
            share = 0.5 if support else 1.0
            best, aim, estimate = -1, None, 0
            for target in enemy:
                lane_gap = abs(source.lane - target.lane)
                if not target.unit.ready:
                    continue
                if role == SIEGE:
                    if target.row != FRONT:
                        continue
                elif not fire_reaches(unit, ground, rating, source.row, target.row, lane_gap, gap):
                    continue
                raw = damage(source, target, ground, side == 0, True, cover(target, side == 0, ground), share)
                score = min(raw, max(0.0, target.unit.hp - expected[target]))
                if target.row == FRONT:
                    score *= 1.5 + max(0, target.unit.hp - screens.get(target.lane, 0)) / 100.0
                if role == SIEGE:
                    score = 1 / (1 + lane_gap)
                if score > best:
                    best, aim, estimate = score, target, raw
            if aim is None:
                continue
            fired.add(unit)
            expected[aim] += estimate
            roll = rng.randint(65, 135)
            if role == SIEGE:
                scatter = max(0, min(50, 20 - 5 * unit.stats.profile.accuracy))
                direction = rng.randrange(100)
                impact = aim.lane + (1 if direction >= 100 - scatter else -1 if direction < scatter else 0)
                splash_percent = unit.stats.mastery["SPLASH"]
                for target in enemy:
                    offset = abs(target.lane - impact)
                    if not target.unit.ready or target.row != FRONT or offset > int(splash_percent > 0):
                        continue
                    hit = damage(source, target, ground, side == 0, True, cover(target, side == 0, ground),
                                 splash_percent / 100.0 if offset else 1.0, roll)
                    hit = floor(hit + 0.5)
                    if offset:
                        hit = min(hit, max(0, target.unit.hp - 1 - splash[target]))
                        splash[target] += hit
                    strikes.append((source, target, hit))
            else:
                hit = damage(source, aim, ground, side == 0, True, cover(aim, side == 0, ground), share, roll)
                chance = unit.stats.mastery["FOREST_DOUBLE_DAMAGE"]
                if hit > 0 and chance and "forest" in ground.terrain and rng.randrange(100) < chance:
                    hit *= 2
                strikes.append((source, aim, floor(hit + 0.5)))
    return strikes, fired


def melee_target(source, own, enemy, ground, attacking):
    targets = {(slot.row, slot.lane): slot for slot in enemy if slot.unit.ready}
    if not source.unit.stats.melee_cavalry:
        inward = 1 if 2 * source.lane <= ground.width + 1 else -1
        return (targets.get((FRONT, source.lane)) or targets.get((FRONT, source.lane + inward))
                or targets.get((RANGED, source.lane)))

    rating = max(1, reach(source.unit, ground))
    screens = {slot.lane: slot.unit.hp for slot in own if slot.row == FRONT and slot.unit.hp > 0}
    visited = {(0, source.lane)}
    route = deque([(0, source.lane, 0)])
    first, last = (1, ground.width) if ground.city or ground.wooded or ground.marsh else (0, ground.width + 1)
    best, aim = -1, None
    while route:
        row, lane, distance = route.popleft()
        for depth, lateral in ((row + 1, lane), (row, lane - 1), (row, lane + 1), (row - 1, lane)):
            if not (0 <= depth <= 3 and first <= lateral <= last) or (depth, lateral) in visited:
                continue
            visited.add((depth, lateral))
            target = targets.get((depth - 1, lateral))
            hp = target.unit.hp if target else 0
            if target:
                score = min(hp, damage(source, target, ground, attacking, False))
                if depth == 1:
                    score *= 1 + max(0, hp - screens.get(lateral, 0)) / 100.0
                    if lateral == source.lane:
                        score *= 2
                if score > best:
                    best, aim = score, target
            if hp <= 25 and distance + 1 < rating:
                route.append((depth, lateral, distance + 1))
    return aim


def plan_shock(slots, ground, fired, rng):
    strikes = []
    primary = [{}, {}]
    for side, own in enumerate(slots):
        for source in own:
            if source.row != FRONT or source.unit in fired or not source.unit.ready:
                continue
            target = melee_target(source, own, slots[1 - side], ground, side == 0)
            if target:
                primary[side][source] = target
                hit = damage(source, target, ground, side == 0, False,
                             share=source.unit.stats.melee_share, roll=rng.randint(75, 125))
                strikes.append((source, target, floor(hit + 0.5)))
    for side, own in enumerate(slots):
        for source in own:
            ranged = source.unit.stats.role != FRONT
            if ranged and source in primary[side]:
                continue
            best, threat = (-1, 0), None
            for enemy, target in primary[1 - side].items():
                distance = abs(source.lane - enemy.lane)
                if target != source or (not ranged and (not distance or primary[side].get(source) == enemy)):
                    continue
                score = damage(enemy, source, ground, side == 1, False), -distance
                if score > best:
                    best, threat = score, enemy
            if threat:
                share = source.unit.stats.melee_share * (0.5 if not ranged or source.unit in fired else 1.0)
                hit = damage(source, threat, ground, side == 0, False, share=share, roll=rng.randint(75, 125))
                strikes.append((source, threat, floor(hit + 0.5)))
    return strikes, primary


def plan_pursuit(slots, ground, winner):
    strikes, expected = [], Counter()
    attacking = winner == 0
    for source in slots[winner]:
        unit = source.unit
        ranged = unit.stats.role == RANGED
        if not unit.ready or unit.pinned or (not ranged and not unit.stats.melee_cavalry):
            continue
        if not ranged and attacking and ground.city:
            continue
        rating = reach(unit, ground)
        aim, best = None, 0
        for target in slots[1 - winner]:
            remaining = target.unit.hp - expected[target]
            if remaining <= 0:
                continue
            lane_gap = abs(source.lane - target.lane)
            if ranged:
                if not fire_reaches(unit, ground, rating, source.row, target.row, lane_gap, 1):
                    continue
            elif 1 + lane_gap + target.row > rating:
                continue
            protection = cover(target, attacking, ground) if ranged else 0
            hit = floor(damage(source, target, ground, attacking, ranged, protection, 0.5) + 0.5)
            effective = min(hit, remaining)
            if effective > best:
                aim, best = target, effective
        if aim is not None:
            expected[aim] += best
            strikes.append((source, aim, best))
    return strikes


def apply_phase(slots, strikes, label, verbose, pursuit=False):
    incoming, hits = Counter(), Counter()
    for source, target, amount in strikes:
        incoming[target] += amount
        hits[source, target] += amount
    factors = {slot: min(1.0, slot.unit.hp / amount) for slot, amount in incoming.items() if amount > 0}
    morale, recovery = Counter(), Counter()
    for side, own in enumerate(slots):
        for target in own:
            if target not in factors:
                continue
            strongest, credit = 0, None
            for source in slots[1 - side]:
                hit = hits[source, target] * factors[target]
                returned = hits[target, source] * factors.get(source, 1.0)
                morale[target] += MORALE_DAMAGE_MULTIPLIER * max(0, hit - 0.5 * returned)
                if hit > strongest:
                    strongest, credit = hit, source
            if incoming[target] >= target.unit.hp and credit:
                recovery[credit] += 10
    losses = [0, 0]
    for side, own in enumerate(slots):
        for slot in own:
            if slot.unit.hp <= 0 or (not pursuit and not slot.unit.ready):
                continue
            delta = recovery[slot] - morale[slot]
            for neighbor in own:
                if abs(slot.row - neighbor.row) + abs(slot.lane - neighbor.lane) == 1:
                    delta += 0.15 * (recovery[neighbor] - morale[neighbor])
            loss = min(slot.unit.hp, incoming[slot])
            if not pursuit:
                slot.unit.morale = max(0, min(100, floor(slot.unit.morale + delta + 0.5)))
            slot.unit.hp -= loss
            losses[side] += loss
            if verbose and loss:
                print(f"  {label} {SIDES[side]} row {slot.row + 1} lane {slot.lane}: "
                      f"{slot.unit.label()} takes {loss}")
    return losses


def retreat_status(armies, ground, recent, shock):
    status, casualties = [], []
    for side, army in enumerate(armies):
        living = [unit for unit in army if unit.hp > 0]
        broken = sum(not unit.ready for unit in living)
        threshold = 75 if ground.city and side == 1 else 60
        status.append("destroyed" if not living else "rout" if 100 * broken >= threshold * len(living) else None)
        casualties.append((len(army) - len(living) + 0.35 * sum(unit.hp <= 25 for unit in living)) / len(army))
    if shock and not any(status):
        taken, dealt = map(sum, recent)
        advantage = (dealt > taken and 5 * dealt >= 6 * taken, taken > dealt and 5 * taken >= 6 * dealt)
        for side in range(2):
            if not advantage[side] and casualties[side] >= 0.45 and casualties[side] - casualties[1 - side] >= 0.10:
                status[side] = "withdrawal"
        if not any(status) and not any(advantage) and min(casualties) >= 0.55:
            status = ["withdrawal", "withdrawal"]
    return status


@dataclass(frozen=True)
class BattleResult:
    winner: int | None
    rounds: int
    survivors: tuple
    surviving_hp: tuple
    retreat: tuple


def simulate(scenario, catalog, rng, verbose=False, fortified_wings=True):
    terrain = scenario.get("terrain", "open")
    if terrain not in TERRAINS:
        raise ValueError(f"Unknown terrain {terrain!r}")
    defense = int(scenario.get("city_defense", 0))
    city = bool(scenario.get("city", defense))
    widths = field_widths(scenario)
    if city:
        widths = tuple(city_frontage(width, defense) for width in widths)
    ground = Ground(terrain, city, defense if city else 0, max(widths))
    armies = [[], []]
    recent = [deque([0, 0], maxlen=2) for _ in SIDES]
    quiet = rounds = 0
    stalemate = False
    status = [None, None]
    opening = not scenario.get("immediate_contact", False)
    reinforcements = scenario.get("reinforcements", {})
    while not any(status):
        for side, name in enumerate(SIDES):
            specs = reinforcements.get(str(rounds + 1), {}).get(name, ())
            if rounds == 0:
                specs = list(scenario.get(name, ())) + list(specs)
            armies[side].extend(make_units(specs, catalog, side, len(armies[side]), rounds == 0, fortified_wings))
        if not all(armies):
            raise ValueError("Both sides need at least one starting unit")
        formations = deploy(armies, widths, ground)
        slots = tuple(formation.slots() for formation in formations)
        if verbose:
            print(f"Round {rounds + 1} | {terrain} | frontage {widths[0]}/{widths[1]}")
            for side, formation in zip(SIDES, formations):
                print(f"  {side.capitalize()}")
                for label, row in zip(("Front", "Ranged", "Third", "Wings"), formation.rows):
                    print(f"    {label:<7}" + "  ".join(f"{lane}={unit.label()}" for lane, unit in row.items()))
                print(f"    Reserve {len(formation.reserves)}")
        for army, line in zip(armies, slots):
            for unit in army:
                unit.front_lane = -1
            for slot in line:
                if slot.row == FRONT:
                    slot.unit.front_lane = slot.lane
        if opening:
            hold = city or any(unit.ready and (unit.fortify_turns or unit.fortified_archer) for unit in armies[1])
            for gap in (3, 2, 1) if hold else (3, 1):
                shots, _ = plan_fire(slots, ground, gap, rng)
                apply_phase(slots, shots, f"Approach {gap}", verbose)
                status = retreat_status(armies, ground, recent, False)
                for army in armies[:1 if hold else 2]:
                    for unit in army:
                        unit.fortify_cover = 0
                if any(status):
                    break
            opening = False
            if any(status):
                break
            slots = tuple(formation.slots() for formation in deploy(armies, widths, ground))
            for army, line in zip(armies, slots):
                for unit in army:
                    unit.front_lane = -1
                for slot in line:
                    if slot.row == FRONT:
                        slot.unit.front_lane = slot.lane

        fighting_hp = [sum(unit.hp for unit in army if unit.ready) for army in armies]
        fire, fired = plan_fire(slots, ground, 0, rng)
        fire_losses = apply_phase(slots, fire, "Fire", verbose)
        status = retreat_status(armies, ground, recent, False)
        if any(status):
            break
        shock, primary = plan_shock(slots, ground, fired, rng)
        shock_losses = apply_phase(slots, shock, "Shock", verbose)
        losses = [fire_loss + shock_loss for fire_loss, shock_loss in zip(fire_losses, shock_losses)]
        for side, army in enumerate(armies):
            for unit in army:
                unit.pinned = False
            for source, target in primary[1 - side].items():
                if (source.unit.ready and target.unit.ready and target.unit.stats.role != FRONT
                        and target.unit.stats.kind not in ("UNIT_HORSE_ARCHER", "UNIT_MONGOL_KESHIK")):
                    target.unit.pinned = True
            recent[side].append(10000 * losses[side] // max(1, fighting_hp[side]))
        rounds += 1
        status = retreat_status(armies, ground, recent, True)
        quiet = 0 if any(losses) else quiet + 1
        if not any(status) and (quiet >= 2 or rounds >= 100):
            status[0] = "withdrawal"
            stalemate = True
        if not any(status):
            for army in armies:
                for unit in army:
                    if unit.ready:
                        unit.morale = min(100, unit.morale + 5)

    winner = None if all(status) else 0 if status[1] else 1
    if winner is not None and not stalemate and status[1 - winner] in ("withdrawal", "rout"):
        strikes = plan_pursuit(slots, ground, winner)
        apply_phase(slots, strikes, "Pursuit", verbose, pursuit=True)
    return BattleResult(winner, rounds, tuple(sum(unit.hp > 0 for unit in a) for a in armies),
                        tuple(sum(unit.hp for unit in a) for a in armies), tuple(status))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", nargs="?", help="built-in name or JSON file")
    parser.add_argument("--list", action="store_true", help="list built-in scenarios")
    parser.add_argument("--seed", type=int, default=1, help="first simulator seed (default: 1)")
    parser.add_argument("--terrain", choices=TERRAINS, help="override the scenario terrain")
    parser.add_argument("--no-fortified-wings", action="store_true", help="disable fortified archer wing slots")
    parser.add_argument("--trials", type=int, default=1, help="trials on consecutive seeds")
    args = parser.parse_args()
    if args.list:
        print("\n".join(PRESETS))
        return
    if not args.scenario or args.trials < 1:
        parser.error("Supply a scenario and a positive trial count")
    try:
        scenario = PRESETS.get(args.scenario)
        if scenario is None:
            scenario = json.loads(Path(args.scenario).read_text(encoding="utf-8"))
        if args.terrain:
            scenario = dict(scenario, terrain=args.terrain)
        catalog = Catalog()
        results = [simulate(scenario, catalog, random.Random(args.seed + trial), args.trials == 1,
                            not args.no_fortified_wings) for trial in range(args.trials)]
        if args.trials == 1:
            result = results[0]
            outcome = "Mutual disengagement" if result.winner is None else SIDES[result.winner].capitalize() + " win"
            print(f"{outcome}. Survivors {result.survivors[0]} / {result.survivors[1]} (attacker / defender).")
            print("Retreat: " + " / ".join(reason or "held" for reason in result.retreat))
        else:
            wins = Counter(result.winner for result in results)
            print(f"{args.trials} trials, seeds {args.seed} to {args.seed + args.trials - 1}")
            for side, label in enumerate(SIDES):
                survivors = sum(result.survivors[side] for result in results) / args.trials
                print(f"  {label.capitalize()}: {wins[side]} wins ({wins[side] / args.trials:.1%}), "
                      f"{survivors:.2f} mean survivors")
            print(f"  Mutual disengagements: {wins[None]}")
            print(f"  Mean completed contact rounds: {sum(result.rounds for result in results) / args.trials:.2f}")
    except (KeyError, ValueError, OSError, ET.ParseError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
