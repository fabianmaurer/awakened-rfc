# Regional successions for the two XL starts. All plots use XL coordinates.
import cPickle as pickle

from CvPythonExtensions import *
import Popup
import Consts as con
import RFCUtils
import ScenarioGeography as geo
import Reporting

gc = CyGlobalContext()
utils = RFCUtils.RFCUtils()
localText = CyTranslator()
POPUP = 7630
_shown = set()
if Reporting.ENABLED:
    import GameObserver

# The normal major-slot births are replaced by the corresponding regional events.
MAJOR_BIRTHS = (con.iFrance, con.iSpain, con.iEngland, con.iGermany)

# New slots use existing leader art and AI personalities.
FACTIONS = {
    con.iOstrogoths: ('OSTROGOTHS', 'CHARLEMAGNE', u'Theoderic'),
    con.iVisigoths: ('VISIGOTHS', 'ISABELLA', u'Alaric II'),
    con.iVandals: ('VANDALS', 'HANNIBAL', u'Gunthamund'),
    con.iLombards: ('LOMBARDS', 'AUGUSTUS', u'Alboin'),
    con.iAlAndalus: ('AL_ANDALUS', 'SALADIN', u'Abd al-Rahman I'),
    con.iScotland: ('SCOTLAND', 'BOUDICA', u'Constantine II'),
    con.iAragon: ('ARAGON', 'ISABELLA', u'James I'),
}

# Each realm specifies a capital and optional secondary sites. A matched city
# within two plots can substitute for the exact location. Only capitals can be
# founded from scratch. Retired realms also cede their remaining local cities.
# Existing recipients marked False only take part while they are alive.
EVENTS = (
    (490, ((con.iFrance, True, ((89, 81, 'Paris'), (87, 83, 'Soissons'))),
           (con.iVisigoths, True, ((87, 77, 'Toulouse'), (82, 72, 'Toledo'), (85, 78, 'Bordeaux'))),
           (con.iOstrogoths, True, ((98, 75, 'Ravenna'), (97, 71, 'Rome'), (95, 76, 'Pavia'))),
           (con.iVandals, True, ((94, 63, 'Carthage'), (92, 63, 'Hippo Regius'), (94, 68, 'Caralis')))),
     ((con.iRome, (83, 79, 97, 85), (con.iFrance,)),
      (con.iRome, (76, 67, 93, 78), (con.iVisigoths,)),
      (con.iRome, (95, 68, 101, 81), (con.iOstrogoths,)),
      (con.iRome, (86, 58, 98, 68), (con.iVandals,)))),
    (535, ((con.iEasternRome, False, ((94, 63, 'Carthage'),)),),
     ((con.iVandals, (85, 59, 99, 66), (con.iEasternRome,)),)),
    (570, ((con.iLombards, True, ((95, 76, 'Pavia'), (96, 70, 'Benevento'))),
           (con.iEasternRome, False, ((98, 75, 'Ravenna'), (97, 71, 'Rome')))),
     ((con.iOstrogoths, (93, 69, 100, 79), (con.iLombards, con.iEasternRome)),)),
    (600, ((con.iEngland, True, ((85, 86, 'Winchester'),)),), ()),
    (705, ((con.iArabia, False, ((94, 63, 'Carthage'),)),),
     ((con.iVandals, (85, 59, 99, 66), (con.iArabia,)),)),
    (720, ((con.iSpain, True, ((80, 73, 'Oviedo'),)),
           (con.iAlAndalus, True, ((83, 68, 'Cordoba'), (82, 72, 'Toledo')))),
     ((con.iVisigoths, (77, 65, 90, 75), (con.iSpain, con.iAlAndalus)),)),
    (800, ((con.iFrance, True, ((89, 81, 'Paris'), (95, 83, 'Aachen'), (97, 82, 'Mainz'))),
           (con.iPapalState, False, ((97, 71, 'Rome'),))),
     ((con.iLombards, (93, 70, 99, 78), (con.iFrance, con.iPapalState)),)),
    (843, ((con.iFrance, True, ((89, 81, 'Paris'),)),
           (con.iGermany, True, ((100, 84, 'Frankfurt'), (97, 82, 'Mainz')))), ()),
    (925, ((con.iEngland, True, ((86, 87, 'London'), (85, 86, 'Winchester'))),
           (con.iScotland, True, ((84, 94, 'Scone'), (84, 92, 'Edinburgh')))), ()),
    (962, ((con.iGermany, True, ((100, 84, 'Frankfurt'),)),), ()),
    (1230, ((con.iSpain, True, ((82, 72, 'Toledo'),)),
            (con.iAragon, True, ((88, 72, 'Zaragoza'), (89, 72, 'Barcelona')))), ()),
)

