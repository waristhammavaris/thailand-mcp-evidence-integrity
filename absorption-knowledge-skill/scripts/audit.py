"""Read-only catalog audit. Pattern strings are data, never executable code."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path, PurePath
from typing import Any


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate JSON keys rather than silently losing information."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    """Reject non-standard JSON constants (NaN and Infinity)."""
    raise ValueError("Non-finite JSON constant")


def load(path: Path) -> tuple[dict[str, Any], str]:
    """Read source bytes once, hash and decode strict JSON."""
    raw = path.read_bytes()
    data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)
    if not isinstance(data, dict) or not isinstance(data.get('patterns'), dict):
        raise ValueError('Expected root object with patterns object')
    return data, hashlib.sha256(raw).hexdigest()


def aware_time(value: Any) -> datetime:
    """Parse an ISO timestamp with explicit UTC offset."""
    if not isinstance(value, str):
        raise ValueError('Timestamp must be a string')
    result = datetime.fromisoformat(value)
    if result.utcoffset() is None:
        raise ValueError('Timestamp must have an offset')
    return result


def strict_equal(value: Any, expected: Any) -> bool:
    """Compare JSON values without treating booleans as integers."""
    if type(value) is not type(expected):
        return False
    if isinstance(expected, dict):
        return value.keys() == expected.keys() and all(
            strict_equal(value[k], expected[k]) for k in expected
        )
    return value == expected


def analyze(data: dict[str, Any]) -> dict[str, Any]:
    """Recompute aggregate metadata and validate catalog invariants."""
    categories: Counter = Counter()
    extensions: Counter = Counter()
    lengths: Counter = Counter()
    sources: set[str] = set()
    errors: Counter = Counter()
    occurrences = 0
    rows = data['patterns']
    try:
        aware_time(data.get('generated_at'))
    except (ValueError, TypeError, OverflowError):
        errors['generated_at'] += 1
    fields = {'pattern', 'category', 'source_file', 'first_seen', 'last_seen', 'count', 'file_hash'}
    for key, row in rows.items():
        if not isinstance(row, dict) or not fields.issubset(row):
            errors['record_schema'] += 1
            continue
        if key != row['pattern']:
            errors['pattern_key_mismatch'] += 1
        category, source, count, digest = (row[k] for k in ('category', 'source_file', 'count', 'file_hash'))
        if isinstance(category, str) and category:
            categories[category] += 1
        else:
            errors['category'] += 1
        if isinstance(source, str) and source:
            sources.add(source)
            extensions[PurePath(source).suffix.lower() or '(none)'] += 1
        else:
            errors['source_file'] += 1
        if type(count) is int and count > 0:
            occurrences += count
        else:
            errors['count'] += 1
        if isinstance(digest, str) and re.fullmatch(r'[0-9a-fA-F]{16}', digest):
            lengths[str(len(digest))] += 1
        else:
            errors['source_hash_format'] += 1
        try:
            first = datetime.fromisoformat(row['first_seen'])
            last = datetime.fromisoformat(row['last_seen'])
            if first.utcoffset() is None or last.utcoffset() is None or first > last:
                raise ValueError
        except (ValueError, TypeError, OverflowError):
            errors['timestamp_order_or_format'] += 1
    stats = data.get('statistics')
    if not isinstance(stats, dict):
        errors['statistics_schema'] += 1
    else:
        for key, expected in [('total_patterns', len(rows)), ('total_occurrences', occurrences), ('categories', dict(categories)), ('sealed', data.get('sealed')), ('seal_timestamp', data.get('seal_time'))]:
            if key not in stats or not strict_equal(stats[key], expected):
                errors['statistics_' + key] += 1
    if type(data.get('sealed')) is not bool or (data.get('sealed') is False and data.get('seal_time') is not None):
        errors['seal_metadata'] += 1
    if data.get('sealed') is True:
        try:
            aware_time(data.get('seal_time'))
        except (ValueError, TypeError, OverflowError):
            errors['seal_metadata'] += 1
    return {'status': 'FAIL' if errors else 'PASS', 'scope': 'catalog internal consistency only', 'version': data.get('version'), 'patterns': len(rows), 'occurrences': occurrences, 'categories': dict(categories), 'source_names': len(sources), 'extensions': dict(extensions), 'source_hash_lengths': dict(lengths), 'seal': {'claimed_sealed': data.get('sealed'), 'cryptographically_verified': False}, 'errors': dict(errors), 'source_implementations_verified': False}


def compare(before: dict[str, Any], after: dict[str, Any]) -> dict[str, int]:
    """Count added, removed and changed catalog records without merging."""
    a, b = before['patterns'], after['patterns']
    common = a.keys() & b.keys()
    changed = sum(a[k] != b[k] for k in common)
    return {'added': len(b.keys()-a.keys()), 'removed': len(a.keys()-b.keys()), 'changed': changed, 'unchanged': len(common)-changed}


def main() -> int:
    """Print deterministic JSON to stdout; never mutate the source."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog', type=Path)
    parser.add_argument('--compare', type=Path)
    args = parser.parse_args()
    try:
        data, digest = load(args.catalog)
        result = analyze(data)
        result['catalog_sha256'] = digest
        if args.compare:
            other, other_hash = load(args.compare)
            other_audit = analyze(other)
            result['comparison'] = {'sha256': other_hash, 'status': other_audit['status'], 'records': compare(data, other)}
            if other_audit['status'] != 'PASS':
                result['status'] = 'FAIL'
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if result['status'] == 'PASS' else 1
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({'status': 'ERROR', 'error_type': type(exc).__name__}), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
