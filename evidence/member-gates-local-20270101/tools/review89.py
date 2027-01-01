from pathlib import Path
import csv,json,subprocess,collections
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parents[1]
with (ROOT/'outputs/current-allergen-code-audit/replay-624.csv').open(encoding='utf-8-sig') as f:
    rows=[r for r in csv.DictReader(f) if r['historical']=='blocked' and r['currentCard']=='unknown']
assert len(rows)==89
program='''import json
from src.ingredient_policy import evaluate_pair,catalog
from src.ingredient_graph_store import active
rows=INPUT
result=[]
for i,r in enumerate(rows,1):
 p=evaluate_pair(r['original'],r['candidate'],reason='allergy',allergen_flags=json.loads(r['flags']),require_cross_contact=r['crossContactPolicy']=='avoid_may_contain_and_shared_equipment',locale='vi')
 a=p['allergenAssessment']
 result.append(dict(index=i,query=r['query'],position=r['position'],original=r['original'],candidate=r['candidate'],flags=json.loads(r['flags']),crossContactPolicy=r['crossContactPolicy'],historical=r['historical'],offline=r['currentCard'],liveAssessment=a))
print('AUDIT_JSON='+json.dumps(dict(catalogVersion=catalog()['version'],mongoGraphActive=active() is not None,rows=result),ensure_ascii=False))
'''.replace('INPUT',repr(rows))
raw=subprocess.run(['docker','exec','-i','chefkix-local-latest-ai-service','python','-'],input=program,text=True,encoding='utf-8',capture_output=True,check=True)
data=json.loads(next(line.removeprefix('AUDIT_JSON=') for line in raw.stdout.splitlines() if line.startswith('AUDIT_JSON=')))
for row in data['rows']:
    i=row['index']
    if i in {24,52,61,76}:
        row['reviewCategory']='contradictory_identity_requires_resolution'
        row['reviewNote']='Tên thực phẩm và tuyên bố free-from tự mâu thuẫn; chưa xác minh sản phẩm thực. Không coi đây là kết luận không có dị nguyên.'
    elif i in {4,19,29,30,31,41,57,58,68,69,71,73,75}:
        row['reviewCategory']='group_or_substitution_role_not_direct_conflict'
        row['reviewNote']='Tên nhóm khác hoặc nhắc nguyên liệu gốc trong mô tả thay thế; không đủ để tự suy ra trùng nhóm hồ sơ, cũng không đủ xác nhận sản phẩm an toàn.'
    else:
        row['reviewCategory']='specific_product_recipe_or_claim_evidence_missing'
        row['reviewNote']='Cần thành phần/recipe/nhãn hoặc bằng chứng tiếp xúc chéo của đúng sản phẩm; chữ free-from do AI sinh không phải chứng nhận đã kiểm tra.'
data['counts']=dict(collections.Counter(r['liveAssessment']['decision'] for r in data['rows']))
data['reviewCategories']=dict(collections.Counter(r['reviewCategory'] for r in data['rows']))
OUT.joinpath('allergy').mkdir(exist_ok=True)
OUT.joinpath('allergy/review89.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
with OUT.joinpath('allergy/review89.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=['index','query','position','original','candidate','flags','crossContactPolicy','historical','offline','current','reason','reviewCategory','reviewNote'])
    writer.writeheader()
    for r in data['rows']:
        writer.writerow({**{k:r[k] for k in ['index','query','position','original','candidate','flags','crossContactPolicy','historical','offline','reviewCategory','reviewNote']},'current':r['liveAssessment']['decision'],'reason':r['liveAssessment']['reasonCode']})
print(json.dumps({k:v for k,v in data.items() if k!='rows'},ensure_ascii=False))
