"""Recompute publication totals from case-level experiment outputs (stdlib only)."""
import argparse
import collections
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXPECTED = {'Dataset inventory': 143, 'Completed comparisons': 38,
            'Four-arm comparisons': 24, 'Combination better': 0,
            'Combination equal': 22, 'Combination worse': 2}


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def compute(root):
    base = root / 'experiments/multifamily_behavioral_v1'
    completed, outcomes = set(), {}

    def record(family, name, relations):
        key = f'{family}/{name}'
        if key in outcomes:
            raise ValueError(f'Duplicate four-arm case: {key}')
        if not relations:
            raise ValueError(f'Missing comparison evidence: {key}')
        # Comparison with the strongest single component: a gain over only
        # one component does not establish combination superiority.
        outcomes[key] = ('worse' if any(x < 0 for x in relations) else
                         'better' if all(x > 0 for x in relations) else 'equal')
        completed.add(key)

    for family, folder, status, field in [
        ('access_control', 'access_control_comparison_v1', 'executed_repeated', 'overall_relation'),
        ('arithmetic', 'arithmetic_comparison_v1', 'complete', 'relation'),
        ('denial_of_service', 'dos_comparison_v1', 'executed_twice', 'full_requested_completion_relation')]:
        stage = base / folder
        comparison = rows(stage / ('combination_comparisons.csv' if family == 'denial_of_service' else 'comparisons.csv'))
        for item in rows(stage / 'file_summary.csv'):
            if item.get('status', item.get('comparison_status')) != status:
                continue
            completed.add(f"{family}/{item['file']}")
            evidence = [x for x in comparison if x['file'] == item['file']]
            if not evidence:
                factorial = (item.get('track') == 'factorial' or
                             (family == 'arithmetic' and item.get('status') == 'complete'))
                if factorial:
                    raise ValueError(f'Missing four-arm evidence: {item["file"]}')
                continue  # single repair or alternative workflow, outside four-arm denominator
            arms = {x['comparison'] for x in evidence}
            if arms != {'V3_vs_V1', 'V3_vs_V2'}:
                raise ValueError(f'Incomplete comparator arms: {item["file"]}')
            ranks = {'tie': 0, 'improvement': 1, 'worsening': -1}
            # A case improves over a component only if at least one observation
            # improves and none regress; otherwise regressions take precedence.
            relations = []
            for arm in sorted(arms):
                values = [ranks[x[field]] for x in evidence if x['comparison'] == arm]
                relations.append(-1 if min(values) < 0 else max(values))
            record(family, item['file'], relations)

    labels = {'additional observed protection': 1, 'equal observed protection': 0,
              'worse observed protection': -1, 'reduced observed protection': -1}
    for folder, family in [('behavioral_transferability_v1', 'unchecked_calls'),
                           ('reentrancy_behavioral_v1', 'reentrancy')]:
        groups = collections.defaultdict(list)
        for item in rows(root / 'experiments' / folder / 'comparison/comparison.csv'):
            groups[item['contract_id']].append(item)
        for name, evidence in groups.items():
            if {x['comparison'] for x in evidence} != {'V3 vs V1', 'V3 vs V2'}:
                raise ValueError(f'Incomplete comparison: {name}')
            record(family, name, [labels[x['classification']] for x in evidence])
    pilot = json.loads((root / 'experiments/behavioral_pilot_v1/comparison/comparison.json').read_text())
    if {x['comparison'] for x in pilot['comparisons']} != {'V3 vs V1', 'V3 vs V2'}:
        raise ValueError('Incomplete UC01 comparison')
    record('unchecked_calls', 'UC01', [labels[x['classification']] for x in pilot['comparisons']])

    dao = root / 'next_experiments/all_contracts_v1/simple_dao_v1'
    runs = [json.loads((dao / f'behavioral_results_r{i}.json').read_text())['cases'] for i in (1, 2)]
    if runs[0] != runs[1]:
        raise ValueError('SimpleDAO repetitions disagree')
    # Derive protection from payout, rather than trusting summary.json flags.
    scores = {v: int(int(x['nested']['attackerReceived']) <= 10**18) for v, x in runs[0].items()}
    if set(scores) != {'V0', 'V1', 'V2', 'V3'}:
        raise ValueError('SimpleDAO arms missing')
    record('reentrancy', 'simple_dao.sol', [scores['V3'] - scores[v] for v in ('V1', 'V2')])
    counts = collections.Counter(outcomes.values())
    inventory = list((root / 'dataset').rglob('*.sol'))
    metrics = dict(zip(EXPECTED, [len(inventory), len(completed), len(outcomes),
                                 counts['better'], counts['equal'], counts['worse']]))
    return metrics, outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT, help='Repository or isolated fresh-run copy')
    parser.add_argument('--json', type=Path, help='Write computed metrics and per-case classifications')
    args = parser.parse_args()
    try:
        metrics, cases = compute(args.root)
        for name, value in metrics.items():
            print(f'{name + ":":26} {value}')
        mismatches = {k: {'actual': v, 'expected': EXPECTED[k]} for k, v in metrics.items() if v != EXPECTED[k]}
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps({'metrics': metrics, 'cases': cases, 'mismatches': mismatches}, indent=2) + '\n')
        if mismatches:
            print('FAIL: publication totals differ:', mismatches)
            return 1
        print('PASS: computed case-level totals match publication. This is not a fresh execution audit.')
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f'FAIL: incomplete or invalid evidence: {exc}')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
