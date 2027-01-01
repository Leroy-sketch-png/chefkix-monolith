from pathlib import Path
import json,hashlib,copy,collections,csv
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((OUT/p).read_text(encoding='utf-8'))
def save(p,v):(OUT/p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
before,after=read('before2/db.json'),read('after2/db.json')
a,b=before['databases'],after['databases']
changed=[f'{db}.{col}' for db in set(a)|set(b) for col in set(a.get(db,{}))|set(b.get(db,{})) if a.get(db,{}).get(col)!=b.get(db,{}).get(col)]
api_a,api_b=read('before2/api.json'),read('after2/api.json')
api_equal={k:api_a[k]==api_b[k] for k in api_a}
negative=copy.deepcopy(b);first_db=next(iter(negative));first_col=next(iter(negative[first_db]));negative[first_db][first_col]['count']+=1
assert negative!=a,'Comparator failed changed-copy control'
product=read('explorer/product-butter.json')['body']['data']['provenance']
disk=read('hashes/member-foodb-native-output-20261111.json')['files']
ui=(OUT/'web/explorer-source.txt').read_text(encoding='utf-8')
hash_checks={field:product[field]==disk[file] and product[field] in ui for field,file in [('manifestSha256','manifest.json'),('nodesSha256','nodes.jsonl'),('edgesSha256','edges.jsonl')]}
research=read('explorer/snapshot.json')['body']['artifactIntegrity'];research_disk=read('hashes/graph_eval_v4_clean.json')['files']['manifest.json']
assert research['expectedSha256']==research['observedSha256']==research_disk
assert all(hash_checks.values()) and not changed and all(api_equal.values())
for name in ['graph_eval_v4_clean','member-foodb-native-output-20261111']:
    record=read(f'hashes/{name}.json')
    # Independently verify source files after the browser read window too.
    folders={'graph_eval_v4_clean':Path('C:/Users/Windows/Downloads/member-t395-graph-evidence-addon-20261208/graph_eval_v4_clean'),'member-foodb-native-output-20261111':Path('C:/Users/Windows/Downloads/chefkix-monolith/evidence/member-foodb-native-output-20261111')}
    final={str(p.relative_to(folders[name])):hashlib.sha256(p.read_bytes()).hexdigest() for p in folders[name].rglob('*') if p.is_file()}
    assert final==record['files']
    save(f'hashes/{name}-after.json',{'files':final,'unchanged':True})
rows=read('allergy/review89.json')
for row in rows['rows']:
    refs={24:['https://www.foodallergy.org/living-food-allergy/food-allergy-essentials/common-allergens/soy'],52:['https://www.foodallergy.org/living-food-allergy/food-allergy-essentials/common-allergens/milk'],61:['https://www.beyondceliac.org/gluten-free-diet/is-it-gluten-free/seitan/'],76:['https://data.food.gov.uk/codes/alerts/def/allergen/_mustard%3A2']}
    if row['index'] in refs:row['reviewSourceUrls']=refs[row['index']];row['reviewAction']='Resolve exact ingredient identity and inspect actual label; do not interpret AI free-from claim as clearance.'
save('allergy/review89.json',rows)
checks=read('t06/http.json')
assert len(checks['cases'])==2 and all(r['http']==200 and r['response']['data']['disposition']=='abstain' for r in checks['cases'])
summary={'scope':'Local localhost:3300; no deployment to Tailscale; current image identities in runtime/images.json',
 'T03':{'status':'PASS_LOCAL_PRODUCT_EXPLORER','hashChecks':hash_checks,'researchApiHashMatched':True,'researchUi':'Local research panel refused/rendered error; no research UI closure claimed.'},
 'T06':{'status':'PASS_CURRENT_IMAGE_ISOLATED_HTTP','casesPassed':2,'candidatesReturned':0,'productionSettingsChanged':False,'scope':checks['scope']},
 'T09':{'status':'PASS_LOCAL_READ_WINDOW','collections':sum(len(v) for v in a.values()),'changedCollections':changed,'apiIdentical':api_equal,'graphFilesUnchanged':True,'startUtc':before['atUtc'],'endUtc':after['atUtc'],'negativeControl':'Changed an in-memory copy only; detected; no database write performed.'},
 'T08':{'status':'INTENTIONAL_PRODUCT_POLICY_CHANGE_GATE_OPEN','reviewed':89,'currentDecisions':rows['counts'],'reviewCategories':rows['reviewCategories'],'notASafetyClearance':True},
 'regression':{'scan':'Real banana image through YOLO on web; score 0.78; one detection; apple graph option and profile assessment displayed.','cookNow':'Ghee blocked for Milk; coconut oil source amount 0.509 cup for 115 g butter; AI disabled; no selection saved; returned to pre-test step 3.','consoleErrors':'No error/warning returned in Scan and Cook Now tabs.'}}
save('SUMMARY.json',summary)
print(json.dumps(summary,ensure_ascii=False,indent=2))
