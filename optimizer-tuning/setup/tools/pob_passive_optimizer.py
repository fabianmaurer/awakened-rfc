"""Bounded deterministic search over passive routes and ordinary jewel placements."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from itertools import islice, zip_longest
from math import isfinite
import os
import json
import re
import random
import xml.etree.ElementTree as ET

from .pob_build import BuildError, validate_xml, request_engine
from .pob_edit import assess_baseline
from .pob_passives import selected_spec, validate_allocations, shortest_path


ORDINARY_BASES = {"Crimson Jewel", "Viridian Jewel", "Cobalt Jewel", "Prismatic Jewel"}
SEARCH_PRESETS = {
    "quick": (4, 1, 3),
    "standard": (16, 2, 3),
    "deep": (48, 4, 6),
}
MAX_WORKERS = 8
# The pinned standard tree grants up to 23 quest points plus one for killing the bandits.
MAX_QUEST_PASSIVE_POINTS = 24


@dataclass(frozen=True)
class SearchTuning:
    """Offline calibration controls; defaults preserve the production search."""
    local_radius: int = 5
    local_probability: float = 0.7
    weighted_local_probability: float = 0.7
    mastery_probability: float = 0.45
    extra_refunds: int = 2
    refund_heuristic_weight: float = 1.0
    refund_preview_weight: float = 10.0
    refund_noise: float = 5.0
    unique_parents: bool = False

    def __post_init__(self):
        for name in ("local_probability", "weighted_local_probability", "mastery_probability"):
            value = getattr(self, name)
            if type(value) not in (int, float) or not isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{name} must be between 0 and 1")
            object.__setattr__(self, name, float(value))
        for name in ("refund_heuristic_weight", "refund_preview_weight", "refund_noise"):
            value = getattr(self, name)
            if type(value) not in (int, float) or not isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative")
            object.__setattr__(self, name, float(value))
        for name, low in (("local_radius", 1), ("extra_refunds", 0)):
            if type(getattr(self, name)) is not int or not low <= getattr(self, name) <= 10:
                raise ValueError(f"{name} must be an integer between {low} and 10")
        if type(self.unique_parents) is not bool:
            raise ValueError("unique_parents must be boolean")


DEFAULT_TUNING = SearchTuning()


def unique_parents(parents, index):
    unique = {}
    for entry in parents:
        spec = entry[3].summary["tree_sets"][index]
        identity = (entry[1], entry[2], tuple(sorted((m["node_id"], m["effect_id"])
                                                  for m in spec["masteries"])))
        unique.setdefault(identity, entry)
    return list(unique.values())


def automatic_workers(cpu_count):
    return max(1, min(4, cpu_count // 2))


def evaluate_batch(evaluate, batch, workers):
    if workers == 1:
        return list(map(evaluate, batch))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(evaluate, batch))


def resolve_workers(requested):
    cpu_count = getattr(os, "process_cpu_count", os.cpu_count)() or 1
    return (automatic_workers(cpu_count) if requested == "auto" else requested), cpu_count


def ordinary_jewel(item):
    return item["base"] in ORDINARY_BASES and item["rarity"].upper() in {"MAGIC", "RARE", "NORMAL"}


def fixed_jewel(item):
    # The pinned Watcher's Eye has no radius or passive graph effects.
    return (item["rarity"].upper() == "UNIQUE" and item["base"] == "Prismatic Jewel"
            and item["name"] in {"Watcher's Eye", "Watcher's Eye, Prismatic Jewel"})


def supported_fixed_jewel(item):
    return (item["rarity"].upper() == "UNIQUE"
            or item["base"] in {"Large Cluster Jewel", "Medium Cluster Jewel", "Small Cluster Jewel"})


def nearby_paths(tree, allocated, blocked=frozenset(), detached=frozenset(), max_length=3):
    paths = set()
    unavailable = allocated | blocked

    def visit(node, path):
        path = path | {node}
        if (len(path) <= 2 or tree.nodes[node]["type"] in {"notable", "socket"}
                or (max_length > 3 and allocated.intersection(tree.links[node]))):
            paths.add(path)
        if len(path) < max_length:
            for neighbor in tree.links[node]:
                if neighbor not in unavailable and neighbor not in path and eligible(tree.nodes[neighbor]):
                    visit(neighbor, path)

    for origin in sorted(allocated - detached):
        if tree.nodes[origin]["type"] == "mastery":
            continue
        for node in tree.links[origin]:
            if node not in unavailable and eligible(tree.nodes[node]):
                visit(node, frozenset())
    return sorted(paths, key=lambda group: (len(group), sorted(group)))


def eligible(node):
    return (node["in_tree"] and not node["blighted"] and not node["ascendancy"]
            and not node.get("choice")
            and node["type"] in {"normal", "notable", "keystone", "socket"})


def rank_growth(tree, original, placements, pool, limit, baseline, evaluate, args, *,
                blocked=frozenset(), detached=frozenset()):
    paths = {"normal": [], "notable": [], "socket": []}
    for path in nearby_paths(tree, original, blocked, detached):
        if len(path) > limit - baseline["regular_points"]:
            continue
        types = {tree.nodes[node]["type"] for node in path}
        if "socket" in types:
            sockets = sorted(node for node in path if tree.nodes[node]["type"] == "socket")
            if len(sockets) == 1:
                paths["socket"].extend(
                    (original | path, tuple(sorted((*placements, (sockets[0], item))))) for item in pool
                )
        else:
            category = "notable" if types & {"notable", "keystone"} else "normal"
            paths[category].append((original | path, placements))

    states = (state for row in zip_longest(*paths.values()) for state in row if state is not None)
    batch = list(islice(states, args.get("max_evaluations", 8)))
    workers, _ = resolve_workers(args.get("workers", "auto"))
    entries = evaluate_batch(evaluate, batch, min(len(batch), workers)) if batch else []
    ranked = []
    before = baseline["value"]
    for entry in entries:
        if entry is None:
            continue
        score, nodes, jewels, document = entry
        after = score["value"]
        requirements = score["requirements"]
        if (after is None or not isfinite(after) or requirements["attribute_deficits"]
                or requirements["main_skill_disabled"]
                or score.get("flask_shortfalls")
                or score["shortfalls"].keys() - baseline["shortfalls"].keys()):
            continue
        points = score["regular_points"] - baseline["regular_points"]
        gain = before - after if args.get("order") == "lowest" else after - before
        gain_percent = 100 * gain / abs(before) if before else None
        per_point = (gain_percent if gain_percent is not None else gain) / points
        defense = floor_progress(baseline["shortfalls"], score["shortfalls"]) / points
        if defense < 0 or (not score["feasible"] and defense <= 0
                           and score["shortfalls"].keys() == baseline["shortfalls"].keys()):
            continue
        floors_cleared = len(baseline["shortfalls"]) - len(score["shortfalls"])
        key = (-defense, -floors_cleared / points, -per_point, points, sorted(nodes - original), jewels)
        ranked.append((key, {
            **score, "point_cost": points, "added_nodes": sorted(nodes - original),
            "objective_gain": gain, "gain_percent_per_point": gain_percent / points if before else None,
            "objective_gain_per_point": gain / points, "floor_progress_per_point": defense,
            "added_jewels": [{"node_id": node, "item_id": item} for node, item in jewels if node in nodes - original],
        }, document))
    return {"evaluations": len(entries), "workers": min(len(batch), workers),
            "ranking": "floor_progress_then_gain_per_point" if baseline["shortfalls"] else "gain_per_point",
            "rejected": len(entries) - len(ranked)}, sorted(ranked, key=lambda entry: entry[0])[:args.get("limit", 3)]


def floor_progress(before, after):
    def deficit(row):
        value = row["value"]
        if value is None or not isfinite(value):
            return 1.0
        return max(0, row["minimum"] - value) / max(1, abs(row["minimum"]))

    return sum(deficit(row) - (deficit(after[name]) if name in after else 0.0)
               for name, row in before.items())


def adaptive_candidates(tree, spec, base_nodes, masteries, protected, blocked, detached, generated,
                        overrides, limit, point_offset, rng, count, seen, coverage, objective, refund_scores, tuning=DEFAULT_TUNING):
    """Sample connected allocations and independent refunds without objective-specific exclusions."""
    current_masteries = dict(masteries)
    choices = [node for node, data in tree.nodes.items()
               if data["in_tree"] and not data["blighted"] and not data["ascendancy"]
               and not data.get("choice") and data["type"] in {"normal", "notable", "keystone", "mastery"}
               and node not in base_nodes and node not in blocked]
    local = nearby_paths(tree, base_nodes, blocked, detached, tuning.local_radius)
    defensive = objective in {"TotalEHP", "PhysicalMaximumHitTaken", "FireMaximumHitTaken",
                              "ColdMaximumHitTaken", "LightningMaximumHitTaken", "ChaosMaximumHitTaken"}
    def hint(path):
        text = " ".join(stat.lower() for node in path for stat in tree.nodes[node].get("stats", []))
        terms = ("block", "maximum life", "damage taken", "suppression", "maximum resistance") if defensive else (
                 "damage", "attack speed", "cast speed", "critical strike", "area of effect")
        return 1 + sum(4 if word == "block" else 1 for word in terms if word in text)
    local_weights = [hint(path) for path in local]
    initial_count = len(count)
    # Every indexed eligible target has a chance; local and relevant targets receive more samples.
    attempts = 0
    while len(count) < coverage["target_batch"] and attempts < coverage["target_batch"] * 60:
        attempts += 1
        if local and rng.random() < tuning.local_probability:
            path = rng.choices(local, weights=local_weights, k=1)[0] if rng.random() < tuning.weighted_local_probability else rng.choice(local)
        else:
            goal = rng.choice(choices) if choices else None
            path = shortest_path(tree, base_nodes, goal) if goal is not None else None
            if path is None:
                continue
            path = frozenset(path)
        if not path or path & blocked or any(tree.nodes[n]["type"] == "socket" for n in path):
            continue
        nodes = set(base_nodes) | set(path)
        selected = dict(current_masteries)
        for node in path:
            if tree.nodes[node]["type"] == "mastery":
                options = sorted(tree.masteries.get(node, set()) - set(selected.values()))
                if not options:
                    break
                selected[node] = rng.choice(options)
        else:
            # Occasionally propose an additional mastery next to the new allocation.
            if rng.random() < tuning.mastery_probability:
                near = sorted({other for node in nodes if node not in detached for other in tree.links[node]
                               if other in tree.masteries and other not in nodes and other not in blocked})
                if near:
                    node = rng.choice(near)
                    effects = sorted(tree.masteries[node] - set(selected.values()))
                    if effects:
                        nodes.add(node)
                        selected[node] = rng.choice(effects)
            desired = max(0, len(nodes) + point_offset - limit)
            # Variable additional refunds make multistep changes possible, including
            # giving up an existing mastery and independently located leaf nodes.
            desired += rng.randrange(0, tuning.extra_refunds + 1)
            failed = False
            for _ in range(desired):
                candidates = [node for node in nodes - set(path) - protected - blocked
                              if node not in detached and tree.nodes[node]["type"] in
                              {"normal", "notable", "keystone", "mastery"}
                              and not tree.nodes[node]["ascendancy"] and not tree.nodes[node].get("choice")]
                def refund_priority(node):
                    text = " ".join(tree.nodes[node].get("stats", [])).lower()
                    penalty = 5 if "reservation" in text else 0
                    penalty += 2 if any(word in text for word in ("maximum life", "maximum resistance", "block")) else 0
                    penalty -= 1 if tree.nodes[node]["type"] == "mastery" else 0
                    penalty -= 0.5 if any(word in text for word in ("+30 to dexterity", "+30 to intelligence")) else 0
                    # Randomness keeps all candidates eligible, while PoB's own
                    # single-node preview helps preserve valuable nodes.
                    return (penalty * tuning.refund_heuristic_weight
                            + refund_scores.get(node, 0) * tuning.refund_preview_weight
                            + rng.random() * tuning.refund_noise)
                candidates.sort(key=refund_priority)
                for node in candidates:
                    trial = nodes - {node}
                    trial_masteries = {n: e for n, e in selected.items() if n != node}
                    candidate_spec = {**spec, "allocated_node_ids": sorted(trial),
                                      "masteries": [{"node_id": n, "effect_id": e}
                                                    for n, e in trial_masteries.items()]}
                    check = validate_allocations(tree, candidate_spec, remote=detached, mastery_overrides=overrides)
                    if check["valid"]:
                        nodes, selected = trial, trial_masteries
                        break
                else:
                    failed = True
                    break
            if failed:
                continue
            candidate_spec = {**spec, "allocated_node_ids": sorted(nodes),
                              "masteries": [{"node_id": n, "effect_id": e} for n, e in selected.items()]}
            check = validate_allocations(tree, candidate_spec, remote=detached, mastery_overrides=overrides)
            if not check["valid"] or check["points_used"]["regular"] + len(generated) > limit:
                continue
            mastery_tuple = tuple(selected.items())
            key = (frozenset(nodes), mastery_tuple)
            if key in seen:
                continue
            seen.add(key)
            count.append((frozenset(nodes), mastery_tuple))
    coverage["generation_attempts"] += attempts
    coverage["generated"] += len(count) - initial_count


def optimize_passives(document, tree, checkout, args, *, runner=None, rank_paths=False, layouts=(), tuning=DEFAULT_TUNING):
    scenario = args.get("scenario", {})
    baseline, response = assess_baseline(document.native_xml, checkout, scenario, runner=runner,
                                         passive_search=True)
    summary = baseline.summary
    index = summary["selected_sets"]["tree"] - 1
    active = summary["tree_sets"][index]
    items = {item["id"]: item for item in summary["items"]}
    placements = tuple(sorted((socket["node_id"], socket["item_id"]) for socket in active["jewel_sockets"]
                              if socket["item_id"]))
    if scenario.get("tree_set", active["id"]) != active["id"]:
        raise BuildError("invalid_scenario", "Select the tree to optimize in the saved build first.")
    if any(not (ordinary_jewel(items[item]) or supported_fixed_jewel(items[item])) for _, item in placements):
        raise BuildError("unsupported_tree_transformation",
                         "Optimization requires supported jewels.")
    fixed_placements = any(not (ordinary_jewel(items[item]) or fixed_jewel(items[item]))
                           for _, item in placements)
    context = response["passive_search"]
    generated = frozenset(context["generated"])
    detached = frozenset(context["remote"])
    overrides = frozenset(active["override_node_ids"])
    blocked = frozenset(context["locked"])
    original = frozenset(active["allocated_node_ids"]) - generated
    spec = {**active, "jewel_sockets": [], "override_node_ids": []}
    allocation = validate_allocations(tree, {**spec, "allocated_node_ids": sorted(original)},
                                      remote=detached, mastery_overrides=overrides)
    points = summary["passive_points"]
    if (not allocation["valid"] or set(allocation["allocated_node_ids"]) != original
            or {**points, "regular": points["regular"] - len(generated)} != allocation["points_used"]
            or (not fixed_placements and (generated or detached or blocked))):
        raise BuildError("passive_verification_failed", "The indexed tree differs from PoB's active allocation.")
    protected = set(args.get("keep_nodes", []))
    if protected - (original | generated):
        raise BuildError("invalid_arguments", "Every keep_nodes entry must already be allocated.")
    blocked |= overrides
    protected.update((blocked | detached) & original)
    regular = points["regular"]
    quest_points = args.get("quest_passive_points")
    if quest_points is not None and not 0 <= quest_points <= MAX_QUEST_PASSIVE_POINTS:
        raise BuildError("invalid_arguments", "quest_passive_points must be between 0 and 24.")
    progression_cap = summary["level"] - 1 + (MAX_QUEST_PASSIVE_POINTS if quest_points is None else quest_points)
    limit = min(args.get("max_points", regular if quest_points is None else progression_cap), progression_cap)

    pool = {}
    if fixed_placements and args.get("candidate_jewels"):
        raise BuildError("invalid_arguments", "Omit candidate_jewels when equipped jewel placements stay fixed.")
    for item_id, item in enumerate(args.get("candidate_jewels", []), start=max(items, default=0) + 1):
        # PoB parses the exact item text and the saved socket is checked below.
        if not re.match(r"\ARarity: (?:NORMAL|MAGIC|RARE)\s", item, re.IGNORECASE):
            raise BuildError("invalid_arguments", "Candidate jewels require a normal, magic, or rare PoB item header.")
        pool[item_id] = item
    owned = {item for _, item in placements}
    if len(owned) != len(placements):
        raise BuildError("invalid_build", "Each equipped passive jewel must have a distinct item ID.")
    available = ([] if fixed_placements
                 else sorted({item for item in owned if ordinary_jewel(items[item])} | pool.keys()))
    fixed_sockets = {node: item for node, item in placements if fixed_jewel(items[item])}
    metric = args["metric"]
    minimums = args.get("minimum_metrics", {})
    strict = args.get("strict_minimum_metrics", {})
    if any(type(value) not in (int, float) or not -1e308 <= value <= 1e308
           for thresholds in (minimums, strict) for value in thresholds.values()):
        raise BuildError("invalid_arguments", "Metric thresholds must be finite numbers.")
    baseline_evaluation = response["assessment"]["evaluation"]
    for name in {metric, *minimums, *strict}:
        if name not in baseline_evaluation["metrics"]:
            raise BuildError("unknown_metric", f"Unknown evaluation metric {name!r}.")

    def measure(assessment, points):
        evaluation = assessment["evaluation"]
        values = evaluation["metrics"]
        value = values[metric]
        misses = {}
        for thresholds, exclusive in ((minimums, False), (strict, True)):
            for name, floor in thresholds.items():
                actual = values[name]
                if actual is None or not isfinite(actual) or actual < floor or (exclusive and actual == floor):
                    misses[name] = {"value": actual, "minimum": floor, "strict": exclusive}
        flask_sustain = evaluation["flask_sustain"]
        flask_shortfalls = [row["slot"] for row in flask_sustain if row["status"] != "passes_rate_check"
                            and args.get("require_flask_sustain", False)]
        if args.get("require_mana_for_skill", False):
            available_mana, mana_cost = values.get("ManaUnreserved"), values.get("ManaCost")
            if available_mana is None or mana_cost is None or available_mana < mana_cost:
                misses["mana_for_skill"] = {"value": available_mana, "minimum": mana_cost,
                                             "strict": False}
        feasible = (value is not None and isfinite(value) and not misses and points <= limit and not flask_shortfalls
                    and not assessment["attribute_deficits"] and not assessment["main_skill_disabled"])
        return {"value": value, "feasible": feasible, "shortfalls": misses, "regular_points": points,
                "flask_sustain": flask_sustain, "flask_shortfalls": flask_shortfalls,
                "point_shortfall": max(0, points - limit),
                "requirements": {key: assessment[key] for key in ("attribute_deficits", "main_skill_disabled")}}

    def rank(entry):
        score, nodes, jewels, _ = entry
        value = score["value"]
        objective = -value if args.get("order") != "lowest" and value is not None else value
        requirements = score["requirements"]
        deficit = sum((max(0, row["minimum"] - row["value"]) / max(1, abs(row["minimum"]))
                       if row["minimum"] is not None and row["value"] is not None and isfinite(row["value"]) else float("inf"))
                      for row in score["shortfalls"].values())
        return (not score["feasible"], score["point_shortfall"], bool(requirements["main_skill_disabled"]),
                len(requirements["attribute_deficits"]), len(score["flask_shortfalls"]),
                len(score["shortfalls"]), deficit,
                objective if objective is not None and isfinite(objective) else float("inf"),
                len(nodes), sorted(nodes), jewels)

    def saved_overrides(xml):
        spec_xml, _ = selected_spec(validate_xml(xml, "PoB export"))
        return [ET.tostring(node).strip() for node in spec_xml.findall("Overrides/Override")]

    baseline_overrides = saved_overrides(baseline.native_xml) if overrides else []

    def evaluate(nodes, jewels, masteries=None):
        masteries = masteries if masteries is not None else tuple(
            (row["node_id"], row["effect_id"]) for row in active["masteries"])
        selected_masteries = [{"node_id": node, "effect_id": effect} for node, effect in masteries]
        root = validate_xml(baseline.native_xml, "PoB export")
        spec_xml, _ = selected_spec(root)
        full_nodes = nodes | generated
        spec_xml.set("nodes", ",".join(map(str, sorted(full_nodes))))
        spec_xml.set("masteryEffects", ",".join(f"{{{node},{effect}}}" for node, effect in masteries))
        if not fixed_placements:
            sockets = spec_xml.find("Sockets")
            if sockets is None:
                sockets = ET.SubElement(spec_xml, "Sockets")
            for socket in sockets.findall("Socket"):
                if int(socket.get("itemId")):
                    sockets.remove(socket)
            for node, item in jewels:
                for empty in sockets.findall(f"Socket[@nodeId='{node}']"):
                    sockets.remove(empty)
                ET.SubElement(sockets, "Socket", nodeId=str(node), itemId=str(item))
                if item in pool:
                    ET.SubElement(root.find("Items"), "Item", id=str(item)).text = "\n" + pool[item] + "\n"
        candidate, result = assess_baseline(ET.tostring(root, encoding="unicode"), checkout, scenario,
                                            runner=runner, passive_search=True)
        saved = candidate.summary
        saved_tree = saved["tree_sets"][index]
        saved_jewels = tuple(sorted((s["node_id"], s["item_id"]) for s in saved_tree["jewel_sockets"] if s["item_id"]))
        saved_items = {item["id"]: item for item in saved["items"]}
        resolved = result["passive_search"]
        if (saved_tree["allocated_node_ids"] != sorted(full_nodes) or saved_jewels != jewels
                or frozenset(resolved["generated"]) != generated
                or (frozenset(resolved["locked"]) | overrides) != blocked or frozenset(resolved["remote"]) - detached
                or saved_tree["masteries"] != selected_masteries
                or saved_tree["override_node_ids"] != active["override_node_ids"]
                or (overrides and saved_overrides(candidate.native_xml) != baseline_overrides)
                or saved["main_skill"] != summary["main_skill"]
                or saved["selected_sets"] != summary["selected_sets"]
                or saved["tree_sets"][:index] != summary["tree_sets"][:index]
                or saved["tree_sets"][index + 1:] != summary["tree_sets"][index + 1:]
                or any(saved[key] != summary[key] for key in ("item_sets", "config_sets", "skill_sets"))
                or saved["passive_points"] != {**points, "regular": regular + len(nodes) - len(original)}
                or any(item not in saved_items or not (
                    (fixed_placements and saved_items[item] == items[item])
                    or ordinary_jewel(saved_items[item]) or (fixed_sockets.get(node) == item
                                                         and fixed_jewel(saved_items[item])))
                       for node, item in jewels)):
            return None
        return measure(result["assessment"], saved["passive_points"]["regular"]), nodes, jewels, candidate

    def score_candidate(state):
        try:
            return evaluate(*state)
        except BuildError as error:
            if error.code not in {"invalid_build", "edit_validation_failed"}:
                raise
            return None

    baseline_score = measure(response["assessment"], regular)
    if rank_paths:
        before = baseline_score["value"]
        if before is None or not isfinite(before):
            raise BuildError("unsupported_metric", "Path ranking requires a finite baseline objective.")
        report, ranked = rank_growth(tree, original, placements, pool, limit, baseline_score,
                                     score_candidate, args, blocked=blocked, detached=detached)
        return {**report, "metric": metric, "baseline": baseline_score, "max_points": limit,
                "scenario": baseline_evaluation["scenario"]}, [(row, doc) for _, row, doc in ranked]
    initial = (baseline_score, original, placements, baseline)
    best = initial
    beam = [initial]
    count = rejected = 0
    preset = args.get("preset", "quick")
    default_budget, default_rounds, default_width = SEARCH_PRESETS[preset]
    budget = args.get("max_evaluations", default_budget)
    if len(layouts) > budget:
        raise BuildError("invalid_arguments", "Candidate layouts must fit within max_evaluations.")
    layout_results = []
    if layouts:
        equipped = {str(slot["item_id"]) for item_set in summary["item_sets"] for slot in item_set["slots"]}

        def equipment(xml):
            root = validate_xml(xml, "PoB export")
            return {item.get("id"): ET.tostring(item).strip() for item in root.findall("Items/Item")
                    if item.get("id") in equipped}

        baseline_equipment = equipment(baseline.native_xml)
        for handle, layout in layouts:
            candidate, result = assess_baseline(layout.native_xml, checkout, scenario, runner=runner,
                                               passive_search=True)
            saved = candidate.summary
            saved_tree = saved["tree_sets"][index] if len(saved["tree_sets"]) > index else {}
            full_nodes = frozenset(saved_tree.get("allocated_node_ids", ()))
            if (saved != layout.summary or equipment(candidate.native_xml) != baseline_equipment
                    or any(saved[key] != summary[key] for key in (
                        "class", "ascendancy", "level", "main_skill", "selected_sets", "item_sets",
                        "config_sets", "skill_sets"))
                    or any(saved_tree.get(key) != active[key] for key in (
                        "tree_version", "class_id", "ascendancy_id", "secondary_ascendancy_id"))
                    or any(saved["passive_points"][key] != points[key] for key in (
                        "primary_ascendancy", "secondary_ascendancy"))
                    or saved["tree_sets"][:index] != summary["tree_sets"][:index]
                    or saved["tree_sets"][index + 1:] != summary["tree_sets"][index + 1:]
                    or set(args.get("keep_nodes", [])) - full_nodes):
                raise BuildError("invalid_candidate_layout",
                                 "Candidate layouts must preserve the build and requested nodes outside passive changes.")
            score = measure(result["assessment"], saved["passive_points"]["regular"])
            candidate_jewels = tuple(sorted((row["node_id"], row["item_id"])
                                            for row in saved_tree["jewel_sockets"] if row["item_id"]))
            candidate_nodes = full_nodes - set(result["passive_search"]["generated"])
            entry = (score, candidate_nodes, candidate_jewels, candidate)
            best = min(best, entry, key=rank)
            layout_results.append({"handle": handle, **score})
        count = len(layout_results)
    rounds = args.get("rounds", default_rounds)
    beam_width = args.get("beam_width", default_width)
    requested_workers = args.get("workers", "auto")
    workers, cpu_count = resolve_workers(requested_workers)
    worker_history = []

    # Supplied ordinary jewels and complete layouts are candidate seeds in the
    # same budget, rather than a separate search strategy.
    for node in sorted(original):
        if count >= budget or not pool:
            break
        if tree.nodes[node]["type"] != "socket" or node in fixed_sockets:
            continue
        for item in sorted(pool):
            if count >= budget:
                break
            jewels = tuple(sorted((*((n, i) for n, i in placements if n != node), (node, item))))
            entry = score_candidate((original, jewels))
            count += 1
            if entry is None:
                rejected += 1
            else:
                best = min(best, entry, key=rank)
    rng = random.Random(args.get("seed", 0))
    probe_metrics = sorted({metric, "ManaCost", "ManaUnreserved", *minimums, *strict})
    probe = (request_engine(baseline.native_xml, checkout, "node_refund_previews", runner=runner,
                            scenario=scenario, probe={"nodes": sorted(original - protected),
                            "metric": metric, "metrics": probe_metrics,
                            "include_full_dps": "FullDPS" in probe_metrics})
             if count < budget else {"nodes": []})
    refund_scores = {}
    for row in probe["nodes"]:
        penalty = 0.0
        if row.get(metric) is not None and baseline_score["value"]:
            change = (baseline_score["value"] - row[metric]) / abs(baseline_score["value"])
            penalty += max(0.0, -change if args.get("order") == "lowest" else change)
        for thresholds in (minimums, strict):
            for name, floor in thresholds.items():
                if name in row and row[name] < floor:
                    penalty += 2 + (floor - row[name]) / max(1, abs(floor))
        if args.get("require_mana_for_skill") and row.get("ManaUnreserved") is not None and row.get("ManaCost") is not None:
            if row["ManaUnreserved"] < row["ManaCost"]:
                penalty += 3
        refund_scores[row["node_id"]] = penalty
    adaptive_coverage = {"target_batch": 0, "generation_attempts": 0, "generated": 0,
                         "rounds_completed": 0, "node_refund_previews": len(refund_scores), "mastery_refund_proposals": 0,
                         "valid_evaluations": 0, "feasible_evaluations": 0}
    sampled_best = None
    generated_seen = set()
    local_budget = budget - count
    per_round = (local_budget + rounds - 1) // rounds
    for round_index in range(rounds):
        left = budget - count
        if left <= 0:
            break
        requested = min(per_round, left)
        adaptive_coverage["target_batch"] = requested
        candidates = []
        parents = [entry for entry in [best] + sorted(beam, key=rank)
                   if entry[2] == placements and entry[3].summary["tree_sets"][index]["override_node_ids"] == active["override_node_ids"]]
        if not parents:
            parents = [initial]
        if tuning.unique_parents:
            parents = unique_parents(parents, index)
        # Allocate each parent's share before PoB scores the batch.
        parents = parents[:max(1, min(len(parents), beam_width))]
        for parent in parents:
            _, parent_nodes, parent_jewels, parent_doc = parent
            current = tuple((row["node_id"], row["effect_id"]) for row in
                            parent_doc.summary["tree_sets"][index]["masteries"])
            requested_for_parent = min(requested, len(candidates) + max(1, requested // len(parents)))
            adaptive_coverage["target_batch"] = requested_for_parent
            adaptive_candidates(tree, spec, parent_nodes, current,
                                protected | {node for node, _ in parent_jewels}, blocked, detached, generated,
                                overrides, limit, regular - len(original), rng, candidates, generated_seen,
                                adaptive_coverage, metric, refund_scores, tuning)
            if len(candidates) >= requested:
                break
        if len(candidates) < requested:
            _, parent_nodes, parent_jewels, parent_doc = parents[0]
            current = tuple((row["node_id"], row["effect_id"]) for row in
                            parent_doc.summary["tree_sets"][index]["masteries"])
            adaptive_coverage["target_batch"] = requested
            adaptive_candidates(tree, spec, parent_nodes, current,
                                protected | {node for node, _ in parent_jewels}, blocked, detached, generated,
                                overrides, limit, regular - len(original), rng, candidates, generated_seen,
                                adaptive_coverage, metric, refund_scores, tuning)
        batch = [(nodes, placements, masters) for nodes, masters in candidates[:requested]]
        baseline_mastery_nodes = {row["node_id"] for row in active["masteries"]}
        adaptive_coverage["mastery_refund_proposals"] += sum(
            bool(baseline_mastery_nodes - {node for node, _ in masters}) for _, _, masters in batch)
        if not batch:
            break
        entries = evaluate_batch(score_candidate, batch, min(len(batch), workers))
        count += len(batch)
        rejected += sum(entry is None for entry in entries)
        usable = [entry for entry in entries if entry is not None]
        adaptive_coverage["valid_evaluations"] += len(usable)
        adaptive_coverage["feasible_evaluations"] += sum(entry[0]["feasible"] for entry in usable)
        if usable:
            sampled_best = min(([sampled_best] if sampled_best is not None else []) + usable, key=rank)
            best = min([best, *usable], key=rank)
            # Keep the incumbent and retain diversity by node set.
            ranked = sorted([best, *usable, *beam], key=rank)
            unique = {}
            for entry in ranked:
                tree_spec = entry[3].summary["tree_sets"][index]
                identity = (entry[1], tuple((m["node_id"], m["effect_id"]) for m in tree_spec["masteries"]))
                unique.setdefault(identity, entry)
            beam = list(unique.values())[:beam_width]
        worker_history.append(min(len(batch), workers))
        adaptive_coverage["rounds_completed"] += 1
    adaptive_coverage.pop("target_batch")
    score, nodes, jewels, winner = best
    changed = winner.native_xml != baseline.native_xml
    if score["feasible"] and changed:
        reopened, assessment = assess_baseline(winner.native_xml, checkout, scenario, runner=runner,
                                               passive_search=True)
        if (reopened.summary != winner.summary or
                measure(assessment["assessment"], reopened.summary["passive_points"]["regular"]) != score):
            raise BuildError("round_trip_failed", "PoB changed the winning allocations or score on re-import.")
    winning_tree = winner.summary["tree_sets"][index]
    winner_nodes = set(winning_tree["allocated_node_ids"])
    return {"status": ("improved" if changed else "baseline_best") if score["feasible"] else "no_feasible_candidate",
            "metric": metric, "scenario": baseline_evaluation["scenario"], "baseline": baseline_score,
            "best": score, "evaluations": count, "rejected": rejected, "max_points": limit,
            "candidate_layouts": layout_results,
            "best_sampled": sampled_best[0] if sampled_best is not None else None,
            "search": {"strategy": "adaptive", "preset": preset, "workers": requested_workers,
                       "seed": args.get("seed", 0), "max_evaluations": budget,
                       "rounds": rounds, "beam_width": beam_width, "workers_per_round": worker_history,
                       "coverage": adaptive_coverage},
            "added_nodes": sorted(winner_nodes - (original | generated)),
            "removed_nodes": sorted((original | generated) - winner_nodes),
            "masteries_before": active["masteries"], "masteries_after": winning_tree["masteries"],
            "points_freed": regular - score["regular_points"],
            "jewels": [{"node_id": node, "item_id": item} for node, item in jewels],
            "coverage_gaps": ["Sampled graph search; it does not prove a global optimum.",
                              "Existing jewel placements and transformed nodes remain fixed; new sockets are not sampled.",
                              "Ascendancy changes and alternative choice nodes are not sampled.",
                              "Mana affordability covers one use only when requested; sustained mana is not proven.",
                              "Candidate acquisition and prices are unevaluated."]}, (
                winner if changed else document) if score["feasible"] else None

