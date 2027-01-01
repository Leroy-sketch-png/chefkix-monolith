"""Seal the completed demo acceptance receipts and public evidence manifest."""
import csv
import datetime
import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/ingredient-policy-acceptance-20270101'


def read(name):
    return json.loads((OUT / name).read_text(encoding='utf-8-sig'))


def main():
    live = read('live-acceptance.json')
    ui = read('live-ui-acceptance.json')
    assert live['pairsChecked'] == 145 and live['ingredientNamesChecked'] == 236
    assert live['scanCandidatesAccepted'] + live['scanCandidatesBlocked'] + live['scanCandidatesWithheld'] == 145
    assert live['failures'] == [] and live['allergyProfilePreserved']
    assert len(ui['scan']) == 4 and all(row.get('passed') for row in ui['scan'])
    assert ui['cook']['passed'] and ui['cook']['progressPreserved']
    assert ui['cook']['policyDecision'] == 'allow_bounded'
    assert any('bobsredmill.com' in source['url'] for source in ui['cook']['sourceLinks'])
    assert ui['pageErrors'] == []
    assert not ui['cook']['mobileHorizontalOverflow']
    assert not ui['scan'][0]['mobileHorizontalOverflow']
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name('build-policy-acceptance-report.py'))], check=True)
    first_receipt = OUT/'deployment-first-policy.json'
    if not first_receipt.exists():
        first_receipt.write_bytes((OUT/'deployment-final.json').read_bytes())
    verified = read('verification.json')
    final_deployment = {
        'finalVerifiedAtUtc': verified['completedAtUtc'], 'services':verified['runtime'],
        'appUrl':'http://localhost:3300', 'databaseBackfill':False,
        'infrastructureConfigurationChanged':False,
        'history':['deployment-first-policy.json','deployment-selected-context-frontend.json',
                   'deployment-ai-flax-correction.json','deployment-context-frontend.json'],
    }
    (OUT/'deployment-final.json').write_text(json.dumps(final_deployment,indent=2)+'\n',encoding='utf-8')
    for name, expected in [('doi-chieu-145-cap.csv',145), ('doi-chieu-79-seed.csv',79), ('doi-chieu-236-ten.csv',236)]:
        with (OUT/name).open(encoding='utf-8-sig',newline='') as source:
            assert len(list(csv.DictReader(source))) == expected
    for report in ['README.md','DOAN_DUA_VAO_BAO_CAO.md','QUY_TRINH_PHAT_LAI_624.md']:
        text = (OUT/report).read_text(encoding='utf-8')
        for target in re.findall(r'\]\(([^)]+)\)', text):
            if not target.startswith(('http://','https://','#')):
                assert (OUT/target).exists(), (report,target)
    manifest = {
        'completedAtUtc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'scope': 'Current app ingredient-source and guidance implementation acceptance; historical 624 raw replay pending user file.',
        'artifacts': [{'path': file.name, 'bytes':file.stat().st_size,
                       'sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
                      for file in sorted(OUT.iterdir()) if file.is_file() and file.name!='manifest.json'],
    }
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Acceptance finalized: all row exports, source links, runtime checks, four photos and Cook Now verified.')


if __name__ == '__main__':
    main()
