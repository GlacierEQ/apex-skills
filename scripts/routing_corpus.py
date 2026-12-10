"""Validate APEX's authored Skill-Reach query set without external dependencies."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from collections import Counter


def skill_names(root: Path) -> set[str]:
    return {p.parent.name for p in root.glob('*/SKILL.md') if p.is_file()}


def validate_row(row: dict, names: set[str]) -> None:
    kind, expected = row.get('kind'), row.get('expected_skill')
    neutral = row.get('acceptable_skills', [])
    if kind not in {'implicit', 'contextual', 'out_of_scope'}:
        raise ValueError(f"Invalid query kind: {kind}")
    if (kind == 'out_of_scope') != (expected is None):
        raise ValueError('Out-of-scope queries must have a null expected_skill')
    if expected is not None and expected not in names:
        raise ValueError(f'Unknown target: {expected}')
    if not isinstance(neutral, list) or set(neutral) - names or expected in neutral:
        raise ValueError('Invalid neutral helper labels')
    if len(neutral) != len(set(neutral)):
        raise ValueError('Duplicate neutral helper')
    if not isinstance(row.get('query_id'), str) or not row['query_id'].strip():
        raise ValueError('Empty query id')
    if not isinstance(row.get('text'), str) or not row['text'].strip():
        raise ValueError('Empty query text')
    if expected is not None:
        label = r'(?<![\w-])(?:' + re.escape(expected) + '|' + re.escape(expected.replace('-', ' ')) + r')(?![\w-])'
        if re.search(label, row['text'], re.IGNORECASE):
            raise ValueError(f"Ground-truth label leaked into query: {row['query_id']}")


def validate(data: dict, names: set[str]) -> dict[str, int]:
    if data.get('catalog_id') != 'all' or not names:
        raise ValueError('Require a nonempty full-catalog evaluation')
    rows = data['queries']
    ids, texts, coverage = set(), set(), Counter()
    negative = 0
    for row in rows:
        validate_row(row, names)
        query_id, query_text = row['query_id'], ' '.join(row['text'].casefold().split())
        if query_id in ids or query_text in texts:
            raise ValueError(f'Duplicate query: {query_id}')
        ids.add(query_id)
        texts.add(query_text)
        if row['expected_skill'] is None:
            negative += 1
        else:
            coverage[row['expected_skill']] += 1
    if negative == 0 or any(coverage[name] < 2 for name in names):
        raise ValueError('Require two positive queries per skill plus a negative control')
    return dict(sorted(coverage.items()))


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skills', type=Path, default=root/'skills')
    parser.add_argument('--queries', type=Path, default=root/'tests'/'fixtures'/'skill-routing-queries.json')
    args = parser.parse_args()
    try:
        data = json.loads(args.queries.read_text(encoding='utf-8'))
        coverage = validate(data, skill_names(args.skills))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f'FAIL: {exc}\n')
    print(f'PASS: {len(coverage)} skills, {sum(coverage.values())} positive queries, {len(data["queries"])-sum(coverage.values())} negative controls')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
