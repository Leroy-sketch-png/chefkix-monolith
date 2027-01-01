"""Prepare isolated, source-only clones for checking the MEMBER patch bundle."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def source_path(repo, p):
    lower = p.lower()
    if any(word in lower for word in ('fdc', 'foundation-food', '.env')):
        return False
    if any(word in lower for word in ('secret', 'credential')) and not p.endswith(('.java', '.py', '.ts', '.tsx')):
        return False
    if repo == 'monolith':
        return (p in ('pom.xml', 'lombok.config', 'tools/MemberFixtureForward.java') or p.endswith('/pom.xml')
                or ('/src/' in p and (p.endswith('.java') or '/src/main/resources/' in p
                                      or '/src/test/resources/' in p))) and not p.startswith('evidence/')
    if repo == 'fe':
        if p in ('public/data/benchmark_results.json', 'public/data/ablation_results.json',
                 'public/data/allergen_benchmark.json'):
            return True
        return (p.startswith(('src/', 'messages/', 'scripts/')) and p.endswith(('.ts', '.tsx', '.js', '.cjs', '.mjs', '.json', '.css'))
                or p.startswith('tests/') and p.endswith(('.ts', '.tsx', '.js', '.mjs'))
                or p.startswith('public/') and not p.startswith('public/data/')
                or '/' not in p and (p in ('package.json', 'package-lock.json')
                                     or p == '.gitignore'
                                     or p.startswith(('tsconfig', 'next.config', 'postcss.config', 'tailwind.config',
                                                      'jest.config', 'jest.setup', 'playwright'))))
    return (p.startswith(('src/', 'tests/', 'tools/')) and p.endswith('.py')) or p in (
        'pyproject.toml', 'pytest.ini', 'data/blocked_terms.json', 'tests/fixtures/c3_paired_roles_v1.json')


def run(args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--downloads', type=Path, required=True)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--scratch-parent', type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.bundle / 'manifest.json').read_text(encoding='utf8'))
    scratch = Path(tempfile.mkdtemp(prefix='chefkix-member-review-', dir=args.scratch_parent))
    for key, folder in [('monolith', 'chefkix-monolith'), ('fe', 'chefkix-fe'), ('ai-tests', 'chefkix-ai-service')]:
        source, dest = args.downloads / folder, scratch / folder
        patch = (args.bundle / (key + '.patch')).resolve()
        assert hashlib.sha256(patch.read_bytes()).hexdigest() == manifest[key]['patchSha256']
        run(['git', 'clone', '--quiet', '--shared', '--no-checkout', str(source), str(dest)])
        base = subprocess.check_output(['git', '-C', str(dest), 'rev-parse', 'HEAD']).decode().strip()
        assert base == manifest[key]['base'], (key, base)
        names = subprocess.check_output(['git', '-C', str(dest), 'ls-tree', '-rz', '--name-only', 'HEAD']).decode('utf8').split('\0')
        selected = [p for p in names if p and source_path(key, p)]
        run(['git', '-C', str(dest), 'checkout', '--pathspec-from-file=-', '--pathspec-file-nul', 'HEAD'],
            input=('\0'.join(selected) + '\0').encode('utf8'))
        run(['git', '-C', str(dest), 'apply', '--index', '--check', str(patch)])
        run(['git', '-C', str(dest), 'apply', '--index', str(patch)])
        print(key, 'source files', len(selected), 'patch applied', flush=True)
    print('SCRATCH=' + str(scratch), flush=True)
