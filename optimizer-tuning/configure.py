from pathlib import Path
p = Path(__file__).parent / 'setup/tools/pob_passive_optimizer.py'
s = p.read_text()
s = s.replace('from concurrent.futures import ThreadPoolExecutor', 'from concurrent.futures import ThreadPoolExecutor\nfrom dataclasses import dataclass')
at = '\ndef automatic_workers(cpu_count):'
new = '''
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
        for name in ("refund_heuristic_weight", "refund_preview_weight", "refund_noise"):
            value = getattr(self, name)
            if type(value) not in (int, float) or not isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative")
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

'''
s = s.replace(at, '\n' + new + at)
edits = {
    'objective, refund_scores):': 'objective, refund_scores, tuning=DEFAULT_TUNING):',
    'nearby_paths(tree, base_nodes, blocked, detached, 5)': 'nearby_paths(tree, base_nodes, blocked, detached, tuning.local_radius)',
    'if local and rng.random() < 0.7:': 'if local and rng.random() < tuning.local_probability:',
    'if rng.random() < 0.7 else rng.choice(local)': 'if rng.random() < tuning.weighted_local_probability else rng.choice(local)',
    'if rng.random() < 0.45:': 'if rng.random() < tuning.mastery_probability:',
    'desired += rng.randrange(0, 3)': 'desired += rng.randrange(0, tuning.extra_refunds + 1)',
    'return penalty + refund_scores.get(node, 0) * 10 + rng.random() * 5':
        'return (penalty * tuning.refund_heuristic_weight\n                            + refund_scores.get(node, 0) * tuning.refund_preview_weight\n                            + rng.random() * tuning.refund_noise)',
    'rank_paths=False, layouts=()):': 'rank_paths=False, layouts=(), tuning=DEFAULT_TUNING):',
    'adaptive_coverage, metric, refund_scores)': 'adaptive_coverage, metric, refund_scores, tuning)',
    '        # Allocate each parent\'s share before PoB scores the batch.':
        '        if tuning.unique_parents:\n            parents = unique_parents(parents, index)\n        # Allocate each parent\'s share before PoB scores the batch.',
}
for before, after in edits.items():
    assert before in s, before
    s = s.replace(before, after)
p.write_text(s, encoding='utf8')
