"""Read-only audit of stored graph names through the real authenticated photo API.

Token is read from an environment variable and is never written to the receipt.
This checks agreement with stored records, not culinary or semantic truth.
"""
import argparse
import json
import os
import unicodedata
import urllib.request
from collections import defaultdict
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url',required=True)
    parser.add_argument('--token-env',default='MEMBER_GRAPH_TEST_TOKEN')
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    token=os.environ.get(args.token_env,'').strip()
    if not token:parser.error('The configured token environment variable is empty')
    base=args.base_url.rstrip('/')
    def request(path,payload=None):
        req=urllib.request.Request(base+'/api/v1'+path,
            data=None if payload is None else json.dumps(payload,ensure_ascii=False).encode('utf-8'),
            headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','Accept':'application/json'})
        with urllib.request.urlopen(req,timeout=20) as response:return json.load(response)
    result=request('/knowledge/ingredients')
    nodes=result.get('data')
    if result.get('success') is not True or not isinstance(nodes,list) or not nodes:
        raise RuntimeError('No valid graph inventory; cannot claim a vacuous pass')
    index=defaultdict(dict)
    for i,node in enumerate(nodes):
        if not isinstance(node,dict) or not isinstance(node.get('canonicalName'),str):
            raise RuntimeError('Invalid inventory row')
        for name in [node['canonicalName'],node.get('name'),*(node.get('aliases') or [])]:
            if name:
                key=unicodedata.normalize('NFC',' '.join(name.split()).lower())
                index[key][node.get('id') or str(i)]=node
    checks=[]
    # Independently require both spellings, even if one disappears from inventory.
    for form in ('canned tomato','canned tomatoes'):
        index.setdefault(form,{})
    for key,matches in sorted(index.items()):
        row={'query':key,'expected_canonical':None,'passed':False}
        try:
            result=request('/knowledge/substitutions/from-photo',{'ingredientToReplace':key,'dishName':'','dishIngredients':[key],'allergenConstraints':[],'dietaryConstraints':[]})
            data=result.get('data',{});row['status']=data.get('status')
            if len(matches)>1:row['passed']=data.get('status')=='ambiguous_source'
            else:
                node=next(iter(matches.values()));row['expected_canonical']=node['canonicalName']
                labels={unicodedata.normalize('NFC',' '.join(label.split()).lower())
                        for label in [node['canonicalName'],node.get('name'),*(node.get('aliases') or [])] if label}
                eligible=[edge for edge in (node.get('substitutions') or [])
                          if unicodedata.normalize('NFC',' '.join(edge['alternative'].split()).lower()) not in labels]
                expected='recommendations' if eligible else 'no_graph_edges'
                row['passed']=data.get('status')==expected and data.get('sourceIngredient')==node['canonicalName']
            if key in ('canned tomato','canned tomatoes'):
                row['expected_canonical']='canned tomatoes'
                row['passed']=row['passed'] and len(matches)==1 and data.get('sourceIngredient')=='canned tomatoes' and not data.get('candidates')
            for candidate in data.get('candidates') or []:
                target=unicodedata.normalize('NFC',' '.join(candidate['alternative'].split()).lower())
                if target==key or set(index.get(target,{})).intersection(matches):
                    row['passed']=False
                    row['error_type']='self_substitution'
        except Exception as exc:row['error_type']=type(exc).__name__
        checks.append(row)
    receipt={'scope':'Read-only comparison with stored identities; requires an explicitly empty saved restriction profile. Not semantic adjudication or detector evaluation.',
             'node_count':len(nodes),'queries':checks,'passed':sum(c['passed'] for c in checks),'total':len(checks)}
    Path(args.output).write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:receipt[k] for k in ['node_count','passed','total']}))
    return 0 if receipt['passed']==receipt['total'] else 1


if __name__=='__main__':raise SystemExit(main())
