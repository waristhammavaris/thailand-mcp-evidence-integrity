"""Read-only aggregate diagnostics; never evaluate stored pattern text."""
import ast
import copy
import hashlib
import re
from typing import Any
from collections import Counter, defaultdict
from pathlib import PurePath

def profile(rows: dict) -> dict:
    """Group recorded metadata without assigning source authenticity."""
    cross = defaultdict(Counter)
    source_hashes = defaultdict(set)
    hash_sources = defaultdict(set)
    outside = Counter()
    frequency = Counter()
    types = Counter()
    for row in rows.values():
        source, category, count, digest = (row[k] for k in ('source_file','category','count','file_hash'))
        ext = PurePath(source).suffix.lower()
        cross[ext][category] += 1
        source_hashes[source].add(digest)
        hash_sources[digest].add(source)
        if category.startswith('python_') and ext != '.py':
            outside['python'] += 1
        if category.startswith('js_') and ext not in {'.js','.ts'}:
            outside['js'] += 1
        frequency[count] += 1
        if category.endswith(('_function','_class','_async')):
            types['declarations'] += 1
        elif category in {'code_comment','markdown_header'}:
            types['documentation_labels'] += 1
        else:
            types['other'] += 1
    return {'cross_tab':{k:dict(v) for k,v in cross.items()}, 'category_outside_native_extension':dict(outside), 'frequency':{'singletons':frequency[1],'repeated':sum(v for k,v in frequency.items() if k>1),'max_recorded_count':max(frequency,default=0)}, 'source_hash_groups':{'names_with_multiple_hash_labels':sum(len(v)>1 for v in source_hashes.values()),'hash_labels_with_multiple_names':sum(len(v)>1 for v in hash_sources.values()),'distinct_hash_labels':len(hash_sources)},'record_types':{k:types[k] for k in ('declarations','documentation_labels','other')}}



def search(rows: dict, query: str, limit: int = 20) -> list[dict]:
    """Find literal case-insensitive matches; stable order, bounded output."""
    if not query.strip() or not 1 <= limit <= 100:
        raise ValueError('Nonblank query and limit 1..100 required')
    needle = query.casefold()
    matches = []
    for key, row in rows.items():
        if needle in key.casefold():
            matches.append(dict(row))
    return sorted(matches, key=lambda r: (-r['count'], r['pattern']))[:limit]


def normalized_label(value: str) -> str:
    """Whitespace-only normalization for candidate grouping, not code equivalence."""
    return ' '.join(value.split())


def lexical_groups(rows: dict) -> dict:
    """Count distinct raw strings with matching whitespace-normalized labels."""
    counts = Counter(normalized_label(key) for key in rows)
    return {'groups': sum(n > 1 for n in counts.values()),
            'records_in_groups': sum(n for n in counts.values() if n > 1),
            'method': 'whitespace-only candidate grouping; no merge'}


def inspect_python(source: str) -> dict:
    """Parse explicitly supplied Python text without imports or execution."""
    if len(source) > 1_000_000:
        raise ValueError('Python input exceeds 1 million characters')
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError) as exc:
        return {'status': 'SYNTAX_ERROR', 'error_type': type(exc).__name__}
    nodes = list(ast.walk(tree))
    return {'status': 'PARSED',
            'functions': sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in nodes),
            'classes': sum(isinstance(n, ast.ClassDef) for n in nodes),
            'async_functions': sum(isinstance(n, ast.AsyncFunctionDef) for n in nodes),
            'import_statements': sum(isinstance(n, (ast.Import, ast.ImportFrom)) for n in nodes),
            'executed': False}


def language_hint(source: str) -> str:
    """Return a filename extension hint, not a verified language."""
    return {'.py': 'Python', '.rs': 'Rust', '.js': 'JavaScript', '.ts': 'TypeScript',
            '.tsx': 'TypeScript', '.jsx': 'JavaScript', '.md': 'Markdown',
            '.json': 'JSON', '.yaml': 'YAML', '.yml': 'YAML', '.java': 'Java',
            '.go': 'Go', '.c': 'C', '.cpp': 'C++', '.sh': 'Shell',
            '.bat': 'Batch', '.ps1': 'PowerShell', '.html': 'HTML', '.css': 'CSS'}.get(
                PurePath(source).suffix.lower(), 'Unclassified')


def retrieve(rows: dict, query: str, limit: int = 10) -> dict:
    """Return bounded evidence records with original metadata; no generated answer."""
    return {'method': 'literal catalog retrieval', 'matches': search(rows, query, limit),
            'source_implementations_verified': False}


def discover(rows: dict) -> dict:
    """Count candidate engineering topics in declaration labels only."""
    topics = {'testing': r'\btest\b|\btest_', 'validation': r'validat|\bcheck',
              'serialization': r'serializ|\bjson\b|\bjson_',
              'documentation': r'document|\bdoc_', 'versioning': r'version|revision',
              'data_processing': r'\bprocess|transform|aggregate'}
    compiled = {name: re.compile(expr, re.I) for name, expr in topics.items()}
    counts = dict.fromkeys(topics, 0)
    for key, row in rows.items():
        if row['category'].endswith(('_function', '_class', '_async')):
            for name, expr in compiled.items():
                counts[name] += bool(expr.search(key))
    return counts


class CatalogIndex:
    """In-memory exact-key snapshot; incremental record replacement, not persistence."""

    def __init__(self, rows: dict) -> None:
        self._rows = copy.deepcopy(rows)

    def lookup(self, key: str) -> dict | None:
        return copy.deepcopy(self._rows.get(key))

    def update(self, rows: dict) -> dict:
        old, new = self._rows.keys(), rows.keys()
        removed, added = old - new, new - old
        changed = {k for k in old & new if self._rows[k] != rows[k]}
        for key in removed:
            del self._rows[key]
        for key in added | changed:
            self._rows[key] = copy.deepcopy(rows[key])
        return {'added': len(added), 'removed': len(removed), 'changed': len(changed)}


def conflict_summary(rows: dict) -> dict:
    """Flag category disagreements within lexical groups, not logical contradictions."""
    categories = defaultdict(set)
    for key, row in rows.items():
        categories[normalized_label(key)].add(row['category'])
    return {'lexical_groups_with_multiple_categories': sum(len(v) > 1 for v in categories.values()),
            'method': 'metadata disagreement only'}


def version_report(before: dict, after: dict, before_hash: str, after_hash: str) -> dict:
    """Describe two versions without overwriting either one."""
    from audit import compare
    return {'before': {'version': before['version'], 'sha256': before_hash},
            'after': {'version': after['version'], 'sha256': after_hash},
            'records': compare(before, after), 'merged': False}


def full_profile(rows: dict) -> dict:
    """Combine non-executing aggregate capabilities on a validated catalog."""
    result = profile(rows)
    result['lexical_groups'] = lexical_groups(rows)
    result['language_hints'] = dict(Counter(language_hint(row['source_file']) for row in rows.values()))
    result['candidate_topics'] = discover(rows)
    result['metadata_conflicts'] = conflict_summary(rows)
    return result