EARLY_TECHS = (
    'AGRICULTURE', 'FISHING', 'THE_WHEEL', 'HUNTING', 'MINING',
    'ANIMAL_HUSBANDRY', 'ARCHERY', 'BRONZE_WORKING', 'IRON_WORKING',
    'MASONRY', 'POTTERY', 'WRITING', 'MATHEMATICS', 'CONSTRUCTION',
    'MYSTICISM', 'MONOTHEISM', 'MONARCHY', 'CODE_OF_LAWS',
    'JURISPRUDENCE', 'CURRENCY', 'SAILING', 'HORSEBACK_RIDING',
    'MOUNTED_WARFARE', 'MILITIA',
)
MEDIEVAL_TECHS = ('FEUDALISM', 'MACHINERY', 'ENGINEERING', 'THEOLOGY')
PERIOD_LABELS = {
    (490, con.iFrance): 'FRA_FRANKISH_REALM',
    (600, con.iEngland): 'ENG_ANGLO_SAXON',
    (720, con.iSpain): 'SPA_ASTURIAS',
    (843, con.iFrance): 'FRA_WEST_FRANCIA',
    (843, con.iGermany): 'GER_EAST_FRANCIA',
    (925, con.iEngland): 'ENG_KINGDOM',
    (962, con.iGermany): 'GER_HOLY_ROMAN',
    (1230, con.iSpain): 'SPA_CASTILE',
}


def enabled():
    return geo.base_profile_name() == 'Earth200x110' and gc.getGame().getStartTurn() <= geo.dateTurn(87)


def citySites(sites, cities, reserved):
    # Existing cities take priority. Reserve results across the entire event.
    for index, (x, y, name) in enumerate(sites):
        nearby = []
        for cx, cy in sorted(cities):
            distance = plotDistance(x, y, cx, cy)
            if (cx, cy) not in reserved and distance <= 2:
                nearby.append((distance, cx, cy))
        if nearby:
            unused, x, y = min(nearby)
        elif index == 0:
            world = gc.getMap()
            possible = []
            for cx in range(x - 2, x + 3):
                for cy in range(y - 2, y + 3):
                    plot = world.plot(cx, cy)
                    if plot.isWater() or plot.isImpassable() or (cx, cy) in reserved:
                        continue
                    if min([plotDistance(cx, cy, a, b) for a, b in reserved] or [99]) <= 2:
                        continue
                    possible.append((plotDistance(x, y, cx, cy), cx, cy))
            if not possible:
                continue
            unused, x, y = min(possible)
        else:
            continue
        reserved.add((x, y))
        yield x, y, index == 0, name


def makePlan(event):
    year, realms, retirements = event
    cities = {}
    for owner in range(con.iNumTotalPlayersB):
        player = gc.getPlayer(owner)
        if not player.isAlive():
            continue
        for city in playerCities(player):
            cities[(city.getX(), city.getY())] = owner

    plan, capitals = [], {}
    reserved = set()
    for target, found, sites in realms:
        if not found and not gc.getPlayer(target).isAlive():
            continue
        for x, y, isCapital, name in citySites(sites, cities, reserved):
            old = cities.get((x, y), -1)
            if old == -1 and not found:
                continue
            plan.append((target, x, y, old, isCapital and found, name))
            if isCapital:
                capitals[target] = (x, y)

    for source, (left, bottom, right, top), heirs in retirements:
        # An alternative only receives cities if it has an actual foothold.
        heirs = [heir for heir in heirs if heir in capitals]
        if not heirs:
            continue
        local = [pos for pos, owner in cities.items() if owner == source and
                 pos not in reserved and left <= pos[0] <= right and bottom <= pos[1] <= top]
        for x, y in sorted(local):
            target = min([(plotDistance(x, y, capitals[heir][0], capitals[heir][1]), heir)
                          for heir in heirs])[1]
            plan.append((target, x, y, source, False, ''))
            reserved.add((x, y))
    return plan


