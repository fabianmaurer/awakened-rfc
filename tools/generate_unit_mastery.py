"""Generate military mastery techs, DLL data, and localized help.

Run after generators which change units/technologies. Preserves existing non-mastery tech IDs. Does not build the DLL or launch the game.
"""
from pathlib import Path
import copy
import re
import struct
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / 'Awakened RFC'
XML = MOD / 'Assets/XML'
LANGS = ('English', 'French', 'German', 'Italian', 'Spanish')
# Use each era's research scale to price comparable units together. Unique
# replacements normally use the default unit's band, even when their own
# research prerequisites differ.
MASTERY_COST_BANDS = (
    ('ANCIENT', 75, 'SCOUT WARRIOR'),
    ('ANCIENT', 125, 'ARCHER AXEMAN SPEARMAN CHARIOT CHO_UNIQUE'),
    ('CLASSICAL', 350, 'SWORDSMAN HORSE_ARCHER CATAPULT'),
    ('CLASSICAL', 450, 'WAR_ELEPHANT'),
    ('CLASSICAL', 700, 'EXPLORER TRIREME'),
    ('MEDIEVAL', 1100, 'LONGBOWMAN CROSSBOWMAN WAR_GALLEY'),
    ('MEDIEVAL', 1200, 'MACEMAN CARAVEL'),
    ('MEDIEVAL', 1500, 'PIKEMAN KNIGHT MUSKETMAN TREBUCHET CANNON'),
    ('RENAISSANCE', 1650, 'CUIRASSIER NETHERLANDS_OOSTINDIEVAARDER PRIVATEER FRIGATE'),
    ('RENAISSANCE', 2200, 'RIFLEMAN GRENADIER CAVALRY SHIP_OF_THE_LINE'),
    ('INDUSTRIAL', 2500, 'IRONCLAD'),
    ('INDUSTRIAL', 3300, 'AT_INFANTRY MACHINE_GUN ARTILLERY DESTROYER'),
    ('INDUSTRIAL', 3700, 'INFANTRY'),
    ('INDUSTRIAL', 4100, 'MARINE PARATROOPER TANK BATTLESHIP'),
    ('MODERN', 3500, 'SUBMARINE ATTACK_SUBMARINE'),
    ('MODERN', 4600, 'MECHANIZED_INFANTRY MODERN_ARMOR MOBILE_ARTILLERY MISSILE_CRUISER STEALTH_DESTROYER'),
    ('FUTURE', 12000, 'AUTONOMOUS_COMBAT_VEHICLE'),
    ('FUTURE', 16000, 'AUTONOMOUS_TANK'),
)

