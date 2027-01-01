"""Append separately scoped, primary-source guide records (never source-free ratios)."""
import json
import pathlib

PATH=pathlib.Path(__file__).with_name('ingredient-policy-reviewed.json')


def main():
    d=json.loads(PATH.read_text(encoding='utf-8'))
    def source(key,title,url,role):d['sources'][key]={'title':title,'url':url,'role':role}
    source('fare-substitutes','FARE — How to Use Substitutes for Common Food Allergens','https://www.foodallergy.org/sites/default/files/2025-06/Substitutes%20for%20Common%20Food%20Allergens%201%201.pdf','named ingredient-source alternatives, with product-label and other-allergen cautions')
    source('osu-eggs','Oregon State University Extension — Nutritious Alternatives to Eggs','https://extension.oregonstate.edu/sites/extd8/files/documents/9371/growingmar-aprfinalweb.pdf','March–April 2023, egg-function alternatives')
    source('madhava','Madhava Foods — FAQs','https://www.madhavafoods.com/pages/faqs','manufacturer-specific coconut sugar replacement; not an agave/honey ratio')
    source('bob-arrowroot','Bob’s Red Mill — Arrowroot, Cornstarch, Tapioca Powder','https://www.bobsredmill.com/articles/arrowroot-cornstarch-tapioca-powder-more-what-are-the-different-types-of-starches','starch replacement; numeric 1:1 confirmation in manufacturer Q&A')
    source('bob-arrowroot-qa','Bob’s Red Mill — Arrowroot Q&A','https://www.bobsredmill.com/_dynamic?action=blitz%2Finclude%2Fdynamic&index=2296959842','manufacturer reply confirming cornstarch/arrowroot 1:1; limited to starch role')
    source('mccormick-pepper','McCormick — Flavor Story: Pure Ground Black Pepper','https://www.mccormick.com/blogs/how-to/flavor-story-pure-ground-black-pepper','white pepper alternative, no measured ratio')
    source('atk-pepper','America’s Test Kitchen — Substituting Black Pepper for White Pepper','https://www.americastestkitchen.com/how-tos/9291-substituting-black-pepper-for-white-pepper','small-dose stir-fry comparison, large-dose soup not interchangeable')
    source('atk-yogurt','America’s Test Kitchen — Substituting Greek Yogurt for Sour Cream','https://www.americastestkitchen.com/how-tos/9647-substituting-greek-yogurt-for-sour-cream-in-recipes','whole-fat Greek yogurt in biscuits/cold sauce; hot sauce can split')
    source('kikkoman-tamari','Kikkoman USA — Soy Sauce Marinades','https://kikkomanusa.com/soy-sauce-marinades/','1:1 only for the listed Kikkoman product line')
    source('kab-heavy','King Arthur Baking — Heavy cream substitute','https://www.kingarthurbaking.com/blog/2025/11/17/heavy-cream-substitute','unsweetened coconut cream option; not the milk/butter emulsion’s 75% ratio')
    source('psu-substitutes','Penn State Extension — Ingredient Substitutions in a Pinch','https://extension.psu.edu/ingredient-substitutions-in-a-pinch','specific substitutions; does not validate every graph edge')
    source('mit-tofu','MIT Dining — Chicken Cutlets + Tofu','https://dh.mit.edu/recipes/868/','separately prepared tofu option; no raw-chicken conversion')
    source('va-turkey','US Department of Veterans Affairs — Rosemary Chicken Salad Sandwiches','https://www.nutrition.va.gov/NUTRITION/docs/Recipes/MainDishes/Rosemary-Chicken-Salad-Sandwiches2020.pdf','leftover cooked turkey instead of cooked chicken in this salad')
    source('ky-cake','University of Kentucky Extension — Carrot or Zucchini Cake','https://allen.ca.uky.edu/sites/allen.ca.uky.edu/files/2025%20Fair%20Showcase%20book%20FINAL.pdf#page=67','one shredded-vegetable cake variation; no general swap')
    source('vt-sweet-potato','Virginia Cooperative Extension — Sweet Potatoes','https://ext.vt.edu/content/pubs_ext_vt_edu/en/HNFE/HNFE-320/HNFE-320-6/HNFE-320-6.html','sweet potato salad example, preparation differs')
    source('mass-pear','Massachusetts Good Food Project — Apple Crisp','https://www.mass.gov/doc/apple-crisp-0/download#page=2','sliced pear option within this crisp recipe')
    source('umn-apple','University of Minnesota — Banana Pancakes','https://reallifegoodfood.umn.edu/print/pdf/node/1246#page=2','apple variation in the named pancake recipe')
    def add(key,originals,candidates,src,contexts,note,**fields):
        row={'id':key,'originals':originals,'candidates':candidates,'sourceRef':src,'contexts':contexts,
             'ratioStatus':'not_established','methodStatus':'not_established','note':note,'noteVi':note,**fields}
        d['guides']=[g for g in d['guides'] if g['id']!=key]+[row]
    def measured(key,originals,candidates,src,contexts,note,a=1,u='cup',b=1,v='cup',**extra):
        add(key,originals,candidates,src,contexts,note,ratioStatus='verified_reference',inputAmount=a,inputUnit=u,outputAmount=b,outputUnit=v,**extra)
    measured('butter-coconut-baking',['butter'],['coconut oil'],'kab-dairy',['baking'],'Chỉ cho bột bánh, vỏ bánh hoặc bánh mì; khác vị và kết cấu.')
    measured('milk-almond-baking',['milk'],['almond milk'],'kab-dairy',['baking'],'Sữa thực vật nguyên vị, không đường; cần khớp loại sữa trong công thức.',requiredForm='unsweetened')
    measured('milk-oat-baking',['milk'],['oat milk'],'kab-dairy',['baking'],'Hướng dẫn chung cho sữa thực vật nguyên vị không đường, không phải hồ sơ nhãn hàng.',requiredForm='unsweetened')
    measured('milk-coconut-baking',['milk'],['coconut milk'],'kab-dairy',['baking'],'Phải là sữa dừa đóng hộp đã lắc đều, không phải nước dừa.',requiredForm='canned')
    add('cream-coconut-option',['heavy cream'],['coconut cream'],'kab-heavy',['baking'],'Chọn coconut cream không đường; bài không xác nhận tỷ lệ số riêng cho lựa chọn này.')
    add('yogurt-coconut-option',['greek yogurt'],['coconut yogurt'],'fare-substitutes',['baking','cold_sauce'],'Nguồn nêu yogurt thực vật thay yogurt sữa; không xác nhận riêng độ đặc của Greek yogurt hay tỷ lệ.')
    add('sourcream-greek-option',['sour cream'],['greek yogurt'],'atk-yogurt',['baking','cold_sauce'],'Dùng Greek yogurt nguyên béo; không dùng kết quả thử nguội để suy ra phù hợp sốt nóng.')
    measured('sugar-coconut-manufacturer',['sugar'],['coconut sugar'],'madhava',['baking'],'Tham chiếu của Madhava cho coconut sugar; chưa xác nhận sản phẩm user đang có.',requiredForm='madhava')
    measured('cornstarch-arrowroot',['cornstarch'],['arrowroot powder'],'bob-arrowroot-qa',['cooked_sauce'],'Chỉ vai trò tinh bột làm đặc; không đổi thành bột mì hay hỗn hợp bột.',a=1,u='tbsp',b=1,v='tbsp')
    measured('soy-kikkoman-tamari',['soy sauce'],['tamari'],'kikkoman-tamari',['seasoning','cold_sauce','cooked_sauce'],'Tỷ lệ của các sản phẩm Kikkoman được liệt kê; generic tamari không tự được xác nhận cùng sản phẩm.',a=1,u='tbsp',b=1,v='tbsp',requiredForm='kikkoman_pair_confirmed')
    add('black-white-pepper',['black pepper'],['white pepper'],'mccormick-pepper',['seasoning'],'Có lựa chọn thay vị; nguồn không công bố tỷ lệ đo.')
    add('white-black-pepper',['white pepper'],['black pepper'],'atk-pepper',['seasoning'],'Chỉ thử ở lượng nhỏ; món dùng nhiều tiêu trắng có khác vị rõ, không xác nhận thay ngang toàn cục.')
    measured('egg-aquafaba',['eggs','egg'],['aquafaba (3 tbsp)','aquafaba'],'osu-eggs',['baking','whipping'],'Phải là nước từ đậu gà theo nguồn; không mặc định mọi nước đậu giống nhau.',a=1,u='egg',b=3,v='tbsp',requiredForm='chickpea')
    add('chicken-tofu-example',['chicken'],['tofu'],'mit-tofu',['side'],'Ví dụ dùng đậu phụ chế biến riêng; chưa xác nhận lượng hay thời gian thay gà sống.')
    add('chicken-turkey-salad',['chicken'],['turkey'],'va-turkey',['cold_sauce'],'Chỉ là salad với thịt đã chín; không suy ra cùng thời gian nấu thịt sống.')
    add('carrot-zucchini-cake',['carrot'],['zucchini'],'ky-cake',['baking'],'Ví dụ bánh với bí ngòi bào; chỉ tham chiếu công thức riêng, không gán tỷ lệ toàn cục.')
    add('potato-sweet-potato-salad',['potato'],['sweet potato'],'vt-sweet-potato',['cold_sauce'],'Ví dụ salad khoai lang; cần cách chuẩn bị riêng, chưa có quy đổi cho mọi món.')
    add('apple-pear-crisp',['apple'],['pear'],'mass-pear',['baking'],'Lê thái lát dùng trong công thức crisp đã nêu; không coi khối lượng quả là tương đương.')
    add('banana-apple-pancake',['banana'],['apple'],'umn-apple',['baking'],'Biến thể trái cây trong pancake; không thay đổi độ chín hoặc lượng theo suy đoán.')
    # Additional eight-case diagnostic ingredients, not new graph edges.
    measured('egg-banana-baking',['egg','eggs'],['mashed banana'],'fare-substitutes',['baking'],'Thay một quả trứng trong bột bánh; có thể có vị chuối.',a=1,u='egg',b=0.25,v='cup')
    add('egg-applesauce-baking',['egg','eggs'],['applesauce'],'fare-substitutes',['baking'],'Nguồn cần applesauce không đường kèm baking powder; không coi applesauce đơn độc là cùng công thức.')
    for name in ['rice milk','soy milk','mashed banana','whole milk','whole egg','roasted peanuts','half and half']:
        if name not in d['singleIngredients']:d['singleIngredients'].append(name)
    d['groupMembers']['milk']+=['whole milk','half and half']
    d['groupMembers']['eggs']+=['whole egg']
    d['groupMembers']['peanuts']+=['roasted peanuts']
    d['aliases']['mashed banana']='banana'
    methods={
        'garlic-small-clove-powder': ('Use garlic powder as the seasoning alternative for a small fresh clove.', 'Dùng bột tỏi làm gia vị thay cho tép tỏi tươi nhỏ theo lượng tham chiếu.'),
        'ginger-grated-ground': ('Use powdered ginger as the alternative to grated fresh ginger; flavour differs.', 'Dùng gừng bột thay phần gừng tươi đã bào theo lượng tham chiếu; hương vị khác.'),
        'breadcrumbs-cracker-crumbs': ('Use crushed cracker crumbs rather than whole crackers.', 'Dùng vụn bánh cracker đã nghiền, không dùng bánh nguyên để đo.'),
        'buttermilk-plain-yogurt': ('Use plain yogurt in place of the buttermilk in the recipe.', 'Dùng sữa chua nguyên vị thay phần buttermilk theo tham chiếu.'),
        'butter-coconut-baking': ('Use coconut oil for the butter in the listed bread, pastry or cake applications.', 'Dùng dầu dừa thay phần bơ trong các ứng dụng bánh mì, vỏ bánh hoặc bánh ngọt đã nêu.'),
        'milk-almond-baking': ('Use unflavoured, unsweetened plant milk in the baking milk role.', 'Dùng sữa thực vật nguyên vị, không đường cho phần sữa trong bột bánh.'),
        'milk-oat-baking': ('Use unflavoured, unsweetened plant milk in the baking milk role.', 'Dùng sữa thực vật nguyên vị, không đường cho phần sữa trong bột bánh.'),
        'milk-coconut-baking': ('Use well-shaken canned coconut milk in the named baking applications.', 'Dùng sữa dừa đóng hộp đã lắc đều trong các ứng dụng bánh được nguồn nêu.'),
        'cream-coconut-option': ('Choose unsweetened coconut cream as the plant-based cream option.', 'Chọn coconut cream không đường làm lựa chọn kem thực vật.'),
        'yogurt-coconut-option': ('Choose coconut-milk yogurt as a milk-yogurt alternative and check its ingredients.', 'Chọn yogurt từ sữa dừa làm lựa chọn thay yogurt sữa và kiểm tra thành phần.'),
        'sourcream-greek-option': ('Choose whole-fat Greek yogurt; the source warns that high heat can split it.', 'Chọn Greek yogurt nguyên béo; nguồn cảnh báo nhiệt cao có thể làm tách hỗn hợp.'),
        'honey-light-agave-baking': ('Use light agave in the tested baking role; amber agave is not recommended.', 'Dùng agave nhạt màu cho vai trò làm bánh được nguồn thử; không dùng kết quả này cho agave màu hổ phách.'),
        'black-white-pepper': ('White pepper is an alternative seasoning; taste and appearance differ.', 'Tiêu trắng là lựa chọn gia vị thay thế; vị và màu sẽ khác.'),
        'white-black-pepper': ('Limit this reference to small seasoning amounts; the soup test had a noticeable flavour difference.', 'Chỉ tham chiếu cho lượng gia vị nhỏ; thử nghiệm súp dùng nhiều có khác vị rõ.'),
        'sugar-coconut-manufacturer': ('Use the manufacturer’s coconut sugar in its refined-sugar role.', 'Dùng coconut sugar của nhà sản xuất trong vai trò thay đường tinh luyện theo hướng dẫn hãng.'),
        'egg-banana-baking': ('Use mashed banana in the egg role in baking; expect banana flavour.', 'Dùng chuối nghiền cho vai trò trứng trong bột bánh; có thể có vị chuối.'),
    }
    for guide in d['guides']:
        if guide['id'] in methods:
            guide['methodStatus']='verified_reference'
            guide['method'],guide['methodVi']=methods[guide['id']]
    for key in d['groupMembers']: d['groupMembers'][key]=sorted(set(d['groupMembers'][key]))
    for key in ['fare-wheat','fare-nuts','fare-fish']:
        d['sources'][key]['url']=d['sources'][key]['url'].replace('/living-food-allergy/','/living-food-allergies/')
    d['sources']['umn-apple']['url']='https://reallifegoodfood.umn.edu/breakfast/banana-pancakes'
    d['ingredientSourceRefs']={name:['fare-substitutes'] for name in ['rice milk','soy milk','almond milk','coconut milk','cashew milk','oat milk','coconut yogurt','sunflower seed butter','soy butter','tahini','almond butter','applesauce','mashed banana','flax eggs','flax egg (1 tbsp ground flax + 3 tbsp water)']}
    # EU's declarable oat category must not become a claim that every oat item
    # contains contaminating gluten. Product-level evidence is still required.
    oat_names=['oats','rolled oats','oat flour','oat bran','oatmeal']
    d['groupMembers']['cereals_gluten']=[n for n in d['groupMembers']['cereals_gluten'] if n not in oat_names]
    d['specificEvidenceNeeds']={n:['cereals_gluten'] for n in oat_names}
    for key in d['sources']:
        if key not in d['guideSearchSources'] and d['sources'][key]['role'].find('source categor')<0 and not key.startswith(('fare-','fda','fsa')):
            d['guideSearchSources'].append(key)
    PATH.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Reviewed primary-source guides updated; source-specific conditions retained.')


if __name__=='__main__':main()
