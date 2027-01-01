"""Local demo only. Merge additive graph changes with per-record compare-and-swap.

From the common workspace run sync-reviewed-graph.py seed or ... reviewed.
Use --apply to write, --undo with a specific receipt to revert unchanged updates.
"""
from pathlib import Path
from collections import defaultdict
import argparse,sys,re,datetime
import json, subprocess as sp
def mongo(js):
    cmd=['docker','exec','-i','chefkix-local-latest-mongodb','sh','-c','mongosh --quiet --norc --username "$MONGO_INITDB_ROOT_USERNAME" --password "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin --file /dev/stdin']
    r=sp.run(cmd,input=js.encode('utf8'),capture_output=True,timeout=80)
    if r.returncode: raise RuntimeError(r.stderr.decode(errors='replace')[:238])
    return r.stdout.decode('utf8').strip()

mono=Path(__file__).resolve().parents[2]
root=mono.parent
kg=mono/'culinary/src/main/java/com/chefkix/culinary/features/knowledge'
ai=root/'chefkix-ai-service'
norm=lambda x:' '.join(x.casefold().split())
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def seed_rows():
    service=kg/'service'
    base=(service/'KnowledgeGraphSeeder.java').read_text('utf8').split('private void seedTechniques')[0]
    extra=(service/'KnowledgeIngredientSeedCatalog.java').read_text('utf8').split('Source provenance kept separate')[0]
    seeds={}
    for s in (base,extra):
     for name,body in re.findall(r'\.canonicalName\("([^"]+)"\)(.*?)(?=\.canonicalName\("|$)',s,re.S):
        for chunk in body.split("KnowledgeIngredient.Substitution.builder()")[1:]:
            get=lambda k:re.search(r'\.'+k+r'\("([^"]+)"\)',chunk)[1]
            row=dict(alternative=get("alternative"),context=get("context"),ratio=float(re.search(r'\.ratio\(([\d.]+)\)',chunk)[1]))
            uses=re.findall(r'CulinaryUse\.(\w+)',chunk)
            if uses:row['culinaryUses']=uses
            seeds[(norm(name),norm(row['alternative']))]=row
    assert len(seeds)==59
    return seeds

def reviewed_rows():
    data=read(ai/'src/data/graph-substitutions-v1.json')
    rows={}
    for edge in data['edges']:
        a,b=edge['original'],edge['candidate']
        ref=data['sources'][edge['ref']]
        if not ref['url'].startswith('https://') or not edge['vi'] or not edge['en'] or (a,b) in rows: raise ValueError((a,b))
        rows[a,b]=dict(alternative=b,context=edge['en'],memberCatalogVersion=data['version'])
    return rows

def merge(docs,rows):
    sys.path.insert(0,str(ai))
    from src.ingredient_policy import ingredient_evidence
    byname={norm(r['canonicalName']):r for r in docs}
    adds=defaultdict(list)
    for (a,b),edge in rows.items():
        if a not in byname: raise ValueError(('Missing source',a))
        d=byname[a]
        if norm(edge['alternative'])!=b or b in {a,*map(norm,d.get('aliases') or [])}:raise ValueError(('Identity conflict',a,b))
        prior=d.get('substitutions')
        if not isinstance(prior,list):raise ValueError(('Check legacy document',a))
        if any(norm(t['alternative'])==b for t in prior): continue
        if b not in byname: raise ValueError(('Missing endpoint',a,b))
        for x in (a,b):
            e=ingredient_evidence(x)
            if not e['recognized'] or not e['sourceRefs']:raise ValueError(('Missing policy record',x))
        adds[a].append(edge)
    return [dict(key=k,ident=byname[k]['_id'],prior=byname[k]['substitutions'],added=v)for k,v in sorted(adds.items())]

def apply(changes,undo):
    # Backup holds BSON types in canonical Extended JSON. Restore only exact post-images.
    script='const pending=EJSON.parse('+json.dumps(json.dumps(changes,ensure_ascii=False))+',{relaxed:false});\n'
    script+='const undo='+json.dumps(undo)+';\n'
    script+="""
const c = db.getSiblingDB('chefkix').kg_ingredients;
const expected = op => ({_id:op.ident,canonicalName:op.key,substitutions:undo?[...op.prior,...op.added]:op.prior});
for (const op of pending) {
    if (c.countDocuments(expected(op))!==1) throw Error('Stale graph: '+op.key);
}
let done=[];
try {
    for (const op of pending) {
        const change=undo?{$set:{substitutions:op.prior}}:{$push:{substitutions:{$each:op.added}}};
        if(c.updateOne(expected(op),change).modifiedCount!==1) throw Error('Concurrent edit: '+op.key);
        done.push(op);
    }
} catch(err) {
    for(const op of done.reverse()) {
        c.updateOne({_id:op.ident,substitutions:undo?op.prior:[...op.prior,...op.added]},
                    {$set:{substitutions:undo?[...op.prior,...op.added]:op.prior}});
    }
    throw err;
}
print(done.length);
"""
    if int(mongo(script))!=len(changes): raise RuntimeError('Incomplete graph update')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('phase',choices=['seed','reviewed'])
    p.add_argument('--apply',action='store_true')
    p.add_argument('--undo',type=Path)
    args=p.parse_args()
    backup=root/'.local-demo-20261231/private/kg-mo-rong'
    backup.mkdir(parents=True,exist_ok=True)
    if args.undo:
        if args.undo.resolve().parent!=backup.resolve(): raise ValueError('Use a local receipt')
        receipt=read(args.undo)
        if receipt['phase']!=args.phase: raise ValueError('Wrong receipt')
        changes=receipt['changes']
    else:
        docs=json.loads(mongo('print(EJSON.stringify(db.getSiblingDB("chefkix").kg_ingredients.find({}).toArray(),{relaxed:false}))'))
        changes=merge(docs,seed_rows() if args.phase=='seed' else reviewed_rows())
    print(args.phase,'documents',len(changes),'edges',sum(len(x['added']) for x in changes),'undo',bool(args.undo))
    if args.apply and changes:
        if not args.undo:
            path=backup/(args.phase+datetime.datetime.now().strftime('-%Y%m%d-%H%M%S-%f')+'.json')
            with path.open('x',encoding='utf8') as f: json.dump(dict(phase=args.phase,changes=changes),f,ensure_ascii=False,indent=2)
            print('Receipt',path.name)
        apply(changes,bool(args.undo))
        print('Done')
if __name__=='__main__':main()