# Each advance has a title and one or more cumulative effects.
# A unit without a track fields its full standard equipment from the start.
TRACKS = {
    'ARCHER': [('Fire Arrows', ('SIEGE_DAMAGE', 2, 'FOREST_DOUBLE_DAMAGE', 20))],
    'LONGBOWMAN': [('Standardized War Bows', ('BATTLE_ACCURACY', 1))],
    'CROSSBOWMAN': [('Steel Prods', ('BATTLE_PENETRATION', 1))],
    'SPEARMAN': [('Standardized Shields', ('BATTLE_ARMOR', 1)),
                 ('Supporting Ranks', ('SUPPORT_ROW', 1))],
    'PIKEMAN': [('Supporting Ranks', ('SUPPORT_ROW', 1))],
    'SWORDSMAN': [('Reinforced Shields', ('BATTLE_ARMOR', 1))],
    'CHARIOT': [('Reinforced Axles', ('HEAL', 5))],
    'EGYPT_WARCHARIOT': [('Lightweight Chassis', ('BATTLE_REACH', 1))],
    'HORSE_ARCHER': [('Mounted Archery Formations', ('BATTLE_REACH', 1))],
    'KNIGHT': [('Fitted Barding', ('BATTLE_ARMOR', 1))],
    'BYZANTINE_CATAPHRACT': [('Fitted Barding', ('BATTLE_ARMOR', 1))],
    'CATAPULT': [('Calibrated Torsion Bundles', ('BATTLE_ACCURACY', 1)),
                 ('Reinforced Frames', ('BOMBARD', 4)),
                 ('Stone Shot Clusters', ('SPLASH', 25))],
    'TREBUCHET': [('Balanced Counterweights', ('BOMBARD', 4)),
                  ('Calibrated Slings', ('BATTLE_ACCURACY', 1))],
    'KOREAN_HWACHA': [('Grouped Rocket Volleys', ('SPLASH', 25))],
    'CANNON': [('Standardized Bores', ('BATTLE_ACCURACY', 1)),
               ('Fragmentation Munition', ('SPLASH', 50))],
    'ARTILLERY': [('Fragmentation Shells', ('SPLASH', 50)),
                  ('Standardized Range Tables', ('BATTLE_ACCURACY', 1))],
    'MOBILE_ARTILLERY': [('Fragmentation Shells', ('SPLASH', 50)),
                         ('Fire Control Systems', ('BATTLE_ACCURACY', 1))],
    'MUSKETMAN': [('Standardized Powder Charges', ('BATTLE_ACCURACY', 1))],
    'RIFLEMAN': [('Improved Rifle Sights', ('BATTLE_ACCURACY', 1))],
    'INFANTRY': [('Field Fortifications', ('BATTLE_COVER', 1))],
    'TANK': [('Sloped Armour', ('BATTLE_ARMOR', 1)),
             ('Armour-Piercing Shells', ('BATTLE_PENETRATION', 1))],
    'MODERN_ARMOR': [('Composite Armour', ('BATTLE_ARMOR', 1)),
                     ('Fire Control Systems', ('BATTLE_ACCURACY', 1))],
    'TRIREME': [('Reinforced Rams', ('COMBAT', 10))],
    'FRIGATE': [('Standardized Gun Carriages', ('BOMBARD', 4))],
    'BATTLESHIP': [('Central Fire Control', ('COMBAT', 10))],
}

STAT_EFFECTS = {
    # TXT_KEY_LAND_BATTLE_STAT_ARMOUR and TXT_KEY_LAND_BATTLE_STAT_PENETRATION
    'BATTLE_ARMOR': ('{n:+d} [ICON_ARMOUR]',) * len(LANGS),
    'BATTLE_PENETRATION': ('{n:+d} [ICON_PENETRATION]',) * len(LANGS),
    # TXT_KEY_LAND_BATTLE_PROFILE_ACCURACY, _COVER and _REACH
    'BATTLE_ACCURACY': tuple('{n:+d} ' + name for name in
                             ('Accuracy', 'Précision', 'Präzision', 'Precisione', 'Precisión')),
    'BATTLE_COVER': tuple('{n:+d} ' + name for name in
                          ('Cover', 'Couvert', 'Deckung', 'Copertura', 'Cobertura')),
    'BATTLE_REACH': tuple('{n:+d} ' + name for name in
                          ('Reach', 'Portée', 'Reichweite', 'Portata', 'Alcance')),
    # TXT_KEY_PROMOTION_BOMBARD_TEXT
    'BOMBARD': ('{n:+d}% City Bombard Damage', 'Dégâts bombardement {n:+d}%',
                '{n:+d}% Stadtbombardierungsschaden', '{n:+d}% di danno da bombardamento sulla città',
                '{n:+d}% al daño al cañonear ciudades'),
    # TXT_KEY_PROMOTION_STRENGTH_TEXT
    'COMBAT': ('{n:+d}% Strength', 'Puissance {n:+d}%', '{n:+d}% Stärke',
               '{n:+d}% di forza', '{n:+d}% a la fuerza'),
}

PHRASES = {
    'FOREST_DOUBLE_DAMAGE': '{n}% chance to deal double damage in forest terrain',
    'HEAL': '+{n} HP per turn while healing',
    'SIEGE_DAMAGE': '+{n} damage against siege weapons',
    'SPLASH': 'Deals {n}% splash damage to units next to the impact',
    'SUPPORT_ROW': 'Can attack from the second row',
}

