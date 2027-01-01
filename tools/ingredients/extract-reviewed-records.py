"""Extract selected USDA products from the pinned bulk archive, with source hashes."""
import hashlib
import json
import pathlib
import re
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/source-reliability-20261231'
ARCHIVE = ROOT / 'output/source-review-79-20261231/FoodData_Central_branded_food_json_2026-10-29.zip'
EXPECTED = '149e0bce3477e90953d90b65b1af69b16407bfadc86926a9f4e16ba7dc227f4e'
IDS = {
    2664193,2638637,2412517,2606604,2673988,2476717,2603033,2390188,
    2636514,2680656,2422263,2553098,2486564,1862715,2670128,
    362372,2673188,2642498,2622845,2437190,2605226,2608915,384829,
}


def main():
    digest = hashlib.sha256()
    with ARCHIVE.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    if digest.hexdigest() != EXPECTED:
        raise ValueError('Branded source archive changed')
    selected = {}
    member_hash = hashlib.sha256()
    pattern = re.compile(rb'"fdcId"\s*:\s*(' + b'|'.join(str(x).encode() for x in sorted(IDS)) + rb')(?=[,}])')
    with zipfile.ZipFile(ARCHIVE) as archive:
        member = next(n for n in archive.namelist() if n.endswith('.json'))
        with archive.open(member) as stream:
            for line in stream:
                member_hash.update(line)
                if not pattern.search(line):
                    continue
                row = json.loads(line.strip().rstrip(b','))
                if row['fdcId'] not in IDS:
                    continue
                if row['fdcId'] in selected:
                    raise ValueError('Duplicate FDC source ID')
                selected[row['fdcId']] = row
    if set(selected) != IDS:
        raise ValueError('Missing selected source records ' + str(IDS - set(selected)))
    OUT.mkdir(parents=True, exist_ok=True)
    result = {'sourceArchiveSha256': EXPECTED, 'memberSha256': member_hash.hexdigest(),
              'records': [selected[id] for id in sorted(selected)]}
    (OUT / 'reviewed-branded-source-records.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Extracted and source-bound', len(selected), 'original records', flush=True)


if __name__ == '__main__':
    main()