def playerCities(player):
    city, iterator = player.firstCity(False)
    while city:
        yield city
        city, iterator = player.nextCity(iterator, False)


def claims(plan):
    result = {}
    for target, x, y, old, capital, name in plan:
        if old < 0 or old == target or target in (con.iIndependent, con.iIndependent2):
            continue
        if not gc.getPlayer(old).isHuman() or gc.getPlayer(target).isHuman():
            continue
        city = gc.getMap().plot(x, y).getPlotCity()
        result.setdefault(old, {}).setdefault(target, []).append(city.getName())
    return result


def realmName(slot, year):
    label = PERIOD_LABELS.get((year, slot))
    if label is not None:
        return localText.getText('TXT_KEY_DN_' + label, ())
    if slot in FACTIONS:
        return localText.getText('TXT_KEY_REGIONAL_' + FACTIONS[slot][0], ())
    return gc.getPlayer(slot).getCivilizationShortDescription(0)


def showPending(argsList=None):
    game = gc.getGame()
    if not game.getScriptData() or game.isObserverAutoPlay():
        return
    owner = game.getActivePlayer()
    data = pickle.loads(game.getScriptData())
    for year, options in sorted(data.get('regionalOffers', {}).items()):
        entry = options.get(owner)
        if not entry or (owner, year) in _shown or not gc.getPlayer(owner).isHuman():
            continue
        available, chosen = entry
        if chosen is not None:
            continue
        popup = Popup.PyPopup(POPUP, EventContextTypes.EVENTCONTEXT_ALL)
        popup.setUserData((owner, year))
        popup.setHeaderString(localText.getText('TXT_KEY_REGIONAL_SUCCESSION', ()))
        popup.setBodyString(localText.getText('TXT_KEY_REGIONAL_CHOOSE', ()))
        for slot, names in available:
            popup.addButton(u'%s (%s)' % (realmName(slot, year), u', '.join(names)))
        popup.addButton(localText.getText('TXT_KEY_REGIONAL_STAY', ()))
        _shown.add((owner, year))
        popup.launch(False)


def beginChoice(argsList=None):
    pass


def applyChoice(playerID, userData, popupReturn):
    if not isinstance(userData, (tuple, list)) or len(userData) != 2:
        return
    owner, year = userData
    if owner != playerID:
        return
    game = gc.getGame()
    data = pickle.loads(game.getScriptData())
    offers = data.get('regionalOffers', {}).get(year, {})
    entry = offers.get(owner)
    if entry is None or entry[1] is not None:
        return
    options = entry[0]
    button = popupReturn.getButtonClicked()
    if button < 0 or button > len(options):
        return
    choice = -1
    if button < len(options):
        choice = options[button][0]
    offers[owner] = (options, choice)
    game.setScriptData(pickle.dumps(data))


def loaded(argsList):
    _shown.clear()
    showPending()


def initialize(slot, x, y, year):
    game = gc.getGame()
    player = gc.getPlayer(slot)
    if slot in FACTIONS and player.getCivilizationType() < 0:
        civ, leader, name = FACTIONS[slot]
        game.addPlayer(slot, gc.getInfoTypeForString('LEADER_' + leader),
                       gc.getInfoTypeForString('CIVILIZATION_' + civ))
        player = gc.getPlayer(slot)
        player.setName(name)
    player.setStartingPlot(gc.getMap().plot(x, y), False)
    techs = EARLY_TECHS
    if year >= 800:
        techs += MEDIEVAL_TECHS
    if year >= 1200:
        techs += ('GUILDS',)
    team = gc.getTeam(player.getTeam())
    for tech in techs:
        team.setHasTech(gc.getInfoTypeForString('TECH_' + tech), True, slot, False, False)
    player.setGold(max(player.getGold(), 90))
    civic = gc.getInfoTypeForString('CIVIC_MONARCHY')
    player.setCivics(gc.getCivicInfo(civic).getCivicOptionType(), civic)
    return player