GERMAN_TITLES = {
    'Armour-Piercing Shells': 'Panzerbrechende Granaten',
    'Balanced Counterweights': 'Ausbalancierte Gegengewichte',
    'Calibrated Slings': 'Kalibrierte Wurfschlingen',
    'Calibrated Torsion Bundles': 'Kalibrierte Torsionsbündel',
    'Central Fire Control': 'Zentrale Feuerleitung',
    'Composite Armour': 'Verbundpanzerung',
    'Field Fortifications': 'Feldbefestigungen',
    'Fire Arrows': 'Brandpfeile',
    'Fire Control Systems': 'Feuerleitsysteme',
    'Fitted Barding': 'Passgenaue Pferdepanzerung',
    'Fragmentation Munition': 'Splittermunition',
    'Fragmentation Shells': 'Splittergranaten',
    'Grouped Rocket Volleys': 'Gebündelte Raketensalven',
    'Improved Rifle Sights': 'Verbesserte Gewehrvisiere',
    'Lightweight Chassis': 'Leichtes Fahrgestell',
    'Mounted Archery Formations': 'Formationen für berittene Bogenschützen',
    'Reinforced Axles': 'Verstärkte Achsen',
    'Reinforced Frames': 'Verstärkte Rahmen',
    'Reinforced Rams': 'Verstärkte Rammsporne',
    'Reinforced Shields': 'Verstärkte Schilde',
    'Sloped Armour': 'Abgeschrägte Panzerung',
    'Standardized Bores': 'Einheitliche Kaliber',
    'Standardized Gun Carriages': 'Einheitliche Lafetten',
    'Standardized Powder Charges': 'Einheitliche Pulverladungen',
    'Standardized Range Tables': 'Einheitliche Schusstafeln',
    'Standardized Shields': 'Einheitliche Schilde',
    'Standardized War Bows': 'Einheitliche Kriegsbögen',
    'Steel Prods': 'Stahlbögen für Armbrüste',
    'Stone Shot Clusters': 'Streuladungen aus Steinkugeln',
    'Supporting Ranks': 'Unterstützung aus der zweiten Reihe',
}

# Stock German unit names for entries whose text is inherited from Civ IV.
GERMAN_UNIT_NAMES = {
    'ARCHER': 'Bogenschütze', 'LONGBOWMAN': 'Langbogenschütze',
    'CROSSBOWMAN': 'Armbrustschütze', 'SPEARMAN': 'Speerkämpfer',
    'PIKEMAN': 'Pikenier', 'SWORDSMAN': 'Schwertkämpfer', 'CHARIOT': 'Streitwagen',
    'EGYPT_WARCHARIOT': 'Kriegsstreitwagen', 'HORSE_ARCHER': 'Berittener Bogenschütze',
    'KNIGHT': 'Ritter', 'BYZANTINE_CATAPHRACT': 'Kataphrakt', 'CATAPULT': 'Katapult',
    'TREBUCHET': 'Tribok', 'KOREAN_HWACHA': "Hwach'a", 'CANNON': 'Kanone',
    'ARTILLERY': 'Artillerie', 'MOBILE_ARTILLERY': 'Mobile Artillerie',
    'MUSKETMAN': 'Musketier', 'RIFLEMAN': 'Schütze', 'INFANTRY': 'Infanterie',
    'TANK': 'Panzer', 'MODERN_ARMOR': 'Kampfpanzer', 'TRIREME': 'Trireme',
    'FRIGATE': 'Fregatte', 'BATTLESHIP': 'Kriegsschiff',
}

GERMAN_PHRASES = {
    'FOREST_DOUBLE_DAMAGE': '{n} % Chance auf doppelten Schaden im Wald',
    'HEAL': 'Heilt beim Ausruhen {n} zusätzliche Trefferpunkte pro Runde.',
    'SIEGE_DAMAGE': '+{n} Schaden gegen Belagerungswaffen',
    'SPLASH': 'Verursacht {n} % Flächenschaden an Einheiten neben dem Einschlag.',
    'SUPPORT_ROW': 'Kann aus der zweiten Reihe angreifen.',
}

IMPROVES = dict(zip(LANGS, (
    'Improves {unit}', 'Améliore {unit}', 'Verbessert {unit}',
    'Migliora {unit}', 'Mejora {unit}')))


def load(path):
    root = ET.parse(path).getroot()
    for e in root.iter():
        e.tag = e.tag.split('}')[-1]
    return root


def effects(reward):
    return list(zip(reward[::2], reward[1::2]))


