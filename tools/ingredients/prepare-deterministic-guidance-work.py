"""Preserve the currently running demo and dirty source before guidance changes."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/deterministic-guidance-audit-20270101'
PRIVATE = ROOT / '.local-demo-20261231/private/deterministic-guidance-audit-20270101'

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    inventory = []
    for prefix in ['', '.local-demo-20261231/']:
        for repo, directories in {
            'chefkix-ai-service': ['src', 'tests'],
            'chefkix-monolith': ['culinary/src/main/java/com/chefkix/culinary/features/knowledge',
                                 'culinary/src/test/java/com/chefkix/culinary/features/knowledge'],
            'chefkix-fe': ['src/components/cooking', 'src/components/recipe', 'src/components/scan',
                           'src/lib/cooking', 'src/features/graph-explorer/data', 'public/data'],
        }.items():
            for directory in directories:
                base = ROOT / (prefix + repo) / directory
                if not base.exists(): continue
                for source in base.rglob('*'):
                    if not source.is_file() or '__pycache__' in source.parts: continue
                    relative = source.relative_to(ROOT)
                    backup = PRIVATE / 'before' / relative
                    if not backup.exists():
                        backup.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(source, backup)
                    inventory.append({'path': relative.as_posix(), 'sha256': hashlib.sha256(backup.read_bytes()).hexdigest()})
    manifest = OUT / 'source-before.json'
    if not manifest.exists(): manifest.write_text(json.dumps(inventory, indent=2) + '\n', encoding='utf-8')
    services = json.loads(subprocess.check_output(['docker', 'inspect', *[
        f'chefkix-local-latest-{n}' for n in ['ai-service', 'chefkix', 'frontend']]]))
    path = OUT / 'deployment-before.json'
    if not path.exists():
        path.write_text(json.dumps([{'name': c['Name'], 'imageId': c['Image'], 'tag': c['Config']['Image']}
                                    for c in services], indent=2) + '\n', encoding='utf-8')
    print(f'Preserved {len(inventory)} source files and the three current demo image references.')

if __name__ == '__main__': main()
