"""Capture source retrieval metadata; original pages remain in private evidence."""
import concurrent.futures
import datetime
import hashlib
import json
import pathlib
import urllib.error
import urllib.request

ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=ROOT/'output/ingredient-policy-acceptance-20270101'
PRIVATE=ROOT/'.local-demo-20261231/private/ingredient-policy-20270101/source-pages'


def main():
    rules=json.loads(pathlib.Path(__file__).with_name('ingredient-policy-reviewed.json').read_text(encoding='utf-8'))
    PRIVATE.mkdir(parents=True,exist_ok=True)
    def fetch(item):
        key,row=item
        record={'id':key,**row,'retrievedAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
        try:
            request=urllib.request.Request(row['url'],headers={'User-Agent':'ChefKix-source-review/1.0 (local educational verification)'})
            with urllib.request.urlopen(request,timeout=30) as response:
                content=response.read(8*1024*1024+1)
                record.update(http=response.status,finalUrl=response.url,sha256=hashlib.sha256(content).hexdigest(),bytes=len(content))
                if len(content)>8*1024*1024:
                    record['captureScope']='prefix_only_not_complete_source'
                (PRIVATE/(key+'.source')).write_bytes(content)
        except Exception as error:
            record.update(http=getattr(error,'code',None),retrievalError=type(error).__name__,
                note='HTTP capture unavailable; retain the separately consulted primary web reference, do not invent a content checksum.')
        return record
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(fetch,rules['sources'].items()))
    (OUT/'source-retrieval.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'sources':len(rows),'http200':sum(r.get('http')==200 for r in rows),
        'unavailableCapture':[r['id'] for r in rows if r.get('http')!=200]},ensure_ascii=True))


if __name__=='__main__':main()
