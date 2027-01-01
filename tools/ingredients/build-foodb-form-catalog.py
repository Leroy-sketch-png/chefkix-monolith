"""Build source-bound, form-specific positive chemical evidence."""
import collections
import argparse
import decimal
import hashlib
import json
import pathlib
import re
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
MONO = ROOT / 'chefkix-monolith'
FE = ROOT / 'chefkix-fe'
ARCHIVE = MONO / 'evidence/member-foodb-source-20261114/foodb_2020_04_07_json.zip'
CONTENT_SHA = 'd0b9b151d54ec5491b53a1b2166d2a3e2d93c111953c82e828778a8c496968ed'
ARCHIVE_SHA = '3a37305b2a46d7fbd41969bdc5c3f9233bd837cde7c6f46e34316d08879a999c'


def key(row):
    return (int(row['foodId']), row['originalName'], row['part'], row['preparation'])


def classify_amount(row):
    text = ' '.join(str(row.get(k) or '') for k in ['orig_content','orig_unit_expression'])
    if re.search(r'<|not\s+detected|\btraces?\b|\bn\.?\s?d\.?\b|\bbelow\b', text, re.I):
        return 'censoredRows'
    try:
        value = decimal.Decimal(str(row.get('standard_content')))
    except decimal.InvalidOperation:
        return 'missingAmountRows'
    if not value.is_finite():
        return 'missingAmountRows'
    if value < 0:
        return 'negativeAmountRows'
    return 'positiveRows' if value > 0 else 'zeroAmountRows'


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    authored = json.loads(pathlib.Path(__file__).with_name('source-rules.json').read_text(encoding='utf-8'))
    groups = {}
    for rule in authored['foodbForms']:
        k = key(rule)
        if k in groups:
            groups[k]['ingredients'].append(rule['ingredient'])
            continue
        digest = hashlib.sha256(json.dumps(k, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
        groups[k] = {'formId': 'FDF-' + digest[:16], 'parentFoodId': str(rule['foodId']),
                     'originalName': rule['originalName'], 'part': rule['part'], 'preparation': rule['preparation'],
                     'ingredients': [rule['ingredient']], 'quality': collections.Counter(), 'links': {}}
    with ARCHIVE.open('rb') as stream:
        archive_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
    if archive_hash != ARCHIVE_SHA:
        raise ValueError('FooDB source archive changed')
    with zipfile.ZipFile(ARCHIVE) as archive:
        food_member = next(n for n in archive.namelist() if n.endswith('/Food.json'))
        food_bytes = archive.read(food_member)
        foods = {r['id']: r for line in food_bytes.splitlines() if line.strip() for r in [json.loads(line)]}
        names = {}
        with archive.open(next(n for n in archive.namelist() if n.endswith('/Compound.json'))) as stream:
            for line in stream:
                if not line.strip():
                    continue
                row = json.loads(line)
                if row['id'] in names:
                    raise ValueError('Duplicate source Compound ID')
                names[row['id']] = row['name']
        content_hash = hashlib.sha256()
        selected_foods = {k[0] for k in groups}
        total = 0
        member = next(n for n in archive.namelist() if n.endswith('/Content.json'))
        with archive.open(member) as stream:
            for line in stream:
                content_hash.update(line)
                if not line.strip():
                    continue
                row = json.loads(line)
                total += 1
                if total % 1000000 == 0:
                    print('Scanned', total, 'Content rows', flush=True)
                if row.get('food_id') not in selected_foods or row.get('source_type') != 'Compound':
                    continue
                k = (row['food_id'], row.get('orig_food_common_name'), row.get('orig_food_part'), row.get('preparation_type'))
                target = groups.get(k)
                if target is None:
                    continue
                quality = target['quality']
                quality['compoundRows'] += 1
                state = classify_amount(row)
                quality[state] += 1
                if row.get('export') not in (1, True, '1', 'true') or not foods[row['food_id']]['export_to_foodb']:
                    quality['excludedByExportRows'] += 1
                    continue
                if state != 'positiveRows':
                    continue
                compound_id = row.get('source_id')
                if isinstance(compound_id, bool) or not isinstance(compound_id, int) or compound_id <= 0:
                    quality['invalidCompoundIdRows'] += 1
                    continue
                if compound_id not in names:
                    quality['unknownCompoundIdRows'] += 1
                    continue
                quality['positiveExportRows'] += 1
                link = target['links'].setdefault(compound_id, {'positiveRowSupport': 0, 'sourceRowSamples': []})
                link['positiveRowSupport'] += 1
                if len(link['sourceRowSamples']) < 3:
                    link['sourceRowSamples'].append(row['id'])
        if content_hash.hexdigest() != CONTENT_SHA:
            raise ValueError('FooDB Content source changed')
    forms = []
    for group in groups.values():
        parent = foods[int(group['parentFoodId'])]
        group['parentFoodName'] = parent['name']
        group['parentFoodExport'] = parent['export_to_foodb']
        links = group.pop('links')
        if not group['quality']['compoundRows']:
            raise ValueError('Authored form has no source rows ' + group['formId'])
        group['status'] = 'available' if links else (
            'excluded_by_export_policy' if group['quality']['excludedByExportRows'] == group['quality']['compoundRows']
            else 'no_verified_positive_evidence')
        group['compounds'] = [{'id': 'foodb:1.0:compound-id:' + str(id), 'name': names[id], **links[id]}
                              for id in sorted(links)]
        forms.append(group)
    packet = {
        'schema': 'chefkix.foodb-form-evidence.v1', 'sourceRelease': 'FooDB 1.0 JSON 2020-04-07',
        'archiveSha256': ARCHIVE_SHA, 'contentSha256': CONTENT_SHA,
        'selectionRulesSha256': hashlib.sha256(json.dumps(authored['foodbForms'], sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest(),
        'selection': 'Exact Food ID, original name, part and preparation. Export flags enabled. Positive finite standard_content only. Censored, zero, negative and missing values excluded.',
        'forms': sorted(forms, key=lambda f: f['formId']),
    }
    payload = (json.dumps(packet, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    digest = hashlib.sha256(payload).hexdigest()
    resource = MONO / 'culinary/src/main/resources/knowledge'
    descriptor = {k: v for k, v in packet.items() if k != 'forms'}
    descriptor['catalogSha256'] = digest
    descriptor['forms'] = [{k: v for k, v in form.items() if k != 'compounds'} for form in packet['forms']]
    outputs = {
        resource / 'foodb-form-evidence-v1.json': payload,
        resource / 'foodb-form-evidence-v1.sha256': (digest + '\n').encode('ascii'),
        FE / 'src/features/graph-explorer/data/foodbFormReferences.json':
            (json.dumps(descriptor, ensure_ascii=False, indent=2) + '\n').encode('utf-8'),
    }
    for path, content in outputs.items():
        if args.check:
            if not path.exists() or path.read_bytes() != content:
                raise ValueError('Generated form catalog differs ' + str(path))
        else:
            temporary = path.with_name(path.name + '.tmp')
            temporary.write_bytes(content)
            temporary.replace(path)
    print(json.dumps({'checked': args.check, 'formGroups': len(forms), 'availableGroups': sum(f['status'] == 'available' for f in forms),
                      'formCompoundLinks': sum(len(f['compounds']) for f in forms),
                      'contentRowsScanned': total, 'catalogSha256': digest}), flush=True)


if __name__ == '__main__':
    main()
