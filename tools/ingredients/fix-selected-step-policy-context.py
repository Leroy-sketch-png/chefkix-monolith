"""Keep discovery/evidence context bound to the explicitly selected recipe step."""
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[3]
BACKUP = ROOT / '.local-demo-20261231/private/ingredient-policy-20270101/selected-step-before'
for repo in ['chefkix-fe', '.local-demo-20261231/chefkix-fe']:
    target = ROOT / repo / 'src/components/cooking/CookingSubstitutionButton.tsx'
    text = target.read_text(encoding='utf-8')
    previous = 'activeStepContext ?? stepContext'
    count = text.count(previous)
    if count:
        backup = BACKUP / target.relative_to(ROOT)
        backup.parent.mkdir(parents=True, exist_ok=True)
        if not backup.exists():
            shutil.copy2(target, backup)
        text = text.replace(previous, 'stepContext || activeStepContext')
        # Parentheses are needed when the existing expression adds ?? ''.
        text = text.replace("(stepContext || activeStepContext ?? '')", "(stepContext || activeStepContext || '')")
        target.write_text(text, encoding='utf-8')
    print(repo, 'selected-step references corrected:', count)

target = ROOT / '.local-demo-20261231/chefkix-fe/src/components/cooking/__tests__/cooking-substitution-feedback.test.tsx'
text = target.read_text(encoding='utf-8')
old = """\t\t\t\trecipeTitle='Gỏi cuốn'
\t\t\t\trecipeIngredients={['thịt heo xay', 'bắp cải']}
\t\t\t\tstepNumber={1}
\t\t\t\tactiveStepNumber={1}
\t\t\t\tstepContext='Trộn thịt heo xay với bắp cải.'
\t\t\t\tactiveStepContext='Trộn thịt heo xay với bắp cải.'"""
new = old.replace('activeStepNumber={1}', 'activeStepNumber={2}').replace("activeStepContext='Trộn thịt heo xay với bắp cải.'", "activeStepContext='Rửa rau thơm để cuốn.'")
if old in text:
    backup = BACKUP / target.relative_to(ROOT)
    backup.parent.mkdir(parents=True, exist_ok=True)
    if not backup.exists():
        shutil.copy2(target, backup)
    assert text.count(old) == 1
    text = text.replace(old, new)
    old_assert = "candidateSlate: [{ candidateId: 'graph:0', name: 'tofu' }],"
    assert text.count(old_assert) == 1
    text = text.replace(old_assert, old_assert + "\n\t\t\t\tcurrentStep: 'Trộn thịt heo xay với bắp cải.',")
    text = text.replace("renders a recipe-grounded ranked slate and requires an explicit stock tap", "ranks the selected recipe step when the active step differs and requires an explicit stock tap")
    target.write_text(text, encoding='utf-8')
print('Existing mounted discovery regression now covers selected-step/active-step mismatch.')
