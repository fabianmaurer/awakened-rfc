from pathlib import Path
from types import SimpleNamespace
from time import perf_counter
import hashlib, json, sys
import tools.pob_mcp as mcp
import tools.pob_passive_optimizer as optimizer
from tools.pob_build import DEFAULT_CHECKOUT
from tools.pob_edit import DEFAULT_DB

OUT = Path(__file__).resolve().parent
SUITE = Path(r'C:\Code\poe-build-helper\generated\passive-search-comparison')
source = (OUT / 'baseline.py').read_text(encoding='utf8')
tuned = source.replace(
    'return penalty + refund_scores.get(node, 0) * 10 + rng.random() * 5',
    'return penalty * 0.1 + refund_scores.get(node, 0) * 10 + rng.random() * 0.5')
tuned = tuned.replace(
    '        # Allocate each parent\'s share before PoB scores the batch.',
    '''        unique_parents = {}
        for entry in parents:
            parent_spec = entry[3].summary["tree_sets"][index]
            identity = (entry[1], tuple(sorted((m["node_id"], m["effect_id"])
                                             for m in parent_spec["masteries"])))
            unique_parents.setdefault(identity, entry)
        parents = list(unique_parents.values())
        # Allocate each parent's share before PoB scores the batch.''')
assert tuned != source and 'unique_parents = {}' in tuned
(OUT / 'tuned.py').write_text(tuned, encoding='utf8')
dedup = tuned.replace(
    'return penalty * 0.1 + refund_scores.get(node, 0) * 10 + rng.random() * 0.5',
    'return penalty + refund_scores.get(node, 0) * 10 + rng.random() * 5')
(OUT / 'dedup.py').write_text(dedup, encoding='utf8')

def record(row):
    with (OUT / 'results.jsonl').open('a', encoding='utf8') as f:
        f.write(json.dumps(row) + '\n')
    print(json.dumps(row), flush=True)

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
for i, name in enumerate(('infernal', 'agony-luminary', 'charged-dash-juggernaut', 'corrupting-fever-elementalist')):
    t = mcp.BuildTools(SimpleNamespace(pob=DEFAULT_CHECKOUT, db=DEFAULT_DB, prices=None,
        import_dir=SUITE, export_dir=OUT, desktop=None))
    try:
        path = (Path(r'C:\Users\maure\Documents\Codex\2026-11-19\creat\outputs\Infernal Blow Chieftain - No AoE Support.txt')
                if name == 'infernal' else SUITE / (name + '.txt'))
        h = t.call('import_build', {'build': path.read_text().strip()})['handle']
        if name == 'infernal':
            constraints = dict(require_mana_for_skill=True,
                strict_minimum_metrics={'FullDPS': 5000000, 'PhysicalMaximumHitTaken': 15000, 'TotalEHP': 70000},
                minimum_metrics={'AreaOfEffectIncreased': 80})
        else:
            setup = next(json.loads(line) for line in (SUITE / 'public-results.jsonl').read_text().splitlines()
                         if json.loads(line).get('build') == name and json.loads(line).get('stage') == 'baseline')
            constraints = dict(require_mana_for_skill=setup['require_mana_for_skill'],
                minimum_metrics=setup['floors'], scenario={'inputs': {'enemyIsBoss': 'Pinnacle'}})
        # Alternate order to avoid consistently giving one variant a warmer machine.
        variants = [('baseline', source), ('tuned', tuned)]
        if len(sys.argv) > 2:
            all_variants = {'baseline': source, 'tuned': tuned, 'dedup': dedup}
            variants = [(v, all_variants[v]) for v in sys.argv[2].split(',')]
        if (i + seed) % 2: variants.reverse()
        for variant, code in variants:
            exec(compile(code, str(OUT / (variant + '.py')), 'exec'), optimizer.__dict__)
            mcp.optimize_passives = optimizer.optimize_passives
            start = perf_counter()
            try:
                r = t.call('optimize_passives', dict(handle=h, metric='TotalEHP', preset='deep',
                    seed=seed, max_evaluations=48, **constraints))
                row = dict(build=name, variant=variant, seed=seed, seconds=round(perf_counter()-start, 3),
                    status=r['status'], best=r['best'], baseline=r['baseline'], evaluations=r['evaluations'],
                    rejected=r['rejected'], coverage=r['search']['coverage'],
                    added_nodes=r['added_nodes'], removed_nodes=r['removed_nodes'],
                    source_sha256=hashlib.sha256(code.encode()).hexdigest())
                if r.get('candidate_handle'):
                    t.call('export_build', {'handle': r['candidate_handle'],
                        'file': f'{name}-{variant}-{seed}.txt'})
                record(row)
            except Exception as e:
                record(dict(build=name, variant=variant, seed=seed, seconds=round(perf_counter()-start,3), error=str(e)))
    finally:
        t.close()
