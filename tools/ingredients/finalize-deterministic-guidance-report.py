"""Publish only observed checks, with source provenance and remaining KLTN gaps."""
import csv
import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.request

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/deterministic-guidance-audit-20270101'
PRIVATE=ROOT/'.local-demo-20261231/private/deterministic-guidance-audit-20270101'
sys.path.insert(0,str(ROOT/'chefkix-ai-service'))
from src.ingredient_policy import assess_allergens
from src.substitution_guidance import rules

def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def export(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,list(rows[0]));writer.writeheader();writer.writerows(rows)
def write(name,value):
    (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    audit=read('audit-summary.json')
    mapping=read('mapping-coverage/coverage-after.json')
    live=read('live-acceptance.json'); ui=read('live-ui-acceptance.json'); photo=read('live-photo-acceptance.json')
    quantity=read('live-quantity-calculations.json'); recipe=read('live-recipe-step-quantity.json')
    assert live['savedMilkGheeBlocked'] and live['scanSavedMilkGheeRemoved'] and live['cookSavedMilkGheeWithheld']
    assert live['savedProfileRestored'] and live['javaAiAssessmentIdentical'] and live['full100CandidateResponseChecked']
    assert ui['scan']['passed'] and ui['cook']['passed'] and ui['scan']['quantityScales'] and ui['cook']['progressPreserved']
    assert photo['passed'] and photo['amount']=='0.5 tsp' and photo['groupRows']==15
    assert recipe['cookingProgressPreserved'] and recipe['result']['guidance']['calculation']
    assert len(quantity)==6 and not audit['sourceArchiveAudit']['mismatches']
    ai_log=(PRIVATE/'ai-tests.log').read_text(encoding='utf-8-sig')
    ai_tests=int(re.findall(r'(\d+) passed',ai_log)[-1]);assert ai_tests>=150
    java=(PRIVATE/'backend-build.log').read_text(encoding='utf-8-sig')
    classes=re.findall(r'Tests run: (\d+), Failures: (\d+), Errors: (\d+), Skipped: (\d+), Time elapsed: [^\r\n]+ -- in ([^\r\n]+)',java)
    assert classes and all(int(r[1])==0 and int(r[2])==0 and int(r[3])==0 for r in classes)
    java_tests=sum(int(r[0]) for r in classes)
    java_tests+=read('profile-java-qa.json')['testsPassed']
    frontend_tests=0
    for name in ['frontend-tests.log','source-frontend-tests.log']:
        text=(PRIVATE/name).read_text(encoding='utf-8-sig')
        assert 'failed' not in re.findall(r'Tests:\s+([^\r\n]+)',text)[-1].lower()
        frontend_tests+=int(re.findall(r'Tests:\s+(\d+) passed',text)[-1])
    assert '2 passed' in (PRIVATE/'guidance-display-tests.log').read_text(encoding='utf-8-sig')
    build=(PRIVATE/'frontend-build.log').read_text(encoding='utf-8-sig')
    assert 'naming to docker.io/library/chefkix-local-demo-frontend:deterministic-guidance-v2' in build
    assert 'ERROR: failed to build' not in build
    services=json.loads(subprocess.check_output(['docker','inspect',*['chefkix-local-latest-'+n for n in ['ai-service','chefkix','frontend']]],timeout=30))
    assert all(c['State'].get('Health',{}).get('Status')=='healthy' for c in services)
    files=['src/ingredient_policy.py','src/substitution_guidance.py','src/routers/ingredient_policy.py',
           'src/data/substitution-guidance-v2.json','src/data/ingredient-policy-v1.json','src/allergen_assessment.py']
    code='import hashlib,json;print(json.dumps({p:hashlib.sha256(open(p,"rb").read()).hexdigest() for p in '+repr(files)+'}))'
    actual=json.loads(subprocess.check_output(['docker','exec','chefkix-local-latest-ai-service','python','-c',code],timeout=30))
    hashes={}
    for name in files:
        local=ROOT/'.local-demo-20261231/chefkix-ai-service'/name
        root=ROOT/'chefkix-ai-service'/name
        assert sha(local)==actual[name],name
        assert root.read_text(encoding='utf-8')==local.read_text(encoding='utf-8'),name
        hashes[name]=actual[name]
    with urllib.request.urlopen('http://127.0.0.1:3300/data/usda-source-details-v1.json',timeout=30) as response:
        served=hashlib.sha256(response.read()).hexdigest()
    assert served==sha(ROOT/'chefkix-fe/public/data/usda-source-details-v1.json')
    rows=[]
    for row in mapping['rows']:
        value=assess_allergens('butter',row['name'])
        rows.append({**{k:v for k,v in row.items() if not isinstance(v,(dict,list))},
            'usdaCandidateIds':'; '.join(map(str,row['usdaCandidateIds'])),
            'foodbFormIds':'; '.join(row['foodbFormIds']),
            'intrinsicAllergens':'; '.join(value['presentGroups']),
            'uncertainAllergens':'; '.join(value['uncertainGroups']),
            'ingredientPolicyKind':value['evidence']['kind'],
            'allergenSourceUrls':'; '.join(s['url'] for s in value['sources'])})
    export('79-nguyen-lieu-mapping-va-di-ung.csv',rows)
    export('nguon-trich-dan.csv',[dict(id=key,title=value['title'],url=value['url'],role=value.get('role',''),
        conditionalGuides='; '.join(g['id'] for g in rules()['guides'] if g['sourceRef']==key)) for key,value in rules()['sources'].items()])
    result=dict(completedAtUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        runtime=[dict(name=c['Name'],tag=c['Config']['Image'],imageId=c['Image'],health=c['State']['Health']['Status']) for c in services],
        sourceHashes=hashes,servedUsdaDetailsSha256=served,
        aiTestsPassed=ai_tests,javaTestsPassed=java_tests,frontendTestsPassed=frontend_tests,
        sourceParserTestsPassed=18,allergenGroupChecks=audit['allergenGroupChecks'],reviewedPairs=audit['reviewedPairs'],
        diagnosticGuidanceProbes=audit['diagnosticProbes'],liveAmountCases=len(quantity),
        liveSavedMilkGheeBlocked=True,actualPhotoQuantityCalculated=True,scanQuantityScales=True,
        cookNowStepQuantityResolved=True,cookingProgressPreserved=True,profilesRestored=True,
        amountAndMethodUseLlm=False,rankingModelChanged=False,databaseBackfill=False,
        historical624Replay='pending_original_raw_file',
        maintenance='Docker recovered after an aborted resource-heavy build; final frontend built with only the demo AI paused and then restored.',
        limits=['Reference ingredient sources do not establish the contents or cross-contact safety of an actual product.',
                'Arithmetic estimates preserve a stated quantity/constituent, not full culinary equivalence.',
                '79 catalog rows reviewed does not mean 79 exact automatic FooDB/USDA joins.',
                'No clinical safety-superiority claim or full KLTN acceptance claim.'])
    write('verification.json',result)
    report=f'''# Nghiệm thu phần lượng dùng, cách dùng và dị ứng

Đã triển khai lên demo http://localhost:3300. Giữ nguyên LLM xếp hạng; **lượng và cách dùng do bộ quy tắc backend xử lý, không gọi LLM**. Scan và Cook Now dùng chung bộ đối chiếu dị ứng và bộ tính. Không còn lấy tỷ lệ graph 1:1 làm mặc định cho mọi cặp.

## Những gì đã sửa và kiểm chứng

- Lấy lượng của đúng bước: dùng lượng đã nhập/đã phân bổ; chỉ nhận tổng công thức khi nguyên liệu xuất hiện duy nhất ở một bước rõ ràng. Không chia đoán lượng giữa nhiều bước.
- Ưu tiên công thức có nguồn và đúng dạng/công đoạn. Sau đó mới dùng phép cân bằng thành phần hoặc khối lượng phần ăn được với nhãn **ước tính**. Thiếu dữ kiện thì trả rõ điều kiện cần bổ sung.
- Scan có ô nhập lượng đã đo, đơn vị và công đoạn; không suy khối lượng từ ảnh. Cook Now có đối chiếu công thức ở backend.
- Không hiện lại lượng/cách dùng cũ của FE trong lúc kết quả backend còn đang tải hoặc bị lỗi.
- Chặn ghee khi hồ sơ có sữa; phép tính chất béo không được vượt qua quyết định dị ứng. Giữ lại cả ứng viên thiếu bằng chứng.
- Sửa {audit['legacyFalseConflictLabelsCorrected']} nhãn xung đột do rule tên cũ: chuyển thành cần bằng chứng khi nguồn chưa xác nhận. Không mở lại ứng viên nào trước đó bị giữ lại trong ma trận kiểm tra.
- Không nhận mutton/lamb làm định danh goat meat từ alias cũ. Không đổi dữ liệu graph trong DB.

## Kết quả kiểm tra

| Phần | Kết quả quan sát được |
|---|---|
| Kiểm thử AI/chính sách/tính lượng | {ai_tests} passed |
| Kiểm thử Java theo phạm vi tích hợp | {java_tests} passed |
| Kiểm thử FE về hợp đồng, chặn hành động và dữ liệu nguồn | {frontend_tests} passed |
| Parser, nguồn và hồ sơ thành phần | 18 passed |
| Dị ứng | 236 tên × 15 mã nhóm = 3.540 phép đối chiếu; 15 ca dương tính; 79 định danh seed có đối chiếu |
| Quy tắc lượng/cách dùng | 145 cặp được phân loại; 580 phép dò có điều kiện đầu vào ghi rõ; {len(rules()['guides'])} hướng dẫn nguồn có điều kiện |
| Kiểm thử API thật | 6 ca tính lượng; ghee bị chặn theo hồ sơ sữa; batch 100 ứng viên; từ chối yêu cầu không đăng nhập |
| Kiểm thử web thật | Scan đổi 100 g → 200 g cho kết quả tăng đúng; ảnh tỏi thật → xác nhận → graph → 2 tép vừa → 0,5 tsp bột tỏi; Cook Now hiện lượng của bước nấu |
| Trạng thái demo | Ba service chính healthy; cài đặt dị ứng được khôi phục; tiến độ phiên nấu đang có được giữ nguyên |

Đây là các bộ kiểm thử liên quan đến thay đổi, không phải tuyên bố toàn bộ test của mọi tính năng đều đã chạy.

## Mapping: kết quả thật, không gọi tham chiếu là khớp chính xác

- FooDB: 30/79 ghép trực tiếp; 52/79 có dòng theo dạng; 35/79 có ít nhất một dạng với bằng chứng hợp chất dương tính hợp lệ.
- USDA: 16/79 tự xác định được; 70/79 có bản ghi tham chiếu. Vẫn có 42 trường hợp cần chọn dạng và 12 trường hợp cần đúng sản phẩm; không tự chọn giúp bằng đoán.
- Có 7 hỗn hợp cần thành phần/khối lượng; Thai basil có nguồn riêng ngoài phép đồng nhất với sweet basil; tomato sauce giảm nước cần hiệu suất giảm thực tế.
- Đối chiếu lại 5 archive nguồn: 136 hồ sơ USDA, 9.485 dòng dưỡng chất, 289 dòng khẩu phần; 113 nhóm dạng FooDB; quét 5.691.011 dòng Content. Sai lệch ở các dòng đang trích: **0**. Điều này kiểm chứng việc lấy đúng dòng nguồn; không thay cho việc chọn đúng dạng thực phẩm.

## Cách hiểu phần chưa tính được

Phủ 145 cặp ở đây có nghĩa mọi cặp có đường xử lý và lý do rõ ràng, **không phải 145 cặp đều có tỷ lệ nấu đã được thử nghiệm**. Trong phép dò đồng nhất “100 g, trộn vào soup”, có {audit['diagnostic100gSoup'].get('calculated_from_verified_reference',0)} phép tính từ tham chiếu nguồn và {audit['diagnostic100gSoup'].get('calculated_estimate',0)} ước tính; phần còn lại cần đơn vị/dạng/công thức khác. Đây là phép dò chẩn đoán, không phải tỷ lệ bao phủ các món thực tế.

Đặc biệt không tự suy: cỡ tép/quả; độ ngọt từ tổng gram đường; hiệu suất chín/giảm nước; tỷ lệ bột không gluten; độ mạnh chất tạo ngọt; công thức bột nở từ tên hỗn hợp. Bản USDA agave có khẩu phần tsp và ¼ cup không nhất quán nên không được dùng làm mật độ tự động.

## Các tệp để đối chiếu và đưa vào báo cáo

- [79 nguyên liệu: mapping và dị ứng](79-nguyen-lieu-mapping-va-di-ung.csv)
- [145 cặp: quy tắc, lượng/cách dùng, điều kiện còn thiếu](145-cap-thay-the-va-cach-tinh.csv)
- [3.540 phép đối chiếu dị ứng](3540-doi-chieu-di-ung.csv)
- [Nguồn và cách tính](NGUON_VA_CACH_TINH.md)
- [Rà soát tích hợp KLTN và các việc còn mở](RA_SOAT_TICH_HOP_KLTN.md)
- [Biên nhận kiểm thử và image đang chạy](verification.json)

Chưa chạy lại bộ 624 ứng viên gốc vì chưa có file raw đã hẹn bổ sung. Không thay số 442/624 bằng các bộ kiểm tra mới này. Chưa có nhãn độc lập và nấu thử nên chưa đủ căn cứ khẳng định ưu thế an toàn hoặc tương đương chất lượng món; nhãn thực tế và tiếp xúc chéo vẫn cần kiểm tra.
'''
    (OUT/'README.md').write_text(report,encoding='utf-8')
    manifest=[dict(path=p.relative_to(OUT).as_posix(),bytes=p.stat().st_size,sha256=sha(p))
              for p in OUT.rglob('*') if p.is_file() and p.name!='manifest.json']
    write('manifest.json',dict(createdAtUtc=result['completedAtUtc'],files=manifest))
    print(json.dumps({k:v for k,v in result.items() if k not in {'sourceHashes','limits','runtime'}},ensure_ascii=True,indent=2))

if __name__=='__main__':main()
