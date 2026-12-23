"""Shared product catalogue. Recipe entries are output, count, then input quantities."""
GOODS = {
    'mortar':'Mortar','glass':'Glass','vial':'Glass vial','pane':'Windowpane','steel':'Steel',
    'copper_bar':'Copper bar','silver_bar':'Silver bar','gold_bar':'Gold bar','wire':'Copper wire',
    'nails':'Nails','sword':'Sword','armor':'Leather armour','steel_armor':'Steel armour',
    'rope':'Rope','cloth_sack':'Woven sack','tyre':'Rubber tyre','candle':'Candle',
    'fertilizer':'Fertilizer','flour':'Flour','bread':'Bread','baked_potato':'Baked potato',
    'cooked_meat':'Cooked meat','stew':'Stew','boiled_eggs':'Boiled eggs','cake':'Cake',
    'meat_pie':'Meat pie','honey_cake':'Honey cake','beer':'Beer','mead':'Mead','vodka':'Vodka',
    'ale':'Ale','herbs':'Herbs','joint':'Joint','medicine':'Medicine','bandage':'Bandages',
    'petrol':'Petrol','plastic':'Plastic','arrows':'Arrows','clothing':'Clothing',
    'blanket':'Blanket','lamp':'Lamp','soap':'Soap','extract':'Medicinal extract','acid':'Acid',
    'waste':'Manure','spoiled':'Spoiled food','pillow':'Pillow','battery':'Battery'}
DRINKS = ('beer','mead','vodka','ale')
DISHES = ('bread','baked_potato','cooked_meat','stew','boiled_eggs','cake','meat_pie','honey_cake')
TANKS = {'Iron tank':1200,'Steel tank':3600}
# Earlier IDs stay stable for saves and scripted demos.
NEW = ('Workbench','Mill','Oven','Brewery','Glass furnace','Tailoring','Apothecary',
       'Salvage','Machine shop','Refinery','Butcher table','Petrol engine')
EXTRA = {
 'Kitchen':[('baked_potato',1,dict(potato=1)),('cooked_meat',1,dict(meat=1)),
            ('stew',2,dict(meat=1,potato=1,water=1)),('boiled_eggs',2,dict(eggs=2,water=1)),
            ('cake',2,dict(eggs=1,milk=1,flour=1)),('meat_pie',2,dict(meat=1,grain=1)),
            ('honey_cake',2,dict(honey=1,grain=1))],
 'Stonecutter':[('mortar',4,dict(limestone=1,sand=1,water=1))],
 'Kiln':[('brick',8,dict(clay=3,firewood=1))],
 'Smelter':[(k+'_bar',1,{k+'_ore':2}) for k in ('copper','silver','gold')]+[('steel',1,dict(iron_bar=1,coal=1))],
 'Loom':[('fabric',2,dict(wool=3))],
 'Smithy':[(k,1,dict(iron_bar=2,lumber=1)) for k in ('axe','pickaxe','shovel','hoe','sledgehammer')]+[
     ('nails',8,dict(iron_bar=1)),('sword',1,dict(steel=2)),('steel_armor',1,dict(steel=4))],
 'Workbench':[('rope',2,dict(hemp=3)),('cloth_sack',1,dict(hemp=2)),('cloth_sack',1,dict(fabric=2)),
      ('bucket',1,dict(lumber=2,iron_bar=1)),('candle',2,dict(fat=1)),('arrows',6,dict(lumber=1,feathers=2)),
      ('pillow',1,dict(feathers=3,fabric=1)),('lamp',1,dict(glass=1,iron_bar=1)),
      ('soap',2,dict(fat=1,water=1))]+[('fertilizer',2,{k:2}) for k in ('bones','tusks','corn','potato','grain','spoiled','waste')],
 'Mill':[('flour',2,dict(grain=2)),('flour',2,dict(corn=2))],
 'Oven':[('bread',2,dict(flour=2,water=1))],
 'Brewery':[('beer',4,dict(grain=2,water=3)),('mead',4,dict(honey=2,water=3)),
            ('vodka',4,dict(potato=2,water=3)),('ale',5,dict(grain=2,honey=1,water=3))],
 'Glass furnace':[('glass',2,dict(sand=3)),('vial',3,dict(glass=1)),('pane',1,dict(glass=1))],
 'Tailoring':[('clothing',1,dict(fabric=2)),('blanket',1,dict(fabric=3)),('armor',1,dict(leather=3))],
 'Apothecary':[('bandage',3,dict(fabric=1)),('medicine',1,dict(smoke=1,water=1,vial=1)),
               ('medicine',1,dict(herbs=2,water=1)),('joint',2,dict(smoke=1))],
 'Salvage':[('iron_bar',1,{k:1}) for k in ('axe','pickaxe','sledgehammer','shovel','hoe')]+[
     ('fabric',1,dict(clothing=1)),('steel',1,dict(sword=1)),('leather',1,dict(armor=1))],
 'Machine shop':[('wire',4,dict(copper_bar=1)),('tyre',1,dict(rubber=3,iron_bar=1))],
 'Refinery':[('petrol',4,dict(crude_oil=5)),('plastic',3,dict(crude_oil=5))],
 'Petrol engine':[('power',40,dict(petrol=1))],
 'Butcher table':[('meat',1,dict(deer_carcass=1))]
}

