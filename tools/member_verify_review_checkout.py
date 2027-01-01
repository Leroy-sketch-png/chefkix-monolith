"""Verify the MEMBER patch files and selected checkout paths against pinned trees."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--downloads', type=Path, required=True)
    parser.add_argument('--scratch', type=Path, required=True)
    parser.add_argument('--bundle', type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads((args.bundle / 'manifest.json').read_text(encoding='utf8'))
    for key, folder in [('monolith', 'chefkix-monolith'), ('fe', 'chefkix-fe'), ('ai-tests', 'chefkix-ai-service')]:
        entry = manifest[key]
        patch = args.bundle / (key + '.patch')
        if hashlib.sha256(patch.read_bytes()).hexdigest() != entry['patchSha256']:
            raise SystemExit(f'{key}: patch hash mismatch')
        source, checkout = args.downloads / folder, args.scratch / folder
        if git(checkout, 'rev-parse', 'HEAD').decode().strip() != entry['base']:
            raise SystemExit(f'{key}: base mismatch')
        for path in entry['paths']:
            expected = git(source, 'ls-tree', entry['tree'], '--', path).decode().split()
            actual = git(checkout, 'ls-files', '--stage', '--', path).decode().split()
            if len(expected) < 3 or len(actual) < 3 or (expected[0], expected[2]) != (actual[0], actual[1]):
                raise SystemExit(f'{key}: index mismatch for {path}')
        subprocess.run(['git', '-C', str(checkout), 'diff', '--quiet', '--', *entry['paths']], check=True)
        print(f"{key}: SHA-256, base and {len(entry['paths'])} indexed/working paths verified")
