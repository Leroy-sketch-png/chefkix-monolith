"""Join API, actual browser selections and source evidence for every ingredient."""
import csv
import datetime
import hashlib
import html
import json
import pathlib

ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=ROOT/'output/mapping-live-rollout-20270101'
DATA=ROOT/'chefkix-fe/src/features/graph-explorer/data'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    api=read(OUT/'live-api-summary.json');assert not api['failures']
    ui=read(OUT/'live-ui-79.json');assert ui['completed'] and len(ui['rows'])==79 and not ui['pageErrors']
    supplemental=read(OUT/'live-ui-supplemental-13.json');assert supplemental['completed'] and len(supplemental['supplementalSelections'])==13
    form_ui=read(OUT/'live-ui-form-evidence.json');assert form_ui['completed'] and form_ui['formEvidence']['sharedCount']==30
    graph_summary=read(OUT/'unrestricted-scan-summary.json');assert not graph_summary['failures']
    graph={r['ingredient']:r for r in read(OUT/'live-substitutions-unrestricted-79.json')}
    restricted={r['name']:r for r in read(OUT/'live-substitutions-79.json')}
    identities=read(OUT/'live-identities-79.json')
    ui_rows={r['ingredient']:r for r in ui['rows']}
    descriptors=read(DATA/'foodbFormReferences.json')['forms']
    profiles=read(DATA/'ingredientCompletionProfiles.json')['profiles']
    deployment=read(OUT/'deployment-after.json')
    rows=[]
    for identity in identities:
        name=identity['name'];browser=ui_rows[name];g=graph[name]
        assert not identity['errors'] and browser['passed'] and not g['errors']
        forms=[f for f in descriptors if name in f['ingredients']]
        extra=[p for p in profiles if p['ingredient']==name]
        rows.append({'ChefKix ID':identity['chefkixId'],'Ingredient':name,'Live FooDB ID':identity['actualIdentity'].get('originalFoodId') or 'NOT_ASSIGNED',
                     'Identity API': 'PASS','USDA live picker status':browser['actualStatus'],
                     'USDA reviewed FDC IDs':' | '.join(str(i) for i in identity['usdaReferenceIds']) or 'NO_STANDALONE_USDA_REFERENCE',
                     'Supplemental profiles':len(extra),'FooDB form choices':len(forms),
                     'FooDB positive form choices':sum(f['status']=='available' for f in forms),
                     'Graph unrestricted status':g['status'],'Graph candidates':len(g['candidates']),
                     'Graph restricted status':restricted[name]['status'],'Source conditions':identity['condition']})
    assert len(rows)==79
    with (OUT/'live-mapping-79.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    (OUT/'live-mapping-79.json').write_text(json.dumps({'deployment':deployment,'rows':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    labels={'resolved':'Tham chiếu mặc định','needs_form':'Chọn đúng dạng','needs_product':'Chọn đúng nhãn/sản phẩm',
            'mixture':'Công thức/hỗn hợp','related_only':'Nguồn USDA họ hàng','requires_yield':'Cần khối lượng sau cô'}
    trs=[]
    for row in rows:
        values=[row['ChefKix ID'],row['Ingredient'],row['Live FooDB ID'],labels.get(row['USDA live picker status'],row['USDA live picker status']),
                row['USDA reviewed FDC IDs'],str(row['Supplemental profiles']),str(row['FooDB form choices']),
                'Có '+str(row['Graph candidates'])+' ứng viên' if row['Graph candidates'] else 'Chưa có cạnh chiều ra']
        cells=''.join('<td>'+html.escape(str(v))+'</td>' for v in values)
        cells+='<td><details><summary>Điều kiện nguồn</summary>'+html.escape(row['Source conditions'])+'</details></td>'
        trs.append('<tr>'+cells+'</tr>')
    headings=['CKI','Nguyên liệu','Food ID FooDB','USDA trên UI','FDC IDs','Hồ sơ bổ sung','Dạng FooDB','Gợi ý hiện có','Giới hạn']
    document='''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>79 mapping đã kiểm trên app</title>
<style>body{font:15px/1.5 system-ui;margin:24px;color:#202a35;background:#f5f6f8}main{max-width:1500px;margin:auto}h1{font-size:26px}input{padding:12px;width:min(90%,500px);margin:16px 0}.wrap{overflow:auto;background:white;border:1px solid #ccd3da;border-radius:10px}table{border-collapse:collapse;min-width:1100px;width:100%}th,td{text-align:left;vertical-align:top;padding:11px;border-bottom:1px solid #e5e8eb}th{background:#e8f0ed;position:sticky;top:0}td:nth-child(2){font-weight:600}details{min-width:180px;max-width:420px}summary{cursor:pointer;color:#17634a}.notice{background:#fff7df;padding:14px;border-radius:8px}a{color:#17634a}</style><main>
<h1>79 nguyên liệu · kiểm trực tiếp trên app đang chạy</h1>
<p><a href="http://localhost:3300/scan">Mở app</a> · <a href="README.md">Báo cáo</a> · <a href="live-mapping-79.csv">CSV đầy đủ</a></p>
<p>79 định danh API, 79 tên qua bộ chọn nguồn, 110 lượt chọn FDC, 113 dạng FooDB, 13 hồ sơ bổ sung đều đã kiểm. Tệp USDA phục vụ trên app khớp checksum của bản đã rà.</p>
<p class="notice">Không gán Food ID khi thiếu căn cứ. 37 tên có gợi ý hiện tại, 42 tên chưa có cạnh chiều ra. Mapping nguồn không chứng minh tỷ lệ thay thế, độ phù hợp món hoặc an toàn dị ứng. Những hồ sơ công thức chỉ tính đầu vào vẫn giữ nhãn đó.</p>
<label>Tìm tên, CKI, FDC hoặc điều kiện <input id="filter" placeholder="Ví dụ: lime, CKI-0040, 171325"></label><span id="count">79 dòng</span>
<div class="wrap"><table><thead><tr>'''+''.join('<th>'+h+'</th>' for h in headings)+'''</tr></thead><tbody>'''+''.join(trs)+'''</tbody></table></div>
<script>const rows=[...document.querySelectorAll('tbody tr')];document.querySelector('#filter').oninput=e=>{const q=e.target.value.toLowerCase();let n=0;rows.forEach(r=>{r.hidden=!r.textContent.toLowerCase().includes(q);if(!r.hidden)n++});document.querySelector('#count').textContent=n+' dòng'}</script></main></html>'''
    (OUT/'live-mapping-79.html').write_text(document,encoding='utf-8')
    photo_ui=read(OUT/'live-photo-ui-review.json')
    assert len(photo_ui)==4 and all(r['expectedIngredientOffered'] and r['graphHttp']==200 and r['graphRequestsBeforeConfirmation']==0 for r in photo_ui)
    receipt={'createdAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'deployment':deployment,
             'identities':79,'browserIngredientCases':79,'browserFdcSelections':len(ui['selections']),
             'formApiCases':113,'supplementalUiSelections':13,'formUiSharedCompounds':30,
             'unrestrictedGraphCases':79,'unrestrictedGraphStatuses':graph_summary['statuses'],
             'candidateSourceIdentityChecks':graph_summary['proposedCandidatesChecked'],
             'photoUiCases':len(photo_ui),'photoUiRequiresExplicitConfirmation':True,
             'knownDetectionLimitation':'Multi-ingredient tomato photo also offered an unchecked carrot false positive. Rice raw API contained lemon/kiwi extras; single-ingredient UI offered rice.',
             'sourceSelectionLimitations':'Forms/products require explicit matching; recipes are input totals, reduced sauce has no final measured mass.',
             'databaseChanges':'Only demo chef_minh explicitly saved an empty allergy list via normal settings; existing testuser restrictions and cooking progress preserved. No mapping DB backfill.',
             'artifacts':{file:hashlib.sha256((OUT/file).read_bytes()).hexdigest() for file in ['live-identities-79.json','live-forms-113.json','live-ui-79.json','live-ui-supplemental-13.json','live-photo-ui-review.json','live-substitutions-unrestricted-79.json','live-mapping-79.csv']}}
    (OUT/'verification.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    report=f'''# Mapping đã triển khai và kiểm trên app

Đã cập nhật backend và frontend của [app local đang chạy](http://localhost:3300/scan). Hai container đều báo healthy. Bản sửa cuộn giao diện được giữ lại; ba tệp CSS của bản cuộn và bản frontend cuối có cùng checksum.

[Mở bảng 79 nguyên liệu](live-mapping-79.html) · [CSV đầy đủ](live-mapping-79.csv) · [Biên bản kiểm tra](verification.json).

| Kiểm tra trên ứng dụng thật | Kết quả |
| --- | --- |
| Định danh 79 tên qua API backend | 79/79 khớp policy nguồn đã rà, gồm cả những tên phải để Food ID trống |
| Bộ chọn USDA trong trình duyệt | 79/79 tên, {len(ui['selections'])} lượt xác nhận FDC cụ thể; không chặn hoặc giả lập HTTP |
| Hồ sơ FooDB theo dạng | 113/113 API khớp nội dung và checksum; nhóm không đủ bằng chứng vẫn giữ trạng thái đó |
| So sánh dạng qua giao diện | Garlic raw ↔ garlic powder: 30 hợp chất chung, API thật; không biến thành khẳng định về lượng, khả năng thay thế hoặc dị ứng |
| Hồ sơ nhãn/công thức/quy trình bổ sung | 13/13 đã chọn trên UI, giữ đúng nhãn reported / input total / process |
| USDA đầy đủ phục vụ trên app | Checksum khớp bản đã rà: 136 FDC, 9.485 dòng dinh dưỡng, 289 khẩu phần |
| Công thức đã lưu có Lime | Hai dòng qua API giữ CKI-0040 và không tiếp tục trả Food 53 |
| Desktop / mobile | Không lỗi JavaScript trong lượt kiểm bộ chọn; không tràn ngang ở viewport 390 × 844 |

## Kết quả gợi ý theo từng nguyên liệu

Với tài khoản demo có hồ sơ dị ứng đã xác nhận là danh sách trống: **37 tên trả gợi ý, 42 tên chưa có cạnh thay thế chiều ra**. Đã kiểm trạng thái ghép nguồn của **66 ứng viên** được trả về. Đây là kiểm tra định danh nguồn, không xác nhận mọi tỷ lệ hoặc ngữ cảnh nấu của cạnh cũ.

Mapping nguồn được quản lý đủ 79 tên, có các mức khác nhau: 30 tên tự nhận Food ID FooDB; 52 tên có lựa chọn dạng FooDB; 70 tên có lựa chọn FDC. Tên chung vẫn phải chọn đúng dạng/sản phẩm. Các hỗn hợp có công thức riêng; sốt cô vẫn cần gram thành phẩm. Không cộng các nhóm giao nhau thành độ phủ giả.

Graph đang chạy còn có nhãn legacy như `Flax egg (1 tbsp ground flax + 3 tbsp water)` hoặc `Soy sauce + pinch salt`. Không tự coi hỗn hợp muối là hỗn hợp lime, không tạo Food ID cho nhãn chưa khớp, không tự thêm hay đảo chiều cạnh để làm đủ số gợi ý. Các quan hệ hiện có được giữ nguyên. Bảng 79 dòng ghi riêng kết quả mapping và trạng thái có/không có gợi ý.

## Dị ứng và phạm vi tài khoản kiểm thử

Tài khoản `testuser` giữ nguyên các ràng buộc mè, trứng và đậu nành. Gửi danh sách ràng buộc trống trong request không xóa các ràng buộc đã lưu. Với tài khoản này, 37 tên có cạnh bị giữ gợi ý vì bằng chứng dị ứng ứng viên chưa đủ; 42 tên không có cạnh. Một phép thử butter thêm dairy ghi nhận cả ứng viên bị chặn và ứng viên bị giữ vì thiếu bằng chứng. Không dùng số liệu FooDB/USDA để suy ra an toàn dị ứng.

Tài khoản fixture `chef_minh` ban đầu chưa có danh sách dị ứng được lưu rõ ràng, nên backend trả `allergen_profile_unavailable`. Để kiểm nhánh không ràng buộc, đã xác nhận danh sách trống qua PUT settings bình thường cho **riêng tài khoản demo này**. Không xóa dị ứng của testuser, không sửa dữ liệu dị ứng của nguyên liệu, không bỏ guard backend. Tiến trình nấu đang có được giữ nguyên.

## Ảnh thật và giới hạn nhận diện

Đã dùng bốn ảnh có sẵn: tỏi, cà chua, chanh vàng và gạo. Kiểm trong browser các ảnh đơn và thêm chế độ nhiều vật thể cho ảnh cà chua. Ảnh tỏi qua YOLO trả box thật; sau xác nhận có gợi ý Garlic powder/Shallot, rồi mở được dữ liệu nguồn.

Ba lượt ảnh đơn cà chua/chanh/gạo đều đưa đúng nguyên liệu vào bước review của UI. Các checkbox ban đầu chưa được chọn; không có request gợi ý graph trước thao tác xác nhận. Sau xác nhận, API gợi ý trả 200. Không thử camera vật lý.

Raw API của ảnh gạo còn trả nhãn lemon/kiwi cùng rice, nhưng chế độ một nguyên liệu trên UI đưa rice để review. Ảnh cà chua nhiều vật thể còn có **carrot nhận nhầm**, ở trạng thái chưa chọn. Vì vậy không tuyên bố bộ nhận diện đúng tuyệt đối; bước người dùng xác nhận/chỉnh tên vẫn cần giữ. Đây là giới hạn nhận diện đã quan sát, được ghi trong JSON và ảnh chụp, không che bằng mapping nguồn.

## Những sửa đổi đi kèm deployment

- Gỡ tự gán lime chung vào Key lime Food 53; giữ đối chiếu đúng loài.
- Giữ nghĩa all-purpose, phân biệt unsalted tops, ngữ cảnh tỏi đã nấu/phủ định; không lấy preparation raw chung chung làm chứng cứ dạng thực phẩm.
- Đọc lại mapping theo policy hiện tại khi trả công thức đã lưu, tránh Food ID cũ đi vòng qua rule.
- Bổ sung proxy có xác thực và giới hạn ID cho hồ sơ FooDB theo dạng.
- Đánh dấu GTIN nguồn thiếu chữ số, giữ nguyên dữ liệu thay vì đoán thêm số.
- Sửa hồ sơ bổ sung đi theo tên tham chiếu đang xem; chọn một tên mới không giữ lựa chọn profile của tên trước.

Không backfill toàn bộ database; mapping hiện dùng từ catalog versioned trong backend/frontend. Không thay HGAT, mô hình nhận diện hay các cạnh gợi ý hiện có. Initial frontend build bị hủy khi Docker quá tải; app phục hồi trước khi thử lại với một worker và giới hạn heap. Các lượt build sau qua kiểm tra và container cuối healthy.

## Tệp bằng chứng

- [79 định danh API + hồ sơ USDA live](live-identities-79.json)
- [79 tên và 110 lựa chọn qua UI](live-ui-79.json)
- [113 hồ sơ dạng FooDB](live-forms-113.json), [so sánh dạng trên UI](live-ui-form-evidence.json)
- [13 hồ sơ bổ sung qua UI](live-ui-supplemental-13.json)
- [79 kết quả graph không ràng buộc](live-substitutions-unrestricted-79.json), [graph với ràng buộc lưu sẵn](live-substitutions-79.json)
- [Ảnh qua UI và bước xác nhận](live-photo-ui-review.json), [raw API ảnh](live-real-photos.json)
- [Lime trong công thức đã lưu](live-recipe-lime-read.json)
- [Image và health cuối](deployment-after.json), [bản cuộn được giữ lại](deployment-concurrent-scroll.json)

Các dữ liệu nguồn đã được rà độc lập với archive ở [lượt kiểm độ tin cậy trước](../source-integrity-audit-20261231/README.md). Log build và token đăng nhập được giữ riêng trong thư mục private, không đưa vào báo cáo.
'''
    (OUT/'README.md').write_text(report,encoding='utf-8')
    print(json.dumps({k:v for k,v in receipt.items() if k not in {'deployment','artifacts'}},ensure_ascii=True))


if __name__=='__main__':main()
