"""Publish auditable row-level evidence without credentials or full source copies."""
import collections
import csv
import datetime
import hashlib
import html
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/ingredient-policy-acceptance-20270101'
PRIVATE = ROOT / '.local-demo-20261231/private/ingredient-policy-20270101'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def csv_file(name, rows):
    with (OUT / name).open('w', encoding='utf-8-sig', newline='') as output:
        writer = csv.DictWriter(output, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    sys.path.insert(0, str(ROOT / 'chefkix-ai-service'))
    from src.ingredient_policy import catalog, ingredient_evidence
    cat = catalog()
    build = read(OUT / 'catalog-build.json')
    live = read(OUT / 'live-acceptance.json')
    pairs = read(OUT / 'live-pairs-145.json')
    seed = read(OUT / 'seed-79-before-after.json')
    grid = read(OUT / 'coverage-grid-before-after.json')
    matched = read(OUT / 'matched-8-before-after.json')
    ui = read(OUT / 'live-ui-acceptance.json')
    assessed = read(OUT / 'live-ingredients-all.json')
    assessed_by_name = {r['candidate'].strip().lower(): r for r in assessed}
    mapping = {r['name']: r for r in read(ROOT / 'output/source-integrity-audit-20261231/coverage-after.json')['rows']}
    relation_rows = []
    for pair in pairs:
        guide = pair['live']['guidance']
        evidence = ingredient_evidence(pair['candidate'])
        relation_rows.append({
            'original': pair['original'], 'candidate': pair['candidate'],
            'candidate_kind': evidence['kind'],
            'intrinsic_allergen_groups': '; '.join(evidence['intrinsicGroups']),
            'uncertain_groups': '; '.join(evidence['uncertainGroups']),
            'legacy_graph_ratio_unverified': pair.get('legacyRatio'),
            'guide_ids': '; '.join(pair['guideIds']),
            'source_review': pair['reviewStatus'],
            'has_conditional_numeric_reference': any(g['ratioStatus'] == 'verified_reference' for g in guide.get('sourceGuides', [])),
            'ratio_status_in_100g_no_step_probe': guide['ratioStatus'],
            'method_status': guide['methodStatus'],
            'amount_in_100g_no_step_probe': guide['amount'],
            'method_in_no_step_probe': guide['method'],
            'applicable_to_current_probe': guide['applicableToCurrentStep'],
            'auto_apply': guide['canAutoApply'],
            'cooking_source_urls': '; '.join(s['url'] for s in guide['sources']),
            'allergen_source_urls': '; '.join(cat['sources'][key]['url'] for key in evidence['sourceRefs']),
            'limitations': '; '.join(guide['notes']) or 'Chưa có hướng dẫn thay thế chính xác trong các nguồn đã rà; fallback chưa xác minh.',
            'http_passed': pair['http'] == 200 and not pair['errors'],
        })
    csv_file('doi-chieu-145-cap.csv', relation_rows)
    ingredient_rows = []
    for row in assessed:
        a = row['allergenAssessment']
        e = a['evidence']
        ingredient_rows.append({
            'name': row['candidate'], 'canonical_name': e.get('canonicalName'),
            'chefkix_id': e.get('chefkixId'), 'review_kind': e['kind'],
            'intrinsic_groups': '; '.join(e['intrinsicGroups']),
            'uncertain_groups': '; '.join(e['uncertainGroups']),
            'declared_components': '; '.join(cat['records'].get(e.get('canonicalName'), {}).get('components', [])),
            'saved_profile': 'sesame; eggs; soybeans', 'decision_for_saved_profile': a['decision'],
            'reason': a['reasonCode'], 'scope': a['scope'], 'cross_contact': a['crossContactStatus'],
            'source_urls': '; '.join(s['url'] for s in a['sources']),
        })
    csv_file('doi-chieu-236-ten.csv', ingredient_rows)
    seed_rows = []
    for row in seed['rows']:
        name = row['name']
        e = ingredient_evidence(name)
        a = assessed_by_name[name]['allergenAssessment']
        m = mapping[name]
        seed_rows.append({
            'name': name, 'chefkix_id': e.get('chefkixId'), 'allergen_kind': e['kind'],
            'intrinsic_groups': '; '.join(e['intrinsicGroups']),
            'allergen_result_saved_profile': a['decision'], 'allergen_reason': a['reasonCode'],
            'foodb_direct_food_id': m.get('foodbAfter'),
            'foodb_positive_form_ids': '; '.join(map(str, m.get('foodbPositiveFormIds', []))),
            'usda_status': m['usdaStatus'], 'usda_auto_id': m.get('usdaAutomaticId'),
            'usda_reference_ids': '; '.join(map(str, m.get('usdaCandidateIds', []))),
            'usda_recipe': json.dumps(m.get('usdaRecipe'), ensure_ascii=False) if m.get('usdaRecipe') else '',
            'graph_before': row['before']['status'], 'graph_after': row['after']['status'],
            'accepted_after': '; '.join(c['alternative'] for c in row['after'].get('candidates', [])),
            'withheld_after': row['after'].get('withheldCount', 0),
            'blocked_after': row['after'].get('blockedCount', 0),
            'allergen_sources': '; '.join(cat['sources'][key]['url'] for key in e['sourceRefs']),
            'mapping_scope': 'Dạng hoặc sản phẩm cần chọn giữ nguyên yêu cầu chọn; không suy diễn mật độ hay tỷ lệ hỗn hợp.',
        })
    csv_file('doi-chieu-79-seed.csv', seed_rows)
    source_rows = []
    for source in read(OUT / 'source-retrieval.json'):
        source_rows.append({
            'id': source['id'], 'title': source['title'], 'url': source['url'], 'role': source['role'],
            'http_capture': source.get('http'), 'capture_error': source.get('retrievalError', ''),
            'retrieved_at_utc': source.get('retrievedAtUtc'), 'capture_sha256': source.get('sha256', ''),
            'used_by_guides': '; '.join(g['id'] for g in cat['guides'] if g['sourceRef'] == source['id']),
            'note': source.get('note', ''),
        })
    csv_file('danh-muc-nguon.csv', source_rows)

    names = ['chefkix-local-latest-' + key for key in ['ai-service', 'chefkix', 'frontend']]
    inspected = json.loads(subprocess.check_output(['docker', 'inspect', *names]))
    runtime = [{'name': c['Name'], 'imageId': c['Image'], 'tag': c['Config']['Image'],
                'status': c['State']['Status'], 'health': c['State'].get('Health', {}).get('Status')}
               for c in inspected]
    assert all(c['status'] == 'running' and c['health'] == 'healthy' for c in runtime)
    deployed_hash = subprocess.check_output(['docker', 'exec', names[0], 'sha256sum', '/app/src/data/ingredient-policy-v1.json'], text=True).split()[0]
    expected_hash = sha(ROOT / 'chefkix-ai-service/src/data/ingredient-policy-v1.json')
    assert deployed_hash == expected_hash == build['catalogSha256']
    asset = 'chefkix-fe/public/data/usda-source-details-v1.json'
    asset_hashes = {repo: sha(ROOT / repo / 'public/data/usda-source-details-v1.json')
                    for repo in ['chefkix-fe', '.local-demo-20261231/chefkix-fe']}
    assert set(asset_hashes.values()) == {'0b2ae3a6b2db1c772cafd5e478c62210d162292cbdac0a8a64415a0a638b8027'}
    assert len(relation_rows) == 145 and len(ingredient_rows) == 236 and len(seed_rows) == 79
    before_nodes = read(OUT / 'graph-before.json')
    assert len(before_nodes) == 229 and sum(len(r.get('substitutions') or []) for r in before_nodes) == 145
    assert live['scanCandidatesAccepted'] + live['scanCandidatesBlocked'] + live['scanCandidatesWithheld'] == 145
    backend_log = (PRIVATE / 'backend-build.log').read_text(encoding='utf-8')
    ai_log = (PRIVATE / 'ai-final-regression.log').read_text(encoding='utf-8')
    assert 'Tests run: 29, Failures: 0, Errors: 0, Skipped: 0' in backend_log
    assert '54 passed' in ai_log
    active_step_tests = read(PRIVATE / 'frontend-active-step-tests.json')
    assert active_step_tests['numPassedTests'] == 6 and active_step_tests['numFailedTests'] == 0
    engine_hashes = {}
    for relative in ['src/ingredient_policy.py', 'src/allergen_safety.py']:
        deployed = subprocess.check_output(['docker', 'exec', names[0], 'sha256sum', '/app/' + relative], text=True).split()[0]
        source = ROOT / 'chefkix-ai-service' / relative
        local = ROOT / '.local-demo-20261231/chefkix-ai-service' / relative
        assert deployed == sha(local)
        assert source.read_text(encoding='utf-8') == local.read_text(encoding='utf-8')
        engine_hashes[relative] = deployed
    receipt = {
        'completedAtUtc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'catalogVersion': cat['version'], 'catalogSha256': deployed_hash,
        'runtime': runtime, 'rowsExported': {'pairs': 145, 'ingredientNames': 236, 'canonicalSeed': 79},
        'pairsWithConditionalSource': sum(bool(p['guide_ids']) for p in relation_rows),
        'pairsWithConditionalNumericSource': sum(p['has_conditional_numeric_reference'] for p in relation_rows),
        'pairsWithSourceMethod': sum(p['method_status'] == 'verified_reference' for p in relation_rows),
        'liveNoStepGuidanceStatuses': dict(collections.Counter(p['live']['guidance']['status'] for p in pairs)),
        'aiRegressionPassed': 54, 'backendTargetedPassed': 29, 'frontendTargetedPassed': 3,
        'frontendSelectedStepAndActiveStepGuardsPassed': 12,
        'frontendGuardScope': '6 mounted discovery checks including selected/active step mismatch; 6 active-choice checks. Remaining tests in that file were not selected.',
        'deployedAiEngineSha256': engine_hashes,
        'frontendProductionBuild': 'passed compilation, lint and type checks',
        'livePairPolicyChecks': 145, 'liveNameChecks': 236, 'liveGraphRootChecks': 107,
        'liveUiPhotos': sum(r.get('passed') is True for r in ui['scan']),
        'liveCookUiPassed': ui['cook'].get('passed', False),
        'liveUiPageErrors': ui['pageErrors'], 'usdaAssetSha256': asset_hashes,
        'profileOrCookingChoicesMutated': False, 'databaseBackfill': False,
        'infrastructureConfigurationChanged': False,
        'infrastructureRestored': ['existing keycloak', 'existing kafka', 'existing typesense'],
        'concurrentFrontend': 'The final policy image includes the existing reference-editor, compact USDA, hidden Cook FooDB and dialog scroll changes; selected-step context and source-copy corrections were added without replacing those changes.',
        'historical624Replay': 'Pending original raw file; explicitly deferred by user.',
        'limits': ['Ingredient-source classification is not product/lot/cross-contact proof.',
                   'No clinical safety-superiority claim.',
                   'A conditional source is not a verified ratio for every cooking context.',
                   'No new graph substitution edges were invented.'],
    }
    write('verification.json', receipt)

    # Searchable review table: all rows and source links are embedded, no service needed.
    panels = []
    for key, title, rows, columns in [
        ('pairs', '145 cặp thay thế', relation_rows, ['original', 'candidate', 'source_review', 'ratio_status_in_100g_no_step_probe', 'amount_in_100g_no_step_probe', 'method_in_no_step_probe', 'limitations', 'cooking_source_urls']),
        ('seed', '79 nguyên liệu seed', seed_rows, ['name', 'allergen_kind', 'intrinsic_groups', 'allergen_result_saved_profile', 'foodb_direct_food_id', 'usda_status', 'usda_reference_ids', 'graph_before', 'graph_after', 'accepted_after', 'allergen_sources']),
        ('all', '236 tên đang dùng', ingredient_rows, ['name', 'review_kind', 'intrinsic_groups', 'uncertain_groups', 'declared_components', 'decision_for_saved_profile', 'reason', 'scope', 'source_urls']),
        ('sources', 'Danh mục nguồn', source_rows, ['id', 'title', 'role', 'http_capture', 'used_by_guides', 'url', 'note']),
    ]:
        def cell(value):
            text = str(value if value is not None else '')
            if text.startswith('https://'):
                return '<br>'.join(f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(url)}</a>' for url in text.split('; '))
            return html.escape(text)
        header = ''.join('<th>' + html.escape(column) + '</th>' for column in columns)
        body = ''.join('<tr>' + ''.join('<td>' + cell(row[column]) + '</td>' for column in columns) + '</tr>' for row in rows)
        panels.append(f'<section id="{key}" class="panel"><h2>{title}</h2><div class="table"><table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div></section>')
    page = '''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ChefKix · Đối chiếu rule nguyên liệu</title>
<style>body{font:15px/1.55 system-ui,sans-serif;background:#faf8f4;color:#29251f;margin:0}main{max-width:1500px;margin:auto;padding:24px}h1{font-size:28px}p{max-width:1000px}nav{display:flex;gap:8px;flex-wrap:wrap;margin:20px 0}button,input{font:inherit;padding:10px 14px;border:1px solid #bfb6a7;border-radius:8px;background:white}button{cursor:pointer}button.active{background:#355b45;color:white}input{width:min(600px,85%)}.notice{padding:16px;background:#fff1d9;border-left:4px solid #ab6719;border-radius:4px}.table{overflow:auto;max-height:72vh;border:1px solid #ddd}table{border-collapse:collapse;background:white;width:100%;font-size:13px}td,th{padding:12px;text-align:left;vertical-align:top;border-bottom:1px solid #ddd;min-width:125px;max-width:360px;overflow-wrap:anywhere}th{position:sticky;top:0;background:#e7ede8}tr:nth-child(even){background:#fafbf9}a{color:#275f91}.panel{display:none}.panel.active{display:block}small{color:#695f52}</style>
<main><h1>ChefKix · Kiểm từng nguyên liệu và cặp thay thế</h1>
<p>Đã đối chiếu 79 seed, 236 tên và 145 cạnh đang lưu. Bảng cặp thay thế dùng phép thử 100 g, chưa có bước nấu: số hiển thị có thể chỉ là tham chiếu có điều kiện hoặc fallback.</p>
<p class="notice"><strong>32/145 cặp có nguồn tham chiếu có điều kiện.</strong> Không có nghĩa cả 32 đều có tỷ lệ số hoặc đã phù hợp với bước đang nấu. Các cặp còn lại giữ fallback chưa xác minh. Đối chiếu dị ứng chỉ xét nguồn thành phần đã khai báo; nhãn sản phẩm và tiếp xúc chéo chưa được xác minh.</p>
<nav><button data-panel="pairs">145 cặp</button><button data-panel="seed">79 seed</button><button data-panel="all">236 tên</button><button data-panel="sources">Nguồn</button></nav>
<input id="search" aria-label="Tìm tên, nguồn, trạng thái" placeholder="Tìm: honey, unknown, fallback, NDSU…"><p id="count"></p>''' + ''.join(panels) + '''<p><a href="README.md">Báo cáo nghiệm thu</a> · <a href="DOAN_DUA_VAO_BAO_CAO.md">Đoạn đưa vào báo cáo</a> · <a href="doi-chieu-145-cap.csv">CSV 145 cặp</a> · <a href="doi-chieu-79-seed.csv">CSV 79 seed</a></p><small>Ảnh thử dùng file ảnh thật; chưa nghiệm thu camera vật lý. Bộ 624 ứng viên gốc đang chờ file.</small></main>
<script>let active='pairs';function filter(){let n=0;const q=document.getElementById('search').value.toLowerCase();document.querySelectorAll('#'+active+' tbody tr').forEach(r=>{r.hidden=!r.textContent.toLowerCase().includes(q);if(!r.hidden)n++});document.getElementById('count').textContent=n+' dòng đang hiển thị'}function select(key){active=key;document.querySelectorAll('.panel').forEach(p=>p.classList.toggle('active',p.id===key));document.querySelectorAll('button[data-panel]').forEach(b=>b.classList.toggle('active',b.dataset.panel===key));filter()}document.querySelectorAll('button[data-panel]').forEach(b=>b.addEventListener('click',()=>select(b.dataset.panel)));document.getElementById('search').addEventListener('input',filter);select(active)</script></html>'''
    (OUT / 'doi-chieu.html').write_text(page, encoding='utf-8')
    unknown_reduction = 100 * grid['unknownReduction'] / grid['before']['unknown']
    lines = f'''Đã triển khai bộ rule dùng chung cho scan và Cook Now trên [app local](http://localhost:3300). Catalog `{cat['version']}`, SHA-256 `{deployed_hash}`.

**Phần đã nghiệm thu**

| Phạm vi | Kết quả |
|---|---|
| Nguyên liệu | 79 seed, 236 tên hiện có được rà và có trạng thái rõ |
| Cặp đang lưu | 145/145 có kết quả policy và trạng thái lượng dùng/cách dùng |
| Nguồn nấu ăn | {receipt['pairsWithConditionalSource']}/145 cặp có nguồn có điều kiện; {receipt['pairsWithConditionalNumericSource']} cặp có tham chiếu số; {receipt['pairsWithSourceMethod']} cặp có phương pháp tham chiếu |
| Hồ sơ mè/trứng/đậu nành, toàn bộ graph | {live['scanCandidatesAccepted']} ứng viên trả về, {live['scanCandidatesBlocked']} chặn xung đột, {live['scanCandidatesWithheld']} giữ vì thiếu căn cứ; tổng 145 |
| Kiểm API | 145 cặp, 236 tên, 107 gốc có cạnh, không lỗi assertion |
| Kiểm hồi quy | AI 54 pass; Java 29 pass; frontend policy 3 pass, guard bước 12 pass; build sản phẩm qua biên dịch/lint/typecheck |
| Giao diện | {receipt['liveUiPhotos']}/4 ảnh thật pass; Cook Now: {str(receipt['liveCookUiPassed']).lower()}; lỗi JavaScript: {len(ui['pageErrors'])} |

Từng dòng có thể tìm trong [bảng đối chiếu](doi-chieu.html), hoặc mở CSV [79 seed](doi-chieu-79-seed.csv), [236 tên](doi-chieu-236-ten.csv), [145 cặp](doi-chieu-145-cap.csv). Bảng 79 seed giữ cả trạng thái FooDB/USDA đã rà trước đó, yêu cầu chọn dạng/sản phẩm và kết quả graph trước/sau.

**Luồng đang chạy**

Scan: ảnh → YOLO và màn hình người dùng xác nhận tên → graph sản phẩm lấy ứng viên → backend đọc hồ sơ đã lưu → policy chung đánh giá `blocked`, `unknown`, `allow_bounded` → chỉ ứng viên qua phạm vi đối chiếu được trả về. Gửi danh sách dị ứng trống không xóa hồ sơ đã lưu.

Cook Now: thông tin nguyên liệu, bước nấu và đồ đang có → các lớp kiểm ngữ cảnh/pantry đang có → cùng policy trong AI backend → trả kết quả. Thẻ Cook Now và scan gọi endpoint backend chung để hiển thị lượng dùng, cách dùng, nguồn và giới hạn. HGAT không được đưa vào luồng này.

Rule nấu ăn giữ riêng `ratioStatus` và `methodStatus`. Chỉ tính từ tỷ lệ nguồn khi khớp dạng, đơn vị và ngữ cảnh. Khi chưa có tỷ lệ nguồn, dùng tỷ lệ graph cũ; cặp đã đăng ký nhưng thiếu tỷ lệ cũ mới dùng heuristic 1:1 cùng đơn vị. Mọi fallback đều ghi **chưa xác minh**, không tự áp dụng. Không đổi số quả/tép sang g hoặc ml, không đoán mật độ, hiệu suất cô đặc hoặc tỷ lệ phối trộn. Cặp chưa đăng ký không nhận fallback đại trà.

Ví dụ Honey → Agave nectar có tham chiếu của [America’s Test Kitchen](https://www.americastestkitchen.com/how-tos/6464-using-agave-nectar-in-place-of-honey-in-baking) cho **light agave trong bánh nướng**; nguồn này không thiết lập tỷ lệ số. Tỷ lệ graph 1:1 vẫn được ghi là fallback, không gắn nhãn tỷ lệ đã xác minh cho sốt gà hoặc mọi món khác.

**Thay đổi đo được**

Trên cùng 79 truy vấn và cùng hồ sơ mè/trứng/đậu nành: ứng viên giữ vì thiếu căn cứ **{seed['beforeWithheld']} → {seed['afterWithheld']}**, ứng viên chặn **{seed['beforeBlocked']} → {seed['afterBlocked']}**, ứng viên trả về **{seed['beforeAccepted']} → {seed['afterAccepted']}**. Trong 37 nguyên liệu có cạnh, {seed['afterStatuses'].get('recommendations',0)} có gợi ý, {seed['afterStatuses'].get('constraint_evidence_incomplete',0)} còn thiếu căn cứ, {seed['afterStatuses'].get('no_candidates_after_filter',0)} không còn ứng viên sau lọc. 42 nguyên liệu không có cạnh vẫn được trả trạng thái không có cạnh. Đây là kết quả triển khai gồm cả sửa lớp đọc graph; không phải bộ 624 hoặc đo an toàn lâm sàng. Xem [receipt 79 trước/sau](seed-79-before-after.json).

Lưới chẩn đoán cùng tên đầu vào gồm 236 tên × 15 hồ sơ = 3.540 ô. `unknown` **2.706 → 1.158**, giảm {unknown_reduction:.1f}% tương đối. Trong 84 dòng bị chặn cũ, 82 vẫn bị chặn; hai tên công thức hạt lanh + nước được sửa lỗi nhận nhầm chữ “egg” thành trứng động vật. Tổng chặn mới là {grid['after']['blocked']}; không có chuyển trạng thái chặn nào khác ngoài hai sửa nhận diện đã ghi rõ. Các tên và rule đã được rà trước nên lưới này chỉ đo độ phủ triển khai, không phải tập nhãn độc lập và không phải tỷ lệ chính xác y khoa. Xem [lưới chi tiết](coverage-grid-before-after.json).

Cùng 8 ca đã có, 24 tên ứng viên được phát lại với cùng ràng buộc: trước {matched['before']}, sau {matched['after']}. Hai endpoint policy trả kết quả giống nhau trong 8/8 ca; không có tên xung đột đã gắn nhãn trong bộ chẩn đoán lọt qua. Điều này xác nhận tính nhất quán và không chứng minh ưu thế an toàn của Cook Now so với raw AI. Không gọi lại model để tạo một bộ ứng viên khác rồi so sánh trực tiếp.

Bộ raw `allergen_benchmark_v2_raw_responses.json` gồm 624 ứng viên chưa có trong workspace. Theo trả lời của bạn, phần này chờ file; **chưa thay số 442/624 bằng bất kỳ số mới nào**. [Quy trình phát lại](QUY_TRINH_PHAT_LAI_624.md) yêu cầu giữ cùng output gốc, cùng hồ sơ, cùng bước và các lớp lọc như nhau.

**Nguồn và giới hạn**

Danh mục nguồn và lần truy cập ở [CSV nguồn](danh-muc-nguon.csv), [receipt tải nguồn](source-retrieval.json). FDA/FSA dùng để định nghĩa nhóm dị ứng; FARE bổ sung ví dụ nguồn thành phần; nguồn university extension và nhà sản xuất hỗ trợ hướng dẫn nấu cụ thể. Chúng không chứng minh sản phẩm đang cầm, lô hàng hay dây chuyền không có dị nguyên. 58/236 tên phụ thuộc dạng/công thức sản phẩm vẫn giữ điều kiện; 21 tên hỗn hợp truyền nhóm dị ứng từ thành phần được liệt kê; 157 tên là phân loại nguồn nguyên liệu đơn. Mọi trường hợp vẫn có `crossContactStatus=unknown`. Yêu cầu xác minh tiếp xúc chéo nghiêm ngặt trả `unknown`.

34/38 nguồn có HTTP 200 trong lần lưu bằng command line; FDA, tài liệu Massachusetts và UMN đã được tham khảo qua web dù lần lưu HTTP không thành công. Một nguồn Health Unit tìm kiếm trả 404 và không được dùng làm rule xác minh. Báo cáo không gán checksum nội dung cho nguồn không tải được. Cần giữ phạm vi của từng hướng dẫn, nhất là quy tắc riêng cho sản phẩm Kikkoman/Madhava và dạng starch/flour.

Đã sửa lớp đọc alias Goat meat/Lamb: Lamb không còn bị coi là tự thay Goat meat. Không sửa DB. Định danh loài đối chiếu tài liệu [USDA FSIS](https://www.govinfo.gov/content/pkg/GOVPUB-A110-PURL-gpo19083/pdf/GOVPUB-A110-PURL-gpo19083.pdf).

Kiểm UI phát hiện và sửa thêm hai lỗi: gợi ý cho bước được chọn trước đây lấy nhầm mô tả bước đang đứng; parser cũ thấy chữ `egg` trong hai tên công thức hạt lanh + nước rồi chặn như trứng động vật. Bản sửa chỉ áp dụng cho hai tên công thức đã rà, không loại chữ `egg` trong mọi hỗn hợp. Hỗn hợp có trứng thật vẫn bị chặn, dị ứng hạt lanh và yêu cầu tiếp xúc chéo vẫn được đối chiếu. Công thức tham khảo [Bob’s Red Mill](https://www.bobsredmill.com/recipes/how-to-make/flaxseed-meal-egg-replacer). Một lần Cook Now trước sửa đã abstain hợp lệ; có [receipt trước sửa](cook-before-flax-correction.json), không coi lần không hiện thẻ đó là đã nghiệm thu thẻ nguồn.

**Triển khai và phạm vi kiểm**

Backend và AI đang chạy image rule mới; frontend giữ cả bản cập nhật `reference-editor` từ công việc đồng thời, đồng thời thêm sửa ngữ cảnh và lời hiển thị nguồn. Các thay đổi USDA gọn, ẩn FooDB ở Cook Now và cuộn danh sách nguyên liệu được giữ. Image/hash thực tế ở [verification.json](verification.json). Ba dịch vụ hạ tầng local đã dừng được khởi động lại; không đổi cấu hình/image hạ tầng và không backfill DB. Asset USDA giữ SHA `{next(iter(asset_hashes.values()))}`.

Ảnh nghiệm thu: [scan desktop](scan-garlic-desktop.png), [scan mobile](scan-garlic-mobile.png), [Cook Now desktop](cook-now-desktop.png), [Cook Now mobile](cook-now-mobile.png). Kiểm ảnh dùng file thật và không mock HTTP; chưa kiểm camera vật lý. Không bấm dùng nguyên liệu thay thế, không chuyển bước/hoàn tất phiên nấu; tiến độ được đối chiếu trước/sau. Nhận diện ảnh vẫn có thể sai và phải qua màn hình xác nhận tên. [Receipt UI](live-ui-acceptance.json).

Mã chính: `chefkix-ai-service/src/ingredient_policy.py`, catalog `src/data/ingredient-policy-v1.json`, gateway/controller `IngredientPolicyGateway`/`IngredientPolicyController` bên Java, `BackendIngredientPolicy.tsx` và `CookSwapSummary.tsx` bên frontend. Các script kiểm và sinh báo cáo ở `chefkix-monolith/tools/ingredients/`.
'''
    (OUT / 'README.md').write_text(lines, encoding='utf-8')
    print(json.dumps({k: v for k, v in receipt.items() if k not in {'runtime', 'limits'}}, ensure_ascii=True))


if __name__ == '__main__':
    main()
