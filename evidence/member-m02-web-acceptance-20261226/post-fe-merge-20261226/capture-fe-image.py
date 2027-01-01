"""Read the merged FE workflow and registry manifest. Does not deploy anything."""
from datetime import datetime, timezone
from pathlib import Path
import json
import os
import re
import subprocess
import urllib.request

SHA = '1d1c71f48731a6bd654388298c9992a4c39cbed4'
RUN = '51914526502'
TAG = 'ghcr.io/leroy-sketch-png/chefkix-fe:' + SHA
env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='never')
raw = subprocess.run(['git', 'credential', 'fill'], input='protocol=https\nhost=github.com\n\n',
                     text=True, capture_output=True, env=env, check=True).stdout
token = dict(line.split('=', 1) for line in raw.splitlines() if '=' in line).get('password')
if not token:
    raise SystemExit('GitHub credential unavailable')


def get(path):
    request = urllib.request.Request('https://api.github.com/repos/Leroy-sketch-png/chefkix-fe' + path,
        headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'ChefKix-M02-handoff'})
    with urllib.request.urlopen(request, timeout=45) as response:
        return json.load(response)


pr = get('/pulls/104')
run = get('/actions/runs/' + RUN)
if not pr['merged'] or pr['merge_commit_sha'] != SHA or run['head_sha'] != SHA:
    raise SystemExit('Merge and workflow do not match the pinned SHA')
if run['status'] != 'completed' or run['conclusion'] != 'success':
    raise SystemExit('Workflow has not completed successfully')
manifest = subprocess.check_output(['docker', 'buildx', 'imagetools', 'inspect', TAG], text=True, timeout=120)
match = re.search(r'^Digest:\s*(sha256:[a-f0-9]{64})\s*$', manifest, re.MULTILINE)
if not match:
    raise SystemExit('Registry did not return an index digest')
receipt = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'mergeSha': SHA,
           'workflow': run['html_url'], 'workflowConclusion': run['conclusion'], 'imageTag': TAG,
           'indexDigest': match.group(1), 'linuxAmd64Present': 'Platform:    linux/amd64' in manifest,
           'scope': 'Registry tag and workflow verified. This does not attest the running deployment.'}
Path(__file__).with_name('fe-image-receipt-20261226.json').write_text(
    json.dumps(receipt, indent=2) + '\n', encoding='utf8')
print(json.dumps(receipt))
