"""Check the selected source handoff for scope, integrity and common secret patterns.

This is a bounded automated review. It cannot establish publication rights or
detect every secret. Findings never include matched values or patch contents.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

from member_export_review_patch import included

PATTERNS = {
    'private_key': r'-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----',
    'github_token': r'\b(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}',
    'google_key': r'\bAIza[0-9A-Za-z_-]{35}\b',
    'aws_key': r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
    'jwt': r'\beyJ[A-Za-z0-9_-]{12,}\.eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\b',
    'url_credentials': r'https?://[^\s/:@]+:[^\s/@]+@',
    'openai_key': r'\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}',
}
DENIED = ('fdc', 'foundation-food', 'private-input', '.env', 'credential', 'secret')
EXTENSIONS = {'.java', '.py', '.ts', '.tsx', '.cjs', '.mjs', '.json'}


def permitted_path(repo, name):
    path = PurePosixPath(name)
    return (not path.is_absolute() and '..' not in path.parts and '\\' not in name
            and path.suffix in EXTENSIONS and not any(s in name.lower() for s in DENIED)
            and included(repo, name))


def scan_patch_lines(patch):
    findings = []
    for index, line in enumerate(patch.splitlines(), 1):
        # Context and removed lines are also distributed in a patch.
        for rule, pattern in PATTERNS.items():
            if re.search(pattern, line):
                findings.append({'patchLine': index, 'rule': rule})
    return findings


def audit(bundle):
    manifest = json.loads((bundle / 'manifest.json').read_text(encoding='utf8'))
    result = {}
    for repo in ('monolith', 'fe', 'ai-tests'):
        entry = manifest[repo]
        patch = bundle / (repo + '.patch')
        raw = patch.read_bytes()
        stat = subprocess.check_output(['git', 'apply', '--numstat', '-z', str(patch.resolve())])
        names = [row.split(b'\t', 2)[2].decode('utf8') for row in stat.split(b'\0') if row]
        result[repo] = {
            'pathCount': len(names),
            'hashMatches': hashlib.sha256(raw).hexdigest() == entry['patchSha256'],
            'scopeMatches': len(names) == len(set(names)) and set(names) == set(entry['paths']),
            'disallowedPathCount': sum(not permitted_path(repo, name) for name in names),
            'binaryPatch': b'GIT binary patch' in raw or b'Binary files ' in raw,
            'findings': scan_patch_lines(raw.decode('utf8')),
        }
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.bundle)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    passed = all(r['hashMatches'] and r['scopeMatches'] and not r['disallowedPathCount']
                 and not r['binaryPatch'] and not r['findings'] for r in result.values())
    print('Scope and pattern checks:', 'PASS' if passed else 'REVIEW REQUIRED')
    raise SystemExit(0 if passed else 1)