def allocateControl(plan, offers):
    claimants = claims(plan)
    transfers = {}
    for target, x, y, old, capital, name in plan:
        if old >= 0 and old != target:
            transfers[old] = transfers.get(old, 0) + 1
    proposals = []
    for owner, options in sorted(claimants.items()):
        choices = sorted([(-len(names), slot) for slot, names in options.items()])
        dispossessed = transfers[owner] >= gc.getPlayer(owner).getNumCities()
        selected = offers.get(owner, ((), None))[1]
        if selected in options:
            proposals.append((not dispossessed, 0, -len(options[selected]), owner, selected))
        if dispossessed or selected in options:
            for count, slot in choices:
                proposals.append((False, 1, count, owner, slot))
    result, occupied = [], set()
    assigned = set()
    for partial, fallback, count, owner, slot in sorted(proposals):
        if owner not in assigned and slot not in occupied:
            result.append((owner, slot))
            assigned.add(owner)
            occupied.add(slot)
    return result


def execute(event, offers):
    year = event[0]
    plan = makePlan(event)
    game = gc.getGame()
    changes = allocateControl(plan, offers)
    started = set()
    game.beginBirthFlip()
    try:
        # Set up every new faction before a city transfer can trigger death or
        # diplomacy callbacks. Activate realms through their first city.
        for target, x, y, old, capital, name in plan:
            if capital and not gc.getPlayer(target).isAlive():
                initialize(target, x, y, year)
                started.add(target)
        for target, x, y, old, capital, name in plan:
            player = gc.getPlayer(target)
            if old == target:
                continue
            if old < 0:
                city = player.initCity(x, y)
                if city.isNone():
                    continue
                city.setName(name, False)
            else:
                utils.cultureManager((x, y), 75, target, old, False, False, True)
                utils.flipCity((x, y), False, False, target, [old])
                city = gc.getMap().plot(x, y).getPlotCity()
            city.setOccupationTimer(0)
            if target in started and not player.isAlive():
                player.verifyAlive()
            if target in started or capital:
                defender = 'ARCHER'
                if year >= 800:
                    defender = 'LONGBOWMAN'
                utils.makeUnit(gc.getInfoTypeForString('UNIT_' + defender), target, (x, y), 2)
        for target in sorted(started):
            player = gc.getPlayer(target)
            if not player.getNumCities():
                continue
            player.setPlayable(True)
            if player.getCapitalCity().isNone():
                player.findNewCapital()
            city = player.getCapitalCity()
            faith = 'CHRISTIANITY'
            if target == con.iAlAndalus and game.isReligionFounded(gc.getInfoTypeForString('RELIGION_ISLAM')):
                faith = 'ISLAM'
            religion = gc.getInfoTypeForString('RELIGION_' + faith)
            if game.isReligionFounded(religion):
                city.setHasReligion(religion, True, False, False)
                ritual = gc.getInfoTypeForString('CIVIC_STATE_RELIGION')
                player.setCivics(gc.getCivicInfo(ritual).getCivicOptionType(), ritual)
                player.setLastStateReligion(religion)
            for unit in ('SWORDSMAN', 'SPEARMAN', 'WORKER'):
                utils.makeUnit(gc.getInfoTypeForString('UNIT_' + unit), target,
                               (city.getX(), city.getY()), 1)
        if not game.isObserverAutoPlay():
            for old, target in changes:
                game.transferBirthControl(old, target)
    finally:
        game.endBirthFlip()
    if Reporting.ENABLED:
        for target in sorted(set([move[0] for move in plan])):
            GameObserver.record_mechanic('regional_succession', target, {
                'scheduled_year': year, 'founded': target in started,
                'cities': gc.getPlayer(target).getNumCities(),
                'transfers': [(move[1], move[2], move[3]) for move in plan
                              if move[0] == target and move[3] != target],
            })


def checkTurn(turn):
    if not enabled():
        return
    game = gc.getGame()
    year, previous, following = [game.getTurnYear(t) for t in (turn, turn - 1, turn + 1)]
    for event in EVENTS:
        date = event[0]
        if year < date <= following:
            data = pickle.loads(game.getScriptData())
            offers = data.setdefault('regionalOffers', {})
            if date not in offers:
                offers[date] = {}
                for owner, options in sorted(claims(makePlan(event)).items()):
                    offers[date][owner] = (sorted(options.items()), None)
                game.setScriptData(pickle.dumps(data))
                showPending()
        if previous < date <= year:
            data = pickle.loads(game.getScriptData())
            finished = data.setdefault('regionalSuccessions', [])
            if date in finished:
                continue
            offers = data.get('regionalOffers', {}).pop(date, {})
            finished.append(date)
            game.setScriptData(pickle.dumps(data))
            execute(event, offers)
