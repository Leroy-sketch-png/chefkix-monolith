import collections
import hashlib
import json
from pathlib import Path
import zipfile

import argparse
parser=argparse.ArgumentParser(description='Compare all selected USDA Foundation rows against the pinned source')
parser.add_argument('--workspace',type=Path,required=True,help='Directory containing chefkix-fe and chefkix-monolith')
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
ROOT=args.workspace.resolve()
OUT=args.output.resolve()
OUT.mkdir(parents=True,exist_ok=True)
FE=ROOT/'chefkix-fe'
SOURCE=ROOT/'chefkix-monolith/vincent/artifacts/USDA'
index=json.loads((FE/'src/features/graph-explorer/data/usdaFoundationIndex.json').read_bytes())
labels=json.loads((FE/'src/features/graph-explorer/data/usdaFoundationLabels.json').read_bytes())
source_path=next(SOURCE.glob('*.json'))
archive_path=next(SOURCE.glob('*.zip'))
source_bytes=source_path.read_bytes()
source=json.loads(source_bytes)['FoundationFoods']
source_ids=collections.defaultdict(list)
for row in source:
    source_ids[row['fdcId']].append(row)
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
checks={
 'source_json_pin_matches':digest(source_path)==index['source']['jsonSha256'],
 'source_archive_pin_matches':digest(archive_path)==index['source']['archiveSha256'],
 'source_id_unique':len(source_ids)==len(source),
 'food_count_matches':len(index['foods'])==len(source)==index['source']['foodCount'],
}
with zipfile.ZipFile(archive_path) as archive:
    members=[n for n in archive.namelist() if n.endswith('.json')]
    checks['archive_contains_exact_json']=any(archive.read(n)==source_bytes for n in members)
differences=[]
stats=collections.Counter()
loq_fields=collections.Counter()
samples=[]
for food in index['foods']:
    matches=source_ids[food['fdcId']]
    if len(matches)!=1:
        differences.append({'fdcId':food['fdcId'],'field':'source_identity'});continue
    raw=matches[0]
    if food['description']!=raw['description'] or food['basis']!='100 g':
        differences.append({'fdcId':food['fdcId'],'field':'description_or_basis'})
    nutrient_sources=collections.defaultdict(list)
    for row in raw['foodNutrients']:
        nutrient_sources[str(row['nutrient']['id'])].append(row)
        for field in row:
            if 'loq' in field.lower() or 'quantif' in field.lower():
                loq_fields[field]+=1
    for key,nutrient in food['nutrients'].items():
        rows=nutrient_sources.get(key,[])
        if len(rows)!=1:
            differences.append({'fdcId':food['fdcId'],'nutrientId':key,'field':'unique_nutrient_row','matches':len(rows)});continue
        row=rows[0]
        expected={'foodNutrientId':row['id'],'nutrientId':row['nutrient']['id'],
            'name':row['nutrient']['name'],'unitName':row['nutrient']['unitName'],
            **{field:row.get(field) for field in ['amount','dataPoints','min','max','median','limitOfQuantification']},
            'derivation':(row.get('foodNutrientDerivation')or{}).get('description')}
        for field,value in expected.items():
            stats['fields_checked']+=1
            if nutrient.get(field)!=value:
                differences.append({'fdcId':food['fdcId'],'nutrientId':key,'field':field,
                    'expected':value,'actual':nutrient.get(field)})
        stats['nutrient_rows']+=1
        if nutrient['amount'] is None:stats['missing_amount']+=1
        elif nutrient['amount']==0:stats['reported_zero']+=1
        if nutrient['limitOfQuantification'] is not None:stats['loq_present']+=1
    expected_ids={key for key in nutrient_sources if int(key) in index['source']['nutrientIds']}
    if set(food['nutrients'])!=expected_ids:
        differences.append({'fdcId':food['fdcId'],'field':'nutrient_inventory'})
    if food['description'] in ['Garlic, raw','Cream, heavy','Oil, coconut','Oil, olive, extra virgin']:
        samples.append({'fdcId':food['fdcId'],'description':food['description'],'nutrients':food['nutrients']})
checks['label_inventory_matches']=sorted((f['fdcId'],f['description']) for f in labels)==sorted((f['fdcId'],f['description'])for f in index['foods'])
checks['all_selected_nutrient_fields_match']=not differences
result={'scope':'All committed USDA Foundation index rows compared to pinned source JSON and archive; read-only audit authorized by current request',
 'checks':checks,'source_records':len(source),'indexed_records':len(index['foods']),
 'all_source_nutrient_rows':sum(len(f['foodNutrients'])for f in source),
 'all_source_nutrient_ids':len({r['nutrient']['id']for f in source for r in f['foodNutrients']}),
 'selected_nutrient_ids':index['source']['nutrientIds'],
 'stats':dict(stats),'source_loq_fields':dict(loq_fields),'differences':differences,
 'ui_reference_samples':samples}
(OUT/'usda-source-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='ui_reference_samples'},indent=2))

raise SystemExit(0 if all(checks.values()) and not differences else 1)
