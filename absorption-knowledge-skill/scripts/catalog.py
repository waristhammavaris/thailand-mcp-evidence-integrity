"""Run the local v2 knowledge catalog with optional bounded evidence retrieval."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from audit import analyze, load
from knowledge import full_profile, retrieve, version_report, inspect_python


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalog', type=Path)
    parser.add_argument('--query')
    parser.add_argument('--limit', type=int, default=10)
    parser.add_argument('--compare', type=Path)
    parser.add_argument('--python-source', type=Path,
                        help='Optional authorized local Python source; AST only')
    args = parser.parse_args()
    try:
        data, digest = load(args.catalog)
        audit = analyze(data)
        audit['catalog_sha256'] = digest
        result = {'audit': audit, 'skill_version': '2.0.0',
                  'source_required': ['C23', 'C24', 'C25']}
        if audit['status'] != 'PASS':
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 1
        result['profile'] = full_profile(data['patterns'])
        if args.query is not None:
            result['retrieval'] = retrieve(data['patterns'], args.query, args.limit)
        if args.python_source:
            with args.python_source.open(encoding='utf-8') as stream:
                result['python_ast'] = inspect_python(stream.read(1_000_001))
        if args.compare:
            other, other_digest = load(args.compare)
            other_audit = analyze(other)
            result['comparison_audit'] = other_audit
            if other_audit['status'] != 'PASS':
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return 1
            result['version_comparison'] = version_report(data, other, digest, other_digest)
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError) as exc:
        print(json.dumps({'status': 'ERROR', 'error_type': type(exc).__name__}), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
