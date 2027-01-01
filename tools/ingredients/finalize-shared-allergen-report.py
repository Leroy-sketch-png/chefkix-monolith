"""Seal source coverage, actual saved-profile controls and both live UI paths."""
import datetime
import hashlib
import json
import pathlib
import re
import subprocess

ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=ROOT/'output/allergen-shared-ui-20270101'
PRIVATE=ROOT/'.local-demo-20261231/private/allergen-shared-ui-20270101'


def read(name):return json.loads((OUT/name).read_text(encoding='utf-8-sig'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    coverage=read('coverage.json');live=read('live-acceptance.json');ui=read('live-ui-acceptance.json')
    photo=read('live-photo-acceptance.json');vietnamese=read('vietnamese-ui.json')
    assert coverage['canonicalSeedIds']==79 and coverage['runtimeIngredientNamesChecked']==236
    assert coverage['internalGroupIds']==15 and coverage['groupSourceCoverageComplete']
    assert live['savedMilkGheeBlocked'] and live['scanSavedMilkGheeRemoved'] and live['cookSavedMilkGheeWithheld']
    assert live['savedProfileRestored'] and live['javaAiAssessmentIdentical']
    assert ui['scan']['passed'] and ui['scan']['profileRestored'] and ui['scan']['savedMilkGheeRemoved']
    assert ui['cook']['passed'] and ui['cook']['progressPreserved'] and ui['cook']['legacyBadgeCount']==0
    assert ui['pageErrors']==[] and photo['passed'] and photo['pageErrors']==[] and vietnamese['passed']
    if ui['cook']['profileHasMilk']:assert ui['cook']['savedMilkGheeRemoved']
    assert '62 passed' in (PRIVATE/'ai-regression.log').read_text(encoding='utf-8')
    assert 'Tests run: 31, Failures: 0, Errors: 0, Skipped: 0' in (PRIVATE/'backend-build.log').read_text(encoding='utf-8')
    tests=[]
    for name in ['frontend-contract-tests.json','frontend-cook-tests.json']:
        value=json.loads((PRIVATE/name).read_text(encoding='utf-8'));assert value['success'] and value['numFailedTests']==0
        tests.append(value['numPassedTests'])
    for name in ['frontend-typecheck-final.log','root-frontend-typecheck.log']:
        assert not (PRIVATE/name).read_text(encoding='utf-8').strip()
    buildlog=(PRIVATE/'frontend-build.log').read_text(encoding='utf-8')
    assert 'Compiled successfully' in buildlog and 'Generating static pages (62/62)' in buildlog
    names=['chefkix-local-latest-'+key for key in ['ai-service','chefkix','frontend']]
    containers=json.loads(subprocess.check_output(['docker','inspect',*names]))
    runtime=[{'name':c['Name'],'tag':c['Config']['Image'],'imageId':c['Image'],'status':c['State']['Status'],
              'health':c['State'].get('Health',{}).get('Status')} for c in containers]
    assert all(c['status']=='running' and c['health']=='healthy' and c['tag'].endswith(':allergen-shared-ui-v2') for c in runtime)
    source_hashes={}
    for relative in ['src/ingredient_policy.py','src/allergen_safety.py','src/allergen_assessment.py','src/data/allergen-groups-v1.json']:
        root=ROOT/'chefkix-ai-service'/relative;local=ROOT/'.local-demo-20261231/chefkix-ai-service'/relative
        assert root.read_text(encoding='utf-8')==local.read_text(encoding='utf-8')
        deployed=subprocess.check_output(['docker','exec',names[0],'sha256sum','/app/'+relative],text=True).split()[0]
        assert deployed==digest(local)
        source_hashes[relative]={'sourceSha256':digest(root),'deployedSha256':deployed,'textEquivalent':True}
    for relative in ['src/components/recipe/BackendIngredientPolicy.tsx','src/components/recipe/BackendAllergenAssessment.tsx','src/lib/backend-allergen-assessment.ts']:
        assert (ROOT/'chefkix-fe'/relative).read_text(encoding='utf-8')==(ROOT/'.local-demo-20261231/chefkix-fe'/relative).read_text(encoding='utf-8')
    asset=ROOT/'.local-demo-20261231/chefkix-fe/public/data/usda-source-details-v1.json'
    assert digest(asset)=='0b2ae3a6b2db1c772cafd5e478c62210d162292cbdac0a8a64415a0a638b8027'
    verified={'completedAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'assessmentVersion':'chefkix-allergen-assessment-v2','runtime':runtime,'sourceHashes':source_hashes,
        'groups':15,'fsaCategories':14,'separateFdaWheat':True,'canonicalSeedChecked':79,
        'ingredientNamesChecked':236,'groupStatesChecked':3540,'aiTestsPassed':62,'javaTestsPassed':31,
        'frontendTestsPassed':sum(tests),'frontendContractTests':tests[0],'frontendCookGatingTests':tests[1],
        'typecheckBothCheckoutsPassed':True,'frontendProductionBuildPassed':True,
        'liveSavedMilkGheeBlocked':True,'scanAndCookNowPassed':True,'vietnameseUiPassed':True,
        'actualPhotoCount':1,'temporaryDemoAllergyProfileRestored':True,'activeCookingProgressPreserved':True,
        'databaseBackfill':False,'infrastructureChanged':False,'original624Replay':'pending_original_raw_file',
        'limits':['Regulatory source categories do not exhaust all possible allergies.',
                  'Product formulations and cross-contact are not proven by ingredient names.',
                  'No clinical safety-superiority claim; guidance/ranking behavior was outside this change.']}
    (OUT/'verification.json').write_text(json.dumps(verified,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    report='''Đã sửa và triển khai phần dị ứng trên [app local](http://localhost:3300). Scan và Cook Now dùng cùng kết quả `chefkix-allergen-assessment-v2` từ backend để hiển thị và quyết định có cho xác nhận nguyên liệu hay không.

**Thẻ hiện rõ**

- Nhóm nguồn dị ứng được nhận diện, ví dụ ghee → Sữa.
- Nhóm người dùng đã lưu cần tránh và nhóm thực sự trùng.
- Kết quả trùng, chưa thấy trùng trong phạm vi thành phần đã rà, hoặc chưa đủ bằng chứng.
- Tiếp xúc chéo chưa xác minh, tách khỏi kết quả đối chiếu nguồn thành phần.
- Link nguồn của nguyên liệu và chi tiết từng nhóm. Hộp cảnh báo suy từ tên cũ được bỏ khỏi thẻ gợi ý Cook Now.

Nút xác nhận dùng chính kết quả backend đang hiển thị. Trong lúc chờ, khi kết quả lỗi/cũ/không khớp cặp, hoặc khi `blocked`/`unknown`, nút được giữ lại. Đổi hồ sơ làm kết quả cũ mất hiệu lực ngay; frontend không tự suy nhóm dị ứng theo tên để quyết định thay backend.

**Độ phủ và nguồn**

Đã rà đủ **79 seed, 236 tên hiện có, 15 mã nhóm nội bộ và 3.540 trạng thái nhóm**. Danh mục gồm 14 nhóm FSA, có tách thêm lúa mì để giữ yêu cầu FDA riêng. Xem [nhóm và nguồn](NGUON_VA_PHAM_VI.md), [CSV 15 nhóm](15-nhom-di-ung-va-nguon.csv), [CSV 236 nguyên liệu](236-nguyen-lieu-doi-chieu-di-ung.csv), [receipt độ phủ](coverage.json).

Các nguồn dùng để xác định nhóm thành phần, không chứng minh nhãn/công thức của mọi sản phẩm. Nhóm chưa rõ do hỗn hợp hoặc sản phẩm vẫn giữ trạng thái cần xác minh. Dị ứng tùy chỉnh không được tự coi là đã bao phủ chỉ vì không có trong danh sách 14 nhóm. Lượng dùng, cách dùng và việc xếp hạng không được mở rộng trong thay đổi này.

**Ca sữa → ghee trên app đang chạy**

1. Lưu tạm hồ sơ sữa cho một tài khoản demo bằng API settings bình thường; gửi request dị ứng rỗng.
2. Backend vẫn đọc hồ sơ sữa: `presentGroups=[milk]`, `requestedGroups=[milk]`, `matchedAllergens=[milk]`, `decision=blocked`, có nguồn FARE Milk.
3. Scan loại ghee, giữ lại ứng viên qua kiểm tra; Cook Now giữ lại ghee với lý do `bounded_ingredient_policy`.
4. Kết quả assessment qua Java và AI giống nhau. Hồ sơ demo được khôi phục chính xác trong `finally` và kiểm tra lại.

Xem [receipt ca sữa/ghee](saved-milk-ghee-live.json), [nghiệm thu API](live-acceptance.json).

Trên UI, scan đã hiện ghee thuộc nhóm Milk/Sữa khi hồ sơ không tránh sữa và loại ghee sau khi lưu sữa. Phiên Cook Now hiện có sữa trong hồ sơ nên chỉ còn lựa chọn qua kiểm tra, không hiển thị ghee. Không bỏ sữa khỏi hồ sơ phiên nấu để ép ghee xuất hiện. Tiến độ phiên nấu được đối chiếu trước/sau và giữ nguyên. Một kỳ vọng UI ban đầu đòi ghee xuất hiện đã được sửa để tôn trọng hồ sơ sữa thực tế; đó không phải lỗi lọc của app.

**Kiểm thử**

| Phạm vi | Kết quả |
|---|---|
| AI | 62 kiểm thử qua, gồm 15 ca dương tính nhóm, ghee/sữa, custom, unknown và hồi quy trước |
| Java | 31 kiểm thử chọn lọc qua; thêm kiểm dữ liệu nguồn vượt 256 KiB và chặn phản hồi vượt giới hạn 4 MiB |
| Frontend | 14 kiểm thử mới/chọn lọc qua: 9 contract/hiển thị và 5 kiểm nút Cook Now, hồ sơ cũ, pending, unavailable |
| Biên dịch | Typecheck cả checkout gốc và checkout chạy app qua; build frontend sản phẩm qua |
| API thật | 236 tên, 3.540 trạng thái nhóm, 15 ca nhóm, hồ sơ sữa lưu thật, batch 100 ứng viên qua |
| UI thật | Scan nhập tên butter, ca sữa lọc ghee, Cook Now trên phiên có sẵn, desktop/mobile và tiếng Việt qua |
| Ảnh thật | Ảnh tỏi đi qua nhận diện → xác nhận tên → graph → thẻ 15 nhóm có nguồn |

Không mock HTTP trong nghiệm thu app. Không chuyển bước, áp dụng thay thế hay hoàn tất phiên nấu. Các kiểm thử frontend ở trên là tập chọn lọc cho thay đổi này; không tuyên bố toàn bộ test suite của repo đã chạy. Bộ 624 ứng viên cũ vẫn chờ file gốc theo thỏa thuận trước.

**Minh chứng mở nhanh**

- [Thẻ dị ứng tiếng Việt](the-di-ung-ghee-tieng-viet.png).
- [Scan hiện nhóm và nguồn](scan-ghee-groups-desktop.png), [mobile](scan-ghee-groups-mobile.png).
- [Scan lọc với hồ sơ sữa](scan-saved-milk-filtered.png).
- [Cook Now đọc hồ sơ sữa](cook-ghee-groups-desktop.png), [mobile](cook-ghee-groups-mobile.png).
- [Ảnh tỏi thật](photo-garlic-allergen-groups.png).
- [Receipt UI](live-ui-acceptance.json), [receipt ảnh](live-photo-acceptance.json), [receipt tiếng Việt](vietnamese-ui.json), [image và hash đang chạy](verification.json).

Các image AI, backend và frontend `allergen-shared-ui-v2` đều đang khỏe. Không đổi hạ tầng, không backfill DB, không thay dữ liệu FooDB/USDA. Asset USDA được kiểm hash giữ nguyên. Dữ liệu riêng, token và bản sao settings trước/sau chỉ lưu trong thư mục private.
'''
    (OUT/'README.md').write_text(report,encoding='utf-8')
    for doc in ['README.md','NGUON_VA_PHAM_VI.md']:
        for target in re.findall(r'\]\(([^)]+)\)',(OUT/doc).read_text(encoding='utf-8')):
            if not target.startswith(('https://','http://','#')):assert (OUT/target).exists(),target
    manifest={'completedAtUtc':verified['completedAtUtc'],'artifacts':[{'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p)}
              for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='manifest.json']}
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:value for key,value in verified.items() if key not in {'sourceHashes','runtime','limits'}}))
    print('Finalized source-bound allergen report and live app acceptance.')


if __name__=='__main__':main()
