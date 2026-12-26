"""Read static-file hashes from the pinned published image in an isolated container."""
from datetime import datetime, timezone
from pathlib import Path
import json
import subprocess

IMAGE = ('ghcr.io/leroy-sketch-png/chefkix-fe@sha256:'
         '37ce7c16c2aef857d8361ee7baee4f11c29d0d7173c574033c05f7d66c042c00')
JS = r'''
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const root = '/app/.next/static', files = {};
function walk(dir) {
  for (const name of fs.readdirSync(dir)) {
    const full = path.join(dir, name), st = fs.lstatSync(full);
    if (st.isDirectory()) walk(full);
    else if (st.isFile() && name.endsWith('.js')) {
      const key = '/_next/static/' + path.relative(root, full).split(path.sep).join('/');
      files[key] = crypto.createHash('sha256').update(fs.readFileSync(full)).digest('hex');
    }
  }
}
walk(root);
process.stdout.write(JSON.stringify(files));
'''
command = ['docker', 'run', '--rm', '-i', '--platform', 'linux/amd64', '--network', 'none',
           '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges',
           '--entrypoint', 'node', IMAGE, '-']
result = subprocess.run(command, input=JS, capture_output=True, text=True, encoding='utf8', timeout=900)
if result.returncode:
    raise SystemExit('Isolated image inspection failed')
files = json.loads(result.stdout)
if not files:
    raise SystemExit('No JavaScript assets found in the image')
receipt = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'image': IMAGE, 'files': files}
out = Path(__file__).with_name('fe-image-static-manifest-20261226.json')
out.write_text(json.dumps(receipt, separators=(',', ':')) + '\n', encoding='utf8')
print(json.dumps({'image': IMAGE, 'javascriptFiles': len(files)}))