def describe(reward, lang):
    phrases = GERMAN_PHRASES if lang == 'German' else PHRASES
    lines = []
    for effect, value in effects(reward):
        if effect in STAT_EFFECTS:
            template = STAT_EFFECTS[effect][LANGS.index(lang)]
        else:
            template = phrases[effect]
        lines.append(template.format(n=value))
    return lines


def write_mastery_tiles():
    """Small opaque UI backgrounds; native tech panels do not shrink this far."""
    directory = MOD / 'Assets/Art/Interface/Buttons/UnitMastery'
    directory.mkdir(parents=True, exist_ok=True)
    header = struct.pack('<4s31I', b'DDS ', 124, 0x100F, 32, 32, 128, 0, 0,
                         *([0] * 11), 32, 0x41, 0, 32,
                         0xFF0000, 0xFF00, 0xFF, 0xFF000000, 0x1000, 0, 0, 0, 0)
    for name, rgb in (('Complete', (75, 155, 80)), ('Researching', (65, 190, 215)),
                      ('Available', (80, 95, 155)), ('Unavailable', (155, 65, 60))):
        pixels = bytearray()
        for y in range(32):
            for x in range(32):
                delta = 45 if x == 0 or y == 0 else -65 if x == 31 or y == 31 else 0
                red, green, blue = (max(0, min(255, c + delta)) for c in rgb)
                pixels.extend((blue, green, red, 255))
        path = directory / (name + '.dds')
        content = header + pixels
        if not path.exists() or path.read_bytes() != content:
            path.write_bytes(content)


