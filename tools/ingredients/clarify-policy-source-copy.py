"""Distinguish stored edge sources from separately reviewed backend guidance."""
import json
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[3]
BACKUP = ROOT / '.local-demo-20261231/private/ingredient-policy-20270101/source-copy-before'
values = {
    'en': {
        'scanSubstitutionSourceUnavailable': 'No source is attached to this graph link. Any separately reviewed cooking guidance is shown in the amount and method section.',
        'scanSubstitutionGraphCaveat': 'Review each option’s ingredient-source check below. Product labels, cross-contact and suitability for this recipe still need checking.',
    },
    'vi': {
        'scanSubstitutionSourceUnavailable': 'Liên kết graph này chưa đính kèm nguồn. Hướng dẫn nấu được rà riêng, nếu có, nằm ở phần lượng dùng và cách dùng.',
        'scanSubstitutionGraphCaveat': 'Xem kết quả đối chiếu nguồn thành phần của từng lựa chọn bên dưới. Vẫn cần kiểm nhãn, tiếp xúc chéo và mức phù hợp với món đang nấu.',
    },
}
for repo in ['chefkix-fe', '.local-demo-20261231/chefkix-fe']:
    for locale, changes in values.items():
        target = ROOT / repo / 'messages' / (locale + '.json')
        text = target.read_text(encoding='utf-8')
        backup = BACKUP / target.relative_to(ROOT)
        backup.parent.mkdir(parents=True, exist_ok=True)
        if not backup.exists():
            shutil.copy2(target, backup)
        for key, value in changes.items():
            pattern = re.compile(r'("' + re.escape(key) + r'"\s*:\s*)"(?:[^"\\]|\\.)*"')
            text, count = pattern.subn(lambda m: m.group(1) + json.dumps(value, ensure_ascii=False), text)
            assert count == 1 or (count == 0 and repo == 'chefkix-fe'), (target, key, count)
        json.loads(text)
        target.write_text(text, encoding='utf-8')
print('Clarified existing scan copy in both checkouts, English and Vietnamese.')
