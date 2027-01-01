"""Extend the existing real-app browser checks with measured-quantity assertions."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
SCRIPTS=ROOT/'chefkix-fe/scripts'
old=(SCRIPTS/'verify-shared-allergen-ui.cjs').read_text(encoding='utf-8')
text=old.replace('allergen-shared-ui-20270101','deterministic-guidance-audit-20270101')
anchor="  await ghee.scrollIntoViewIfNeeded()"
addition="""  const measure=ghee.getByTestId('scan-substitution-measure')
  await measure.locator('summary').click()
  await measure.getByRole('textbox').fill('100')
  await measure.getByRole('combobox').first().selectOption('g')
  await measure.getByRole('combobox').last().selectOption('Season and mix into soup')
  await expect(ghee.getByTestId('backend-policy-amount')).toHaveText(/81\\.1 g/,{timeout:45000})
  row.amount100g=await ghee.getByTestId('backend-policy-amount').innerText()
  await measure.getByRole('textbox').fill('200')
  await expect(ghee.getByTestId('backend-policy-amount')).toHaveText(/162\\.2 g/,{timeout:45000})
  row.amount200g=await ghee.getByTestId('backend-policy-amount').innerText()
  row.quantityScales=true
"""
text=text.replace(anchor,addition+anchor,1)
anchor="  row.presentGroups=await summary.getByTestId('allergen-present-groups').innerText()"
addition="""  await expect(summary.getByTestId('cook-result-amount')).not.toHaveText(/Provide this step|No verified amount|Chưa có lượng/,{timeout:45000})
  row.amount=await summary.getByTestId('cook-result-amount').innerText()
  assert.match(row.amount,/\\d/)
  row.method=await summary.getByTestId('cook-result-method').innerText()
"""
text=text.replace(anchor,addition+anchor,1)
(SCRIPTS/'verify-deterministic-guidance-ui.cjs').write_text(text,encoding='utf-8')
photo=(SCRIPTS/'verify-shared-allergen-photo.cjs').read_text(encoding='utf-8').replace('allergen-shared-ui-20270101','deterministic-guidance-audit-20270101')
anchor="  await card.scrollIntoViewIfNeeded()"
addition="""  const ingredientCard=page.getByTestId('scan-graph-results').locator('li').filter({has:page.getByTestId('scan-substitution-measure')}).filter({hasText:/garlic powder/i}).first()
  const measure=ingredientCard.getByTestId('scan-substitution-measure')
  await measure.locator('summary').click()
  await measure.getByRole('textbox').fill('2')
  await measure.getByRole('combobox').first().selectOption('medium clove')
  await measure.getByRole('combobox').last().selectOption('Season and mix into soup')
  await expect(ingredientCard.getByTestId('backend-policy-amount')).toHaveText('0.5 tsp',{timeout:45000})
  result.measuredInput={quantity:2,unit:'medium clove',source:'user_entered_not_inferred_from_image'}
  result.amount=await ingredientCard.getByTestId('backend-policy-amount').innerText()
  result.amountHasSource=(await ingredientCard.getByTestId('backend-ingredient-policy').innerText()).includes('Sourced ratio')
  assert.equal(result.amountHasSource,true)
"""
photo=photo.replace(anchor,addition+anchor,1)
(SCRIPTS/'verify-deterministic-guidance-photo.cjs').write_text(photo,encoding='utf-8')
print('Prepared actual-photo and Cook Now browser checks with quantity scaling; no mocks or cooking-choice application.')