def main():
    write_mastery_tiles()
    units = load(XML / 'Units/CIV4UnitInfos.xml').findall('.//UnitInfo')
    default_units = {c.findtext('Type'): c.findtext('DefaultUnit').removeprefix('UNIT_')
                     for c in load(XML / 'Units/CIV4UnitClassInfos.xml').findall('.//UnitClassInfo')}
    prices = {unit: ('ERA_' + era, cost)
              for era, cost, units_in_band in MASTERY_COST_BANDS
              for unit in units_in_band.split()}
    unit_buttons = {art.findtext('Type'): art.findtext('Button')
                    for art in load(XML / 'Art/CIV4ArtDefines_Unit.xml').findall('.//UnitArtInfo')}
    tech_path = XML / 'Technologies/CIV4TechInfos.xml'
    original = tech_path.read_bytes().decode('utf-8')
    techs = {t.findtext('Type'): t for t in load(tech_path).findall('.//TechInfo')}
    unit_text = {}
    for path in (XML / 'Text').glob('*.xml'):
        for t in load(path).findall('.//TEXT'):
            key = t.findtext('Tag')
            if key:
                unit_text[key] = {lang: (t.find(lang).findtext('Text') or t.find(lang).text or '').strip()
                                  for lang in LANGS if t.find(lang) is not None}
    eligible = [u for u in units if u.findtext('Type')[5:] in TRACKS]
    missing = TRACKS.keys() - {u.findtext('Type')[5:] for u in eligible}
    if missing:
        raise ValueError('Unknown mastery unit: ' + ', '.join(sorted(missing)))
    original = re.sub(r'<TechInfo>\s*<Type>TECH_UNIT_MASTERY_.*?</TechInfo>\s*', '', original, flags=re.S)
    additions, texts, data = [], [], []
    max_y = max(int(t.findtext('iGridY', '-1')) for name, t in techs.items()
                if not name.startswith('TECH_UNIT_MASTERY_'))
    max_x = max(int(t.findtext('iGridX', '-1')) for name, t in techs.items()
                if not name.startswith('TECH_UNIT_MASTERY_'))
    columns = {}
    for u in eligible:
        name = u.findtext('Type')
        suffix = name[5:]
        tech_name = 'TECH_UNIT_MASTERY_' + suffix
        key = 'TXT_KEY_' + tech_name
        rewards = TRACKS[suffix]
        assert 1 <= len(rewards) <= 3
        # UnitInfo has no Button field: the engine obtains it from unit art.
        art_type = u.findtext('UnitMeshGroups/UnitMeshGroup/EarlyArtDefineTag')
        button = unit_buttons.get(art_type)
        if not button or not button.strip():
            raise ValueError('Missing mastery research icon for ' + name)
        prereqs = [u.findtext('PrereqTech')] + [t.text for t in u.findall('TechTypes/PrereqTech')]
        prereqs = list(dict.fromkeys(t for t in prereqs if t and t != 'NONE'))
        price = prices.get(suffix) or prices.get(default_units[u.findtext('Class')])
        if price is None:
            raise ValueError('Assign a mastery cost band for ' + name)
        era, base_cost = price
        x = max([1] + [int(techs[t].findtext('iGridX')) for t in prereqs])
        # Keep the section within the existing width and stack collisions.
        x = min(x, max_x)
        row = columns.get(x, 0)
        columns[x] = row + 1
        t = copy.deepcopy(techs['TECH_FUTURE_TECH'])
        values = {'Type': tech_name, 'Description': key, 'Civilopedia': key + '_PEDIA',
                  'Help': key + '_HELP', 'Strategy': key + '_PEDIA', 'iCost': str(base_cost),
                  'bDisable': '0', 'bRepeat': '1', 'bTrade': '0', 'bGoodyTech': '0',
                  'iHealth': '0', 'iHappiness': '0', 'iAsset': '0', 'iPower': '0',
                  'iAIWeight': '0', 'iAdvancedStartCost': '-1', 'iFirstFreeTechs': '0',
                  'iGridX': str(x), 'iGridY': str(max_y + 3 + row * 2),
                  'Era': era,
                  'Button': button, 'Quote': ''}
        for tag, value in values.items():
            t.find(tag).text = value
        for tag in ('OrPreReqs', 'AndPreReqs', 'Flavors'):
            t.find(tag).clear()
        for p in prereqs:
            ET.SubElement(t.find('AndPreReqs'), 'PrereqTech').text = p
        additions.append('\n'.join(line.rstrip() for line in ET.tostring(t, encoding='unicode').splitlines()).strip())
        names = unit_text.get(u.findtext('Description'), {}).copy()
        en = names.get('English') or suffix.replace('_', ' ').title()
        names['German'] = names.get('German') or GERMAN_UNIT_NAMES[suffix]
        stage_help = {lang: [] for lang in LANGS}
        for level, (title, reward) in enumerate(rewards, 1):
            titles = dict.fromkeys(LANGS, title)
            titles['German'] = GERMAN_TITLES[title]
            if level == 1:
                texts.append((key, titles))
            stage_key = '%s_%d' % (key, level)
            texts.append((stage_key, titles))
            details = {}
            for lang in LANGS:
                lines = [IMPROVES[lang].format(unit=names.get(lang) or en)]
                lines.extend('- ' + line for line in describe(reward, lang))
                details[lang] = '[NEWLINE]'.join(lines)
                stage_help[lang].append(titles[lang] + '[NEWLINE]' + details[lang])
            texts.append((stage_key + '_HELP', details))
            for effect, value in effects(reward):
                data.append('    {"%s", %d, MASTERY_%s, %d},' % (name, level, effect, value))
        texts.append((key + '_HELP', {
            lang: stage_help[lang][0].split('[NEWLINE]', 1)[1] for lang in LANGS}))
        texts.append((key + '_PEDIA', {
            lang: '[NEWLINE]'.join(stage_help[lang]) for lang in LANGS}))
    original = original.replace('</TechInfos>', '\n' + '\n'.join(additions) + '\n</TechInfos>')
    tech_path.write_bytes(original.encode('utf-8'))
    blocks = ['<?xml version="1.0" encoding="UTF-8"?>', '<Civ4GameText xmlns="http://www.firaxis.com">']
    for key, translations in texts:
        blocks.append('  <TEXT><Tag>%s</Tag>%s</TEXT>' % (key, ''.join(
            '<%s>%s</%s>' % (lang, escape(translations[lang]), lang) for lang in LANGS)))
    blocks.append('</Civ4GameText>')
    (XML / 'Text/CIV4GameText_UnitMastery.xml').write_bytes(('\n'.join(blocks) + '\n').encode('ascii', 'xmlcharrefreplace'))
    (MOD / 'CvGameCoreDLL/UnitMasteryData.inc').write_text(
        '// Generated by tools/generate_unit_mastery.py. Edit the generator.\n' + '\n'.join(data) + '\n', encoding='ascii')
    print('Generated %d military mastery tracks.' % len(eligible))


if __name__ == '__main__':
    main()
