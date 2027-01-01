"""Export reviewed MEMBER source changes using temporary Git indexes only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def git(root, *args, env=None):
    return subprocess.check_output(['git', '-C', str(root), *args], env=env)


def included(repo, path):
    if repo == 'monolith':
        return path.endswith('.java') and path.startswith(('application/src/', 'culinary/src/', 'identity/src/', 'tools/'))
    if repo == 'fe':
        return path in ('messages/en.json', 'messages/vi.json',
            'src/lib/single-ingredient-scan.ts', 'src/components/recipe/SubstitutionButton.tsx',
            'src/components/cooking/CookingSubstitutionButton.tsx',
            'src/components/recipe/CompoundExplanation.tsx',
            'src/components/cooking/__tests__/cooking-substitution-feedback.test.tsx',
            'src/components/recipe/__tests__/compound-evidence.test.tsx') or path.startswith(('src/components/scan/', 'src/app/api/ingredient-detection/',
            'src/app/api/v1/knowledge/product/', 'src/features/graph-explorer/', 'src/lib/types/', 'src/lib/__tests__/local-preview',
            'scripts/local-preview', 'scripts/member-t10', 'playwright.e2e',
            'tests/e2e/graph-explorer', 'tests/e2e/member-photo'))
    return path == 'tests/test_pantry_graph_preflight_route.py'


def export(repo, root, destination, expected_count):
    tracked = git(root, 'diff', '--name-only', '-z', 'HEAD').decode().split('\0')
    untracked = git(root, 'ls-files', '--others', '--exclude-standard', '-z').decode().split('\0')
    paths = sorted(p for p in set(tracked + untracked) if p and included(repo, p))
    if len(paths) != expected_count:
        raise ValueError(f'{repo}: source set changed, review before export ({len(paths)})')
    base = git(root, 'rev-parse', 'HEAD').decode().strip()
    with tempfile.TemporaryDirectory(prefix='member-review-index-') as temp:
        env = {**os.environ, 'GIT_INDEX_FILE': str(Path(temp) / 'index')}
        git(root, 'read-tree', 'HEAD', env=env)
        git(root, 'add', '--', *paths, env=env)
        expected_tree = git(root, 'write-tree', env=env).decode().strip()
        patch = git(root, 'diff', '--cached', '--binary', '--full-index', '--no-ext-diff', 'HEAD', env=env)
        patch_path = destination / (repo + '.patch')
        patch_path.write_bytes(patch)
        verify = {**os.environ, 'GIT_INDEX_FILE': str(Path(temp) / 'verify-index')}
        git(root, 'read-tree', base, env=verify)
        git(root, 'apply', '--cached', '--check', str(patch_path), env=verify)
        git(root, 'apply', '--cached', str(patch_path), env=verify)
        if git(root, 'write-tree', env=verify).decode().strip() != expected_tree:
            raise ValueError(repo + ': tree mismatch')
    return {'base': base, 'tree': expected_tree, 'paths': paths,
            'patchSha256': hashlib.sha256(patch).hexdigest(), 'verifiedOnTemporaryIndex': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--downloads', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    repos = [('monolith', 'chefkix-monolith', 23), ('fe', 'chefkix-fe', 37), ('ai-tests', 'chefkix-ai-service', 1)]
    manifest = {key: export(key, args.downloads / folder, args.output.resolve(), count) for key, folder, count in repos}
    (args.output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
