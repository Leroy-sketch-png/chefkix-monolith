"""Read-only local gate receipts. Never persist login credentials/tokens or DB rows."""
from pathlib import Path
import sys,json,subprocess,hashlib,urllib.request,urllib.error,datetime,importlib.util
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:3300'
def save(name,value):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def run(args,input=None):return subprocess.check_output(args,input=input,text=True,encoding='utf-8')
def request(path,payload=None,token=''):
    headers={'Content-Type':'application/json'}
    if token:headers['Authorization']='Bearer '+token
    req=urllib.request.Request(BASE+path,data=None if payload is None else json.dumps(payload).encode(),headers=headers)
    try:
        with urllib.request.urlopen(req,timeout=90) as r:return {'http':r.status,'body':json.load(r)}
    except urllib.error.HTTPError as e:
        try:body=json.load(e)
        except ValueError:body={'nonJson':True}
        return {'http':e.code,'body':body}
def login():
    cache=ROOT/'.local-demo-20261231/private/gate-acceptance-20270101/token'
    if cache.exists():return cache.read_text(encoding='utf-8')
    spec=importlib.util.spec_from_file_location('live',ROOT/'chefkix-monolith/tools/ingredients/verify-evidence-rules-live.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    mod.login('chef_minh')
    cache.parent.mkdir(parents=True,exist_ok=True)
    cache.write_text(mod.demo.TOKEN,encoding='utf-8')
    return mod.demo.TOKEN
def fingerprint():
    script=r'''
const crypto=require('crypto');
if(process.env.MONGO_INITDB_ROOT_USERNAME)db.getSiblingDB('admin').auth(process.env.MONGO_INITDB_ROOT_USERNAME,process.env.MONGO_INITDB_ROOT_PASSWORD);
function sorted(v){if(Array.isArray(v))return v.map(sorted);if(v&&typeof v==='object')return Object.fromEntries(Object.keys(v).sort().map(k=>[k,sorted(v[k])]));return v;}
let result={};
for(const name of db.getMongo().getDBNames().filter(n=>!['admin','local','config'].includes(n)).sort()){
 const database=db.getSiblingDB(name);result[name]={};
 for(const col of database.getCollectionNames().filter(n=>!n.startsWith('system.')).sort()){
  const hash=crypto.createHash('sha256');let count=0;
  database.getCollection(col).find().sort({_id:1}).forEach(row=>{hash.update(JSON.stringify(sorted(JSON.parse(EJSON.stringify(row,{relaxed:false}))))+'\n');count++;});
  const indexes=database.getCollection(col).getIndexes();
  result[name][col]={count,sha256:hash.digest('hex'),indexesSha256:crypto.createHash('sha256').update(JSON.stringify(sorted(indexes))).digest('hex')};
 }
}
print(JSON.stringify(result));
'''
    return json.loads(run(['docker','exec','-i','chefkix-local-latest-mongodb','mongosh','--quiet','--eval',script]))
def versions():
    names=['chefkix-local-latest-'+n for n in ['chefkix','ai-service','frontend']]
    records=json.loads(run(['docker','inspect',*names]));summary=[]
    for r in records:
        summary.append({'name':r['Name'],'image':r['Config']['Image'],'imageId':r['Image'],'startedAt':r['State']['StartedAt'],'health':r['State'].get('Health',{}).get('Status'), 'graphConfig':[v for v in r['Config']['Env'] if v.split('=')[0] in {'GRAPH_EVIDENCE_ENABLED','GRAPH_EVIDENCE_EXPECTED_MANIFEST_SHA256','GRAPH_EVIDENCE_BUNDLE_PATH'}]})
    save('runtime/images.json',summary)
    record=records[0]
    for mount in record.get('Mounts',[]):
        if 'graph' in mount['Destination'].lower() and (Path(mount['Source'])/'manifest.json').exists():
            folder=Path(mount['Source']);files={str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob('*') if p.is_file()}
            save('hashes/'+folder.name+'.json',{'readOnlyMount':not mount['RW'],'containerPath':mount['Destination'],'files':files})
def phase(label):
    token=login()
    checks={
      'graph-substitutions':('/api/v1/knowledge/ingredients/butter/substitutions',None),
      'scan':('/api/photo-intelligence/photo-substitutions',{'ingredientToReplace':'butter','dishIngredients':['butter'],'allergenConstraints':['milk'],'dietaryConstraints':[]}),
      'cook-policy':('/api/v1/knowledge/ingredient-policy/evaluate',{'original':'butter','candidates':['ghee','coconut oil','olive oil'],'additionalAllergens':['milk'],'locale':'vi','step':'Mix melted butter into banana bread batter.','quantity':'115','unit':'g'}),
    }
    values={k:{'request':{'path':path,'payload':body},'response':request(path,body,token)} for k,(path,body) in checks.items()}
    save(label+'/api.json',values)
    save(label+'/db.json',{'atUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'databases':fingerprint()})
    print(label,{k:v['response']['http'] for k,v in values.items()})
def explorer():
    token=login()
    paths={'snapshot':'/api/v1/graph/evidence/snapshot?centerIngredientId=726&depth=1&limit=100','pair':'/api/v1/graph/evidence?sourceIngredientId=726&candidateIngredientId=1351','invalid-query':'/api/v1/graph/evidence/snapshot?centerIngredientId=bad&limit=100','product-butter':'/api/v1/knowledge/product/foods/667/compounds'}
    for name,path in paths.items():
        data=request(path,token=token);save('explorer/'+name+'.json',{'path':path,**data});print(name,data['http'])
if __name__=='__main__':
    action=sys.argv[1]
    if action=='versions':versions()
    elif action=='explorer':explorer()
    else:phase(action)
