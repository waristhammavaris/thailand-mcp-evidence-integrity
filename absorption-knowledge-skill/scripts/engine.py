"""Offline, read-only CLI for validated catalog analysis and explicit Python AST review."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from audit import analyze, load
from knowledge import CatalogIndex, full_profile, inspect_python, retrieve, version_report


def main() -> int:
    """Validate inputs before analysis; do not execute any catalog content."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode', required=True)
    for name in ('profile', 'search', 'compare', 'index-delta'):
        command = sub.add_parser(name)
        command.add_argument('catalog', type=Path)
        if name == 'search':
            command.add_argument('query')
            command.add_argument('--limit', type=int, default=10)
        if name in ('compare', 'index-delta'):
            command.add_argument('other', type=Path)
    command = sub.add_parser('python-ast')
    command.add_argument('source', type=Path)
    args = parser.parse_args()
    try:
        if args.mode == 'python-ast':
            if args.source.stat().st_size > 4_000_000:
                raise ValueError('Python source too large')
            result = inspect_python(args.source.read_text(encoding='utf-8'))
            print(json.dumps(result, indent=2))
            return 0 if result['status'] == 'PARSED' else 1
        data, digest = load(args.catalog)
        audit = analyze(data)
        if audit['status'] != 'PASS':
            print(json.dumps(audit, indent=2))
            return 1
        result = {'catalog_sha256': digest, 'catalog_audit': audit}
        if args.mode == 'profile':
            result['profile'] = full_profile(data['patterns'])
        elif args.mode == 'search':
            result['retrieval'] = retrieve(data['patterns'], args.query, args.limit)
        else:
            other, other_hash = load(args.other)
            other_audit = analyze(other)
            if other_audit['status'] != 'PASS':
                print(json.dumps(other_audit, indent=2))
                return 1
            result['version_report'] = version_report(data, other, digest, other_hash)
            if args.mode == 'index-delta':
                index = CatalogIndex(data['patterns'])
                result['index_delta'] = index.update(other['patterns'])
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        print(json.dumps({'status': 'ERROR', 'error_type': type(exc).__name__}), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
