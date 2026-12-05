"""External tributary treaties. Turn accounting and popup choices are synchronized."""
from CvPythonExtensions import *
import cPickle as pickle
import Popup
import Consts as con
import RFCUtils
from Reporting import ENABLED as REPORTING_ENABLED

gc = CyGlobalContext()
text = CyTranslator()
GOLD, MILITARY, FOOD, SLAVES = range(4)
TYPE_KEYS = ('TXT_KEY_TRIBUTE_GOLD', 'TXT_KEY_TRIBUTE_MILITARY',
             'TXT_KEY_TRIBUTE_FOOD', 'TXT_KEY_TRIBUTE_SLAVES')
NOTICE_POPUP = 7628
SUMMARY_POPUP = 7629
INTERVAL = 10
NOTICE = 2
EARLY_EXIT = 20
MILITARY_POP_PER_UNIT = 40
STATE_KEY = 'externalTribute'
REFUSAL_POWER_PERCENT = {
    AttitudeTypes.ATTITUDE_FURIOUS: 40,
    AttitudeTypes.ATTITUDE_ANNOYED: 50,
    AttitudeTypes.ATTITUDE_CAUTIOUS: 75,
    AttitudeTypes.ATTITUDE_PLEASED: 90,
    AttitudeTypes.ATTITUDE_FRIENDLY: 100,
}


def loadState():
    data = pickle.loads(gc.getGame().getScriptData())
    return data.get(STATE_KEY, {'treaties': {}, 'choices': {}, 'next': 0, 'last': -1})


def storeState(state):
    game = gc.getGame()
    data = pickle.loads(game.getScriptData())
    data[STATE_KEY] = state
    game.setScriptData(pickle.dumps(data))


def teamPlayers(team):
    return [gc.getPlayer(i) for i in range(gc.getMAX_CIV_PLAYERS())
            if gc.getPlayer(i).isAlive() and gc.getPlayer(i).getTeam() == team]


def representative(team):
    for player in teamPlayers(team):
        if player.isHuman():
            return player
    leader = gc.getTeam(team).getLeaderID()
    if leader >= 0 and gc.getPlayer(leader).isAlive():
        return gc.getPlayer(leader)
    return None


def cities(team):
    result = []
    for player in teamPlayers(team):
        city, iterator = player.firstCity(False)
        while city and not city.isNone():
            result.append(city)
            city, iterator = player.nextCity(iterator, False)
    return result


def military(team):
    result = []
    for player in teamPlayers(team):
        unit, iterator = player.firstUnit(False)
        while unit and not unit.isNone():
            if unit.canFight() and not unit.isDead():
                result.append(unit)
            unit, iterator = player.nextUnit(iterator, False)
    # Detach valuable civilian cargo or strip a garrison only when necessary.
    result.sort(key=lambda unit: (unit.plot().isCity() and unit.plot().getTeam() == team,
                                  unit.isCargo() or unit.getCargo() > 0,
                                  unit.getExperience(), unit.getOwner(), unit.getID()))
    return result


def cityKey(city):
    return (city.getOwner(), city.getID())


def hasSlavery(player):
    return player.isCivic(gc.getInfoTypeForString('CIVIC_SLAVERY'))


def choice(state, owner, kind, payload):
    token = state['next']
    state['next'] += 1
    state['choices'][token] = (owner, kind, gc.getGame().getGameTurn(), payload)
    return token


def showPopup(owner, token, context, header, body):
    if gc.getGame().getActivePlayer() != owner:
        return None
    popup = Popup.PyPopup(context, EventContextTypes.EVENTCONTEXT_ALL)
    popup.setUserData((owner, token))
    popup.setHeaderString(text.getText(header, ()))
    popup.setBodyString(body)
    return popup


def notify(owner, message):
    if gc.getGame().getActivePlayer() == owner:
        CyInterface().addMessage(owner, False, con.iDuration, message,
                                '', 0, '', ColorTypes(-1), -1, -1, False, False)


def quota(record):
    size = record['pop'] // max(1, record['samples'])
    commerce = record['commerce'] // max(1, record['samples'])
    kind = record['type']
    if kind == GOLD:
        return commerce
    if kind == MILITARY:
        population = record['militaryRemainder'] + size
        record['militaryRemainder'] = population % MILITARY_POP_PER_UNIT
        return population // MILITARY_POP_PER_UNIT
    if kind == FOOD:
        food = record['food'] // max(1, record['samples'])
        return (food + 3) // 4
    return (size + 24) // 25


def foodShares(payer, due):
    shares = []
    producers = sorted(cities(payer), key=cityKey)
    weights = [max(0, city.getBaseYieldRate(YieldTypes.YIELD_FOOD)) for city in producers]
    total = sum(weights)
    if total:
        soFar = 0
        for city, weight in zip(producers, weights):
            shares.append((city, (soFar + weight) * due // total - soFar * due // total))
            soFar += weight
    return shares


def available(payer, kind, due):
    if kind == GOLD:
        return sum([max(0, p.getGold()) for p in teamPlayers(payer)])
    if kind == MILITARY:
        return len(military(payer))
    if kind == FOOD:
        return sum([min(amount, max(0, city.getFood())) for city, amount in foodShares(payer, due)])
    return sum([city.getPopulation() - 1 for city in cities(payer)])


def transfer(payer, receiver, kind, due):
    paid = 0
    if kind == GOLD:
        for player in teamPlayers(payer):
            amount = min(due - paid, max(0, player.getGold()))
            player.changeGold(-amount)
            paid += amount
        receiver.changeGold(paid)
    elif kind == MILITARY:
        for unit in military(payer):
            if paid == due:
                break
            if unit.transferAsTribute(receiver.getID()):
                paid += 1
    elif kind == FOOD:
        recipients = cities(receiver.getTeam())
        if not recipients:
            return 0
        for city, amount in foodShares(payer, due):
            delivered = min(amount, max(0, city.getFood()))
            city.changeFood(-delivered)
            paid += delivered
        # The fastest-growing cities fill their next growth box first.
        recipients.sort(key=lambda city: (city.foodDifference(False) <= 0,
                                          city.getFoodTurnsLeft(), cityKey(city)))
        remaining = paid
        for city in recipients:
            delivered = min(remaining, max(0, city.growthThreshold() - city.getFood()))
            city.changeFood(delivered)
            remaining -= delivered
            if not remaining:
                break
        if remaining:
            recipients[0].changeFood(remaining)
    elif hasSlavery(receiver):
        capital = receiver.getCapitalCity()
        if not capital or capital.isNone():
            return 0
        donors = sorted(cities(payer), key=lambda city: (-city.getPopulation(), cityKey(city)))
        slave = gc.getInfoTypeForString('UNIT_SLAVE')
        for city in donors:
            amount = min(due - paid, city.getPopulation() - 1)
            for i in range(amount):
                unit = receiver.initUnit(slave, capital.getX(), capital.getY(),
                    UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
                if not unit or unit.isNone():
                    return paid
                unit.finishMoves()
                city.changePopulationPeacefully(-1)
                paid += 1
            if paid == due:
                break
    return paid


def repudiation(payer, hegemon, reason):
    game = gc.getGame()
    start = gc.getTeam(payer).getTributeStartTurn()
    payerPlayer = representative(payer)
    receiver = representative(hegemon)
    if payerPlayer is None or receiver is None:
        return
    if REPORTING_ENABLED:
        import GameObserver
        if GameObserver.CURRENT is not None:
            GameObserver.record_mechanic('tribute_repudiated', payerPlayer.getID(),
                {'hegemon': receiver.getID(), 'signed_turn': start, 'reason': reason})
    receiver.AI_changeAttitudeExtra(payerPlayer.getID(), -3)
    if game.getGameTurn() - start < EARLY_EXIT:
        utils = RFCUtils.RFCUtils()
        for player in teamPlayers(payer):
            owner = player.getID()
            if owner < con.iNumPlayers:
                utils.setStability(owner, utils.getStability(owner) - 8)


def onWar(args):
    war, attacker, defender = args
    if war and gc.getTeam(attacker).getTributeHegemon() == defender:
        repudiation(attacker, defender, 'declaration_of_war')
    return 0


def hasRefusalLeverage(record, team, hegemon, attitude):
    power = team.getPower(False)
    hegemonPower = max(1, hegemon.getPower(False))
    requiredPercent = REFUSAL_POWER_PERCENT[attitude]
    if power * 100 < hegemonPower * requiredPercent:
        record['leverageCycles'] = 0
        return False
    record['leverageCycles'] = min(2, record.get('leverageCycles', 0) + 1)
    return record['leverageCycles'] == 2


def onTurn(args):
    game = gc.getGame()
    turn = args[0]
    if not game.getScriptData():
        return 0
    state = loadState()
    if state['last'] == turn:
        return 0
    state['last'] = turn
    index = (turn - game.getStartTurn()) % INTERVAL
    notifications = []
    collections = {}
    treaties = state['treaties']
    for payer in range(gc.getMAX_CIV_TEAMS()):
        team = gc.getTeam(payer)
        target = team.getTributeHegemon()
        if target < 0:
            treaties.pop(payer, None)
            continue
        payerPlayer = representative(payer)
        receiver = representative(target)
        if payerPlayer is None or receiver is None or team.isAtWar(target):
            team.cancelTributeTreaty()
            treaties.pop(payer, None)
            continue

        start = team.getTributeStartTurn()
        kind = team.getTributeType()
        old = treaties.get(payer)
        if old is None or old['start'] != start or old['target'] != target:
            old = {'start': start, 'target': target, 'pop': 0, 'commerce': 0, 'food': 0,
                   'samples': 0, 'militaryRemainder': 0, 'loyal': 0, 'type': kind, 'invoice': None}
            treaties[payer] = old

        if index == 0:
            invoice = old['invoice']
            if invoice and invoice[0] == turn:
                _, dueType, due, slaveQuota = invoice
                hasLeverage = False
                if not payerPlayer.isHuman():
                    attitude = payerPlayer.AI_getAttitude(receiver.getID())
                    hasLeverage = hasRefusalLeverage(old, team, gc.getTeam(target), attitude)
                if due > 0:
                    refused = (hasLeverage and turn - start >= EARLY_EXIT and
                               (dueType != SLAVES or hasSlavery(receiver)) and
                               available(payer, dueType, due) >= due)
                    paid = 0
                    if not refused:
                        paid = transfer(payer, receiver, dueType, due)
                    if REPORTING_ENABLED:
                        import GameObserver
                        if GameObserver.CURRENT is not None:
                            GameObserver.record_mechanic('tribute_collected', payerPlayer.getID(),
                                {'hegemon': receiver.getID(), 'signed_turn': start,
                                 'tribute_type': dueType, 'due': due, 'paid': paid,
                                 'deliberate_refusal': refused})
                    collections.setdefault(target, []).append((payer, start, dueType, due, paid, refused))
                    if paid < due:
                        old['loyal'] = 0
                        receiver.AI_changeAttitudeExtra(payerPlayer.getID(), -max(1, ((due - paid) * 4 + due - 1) // due))
                    else:
                        old['loyal'] += 1
                        if old['loyal'] in (3, 6, 9):
                            receiver.AI_changeAttitudeExtra(payerPlayer.getID(), 1)
                old['invoice'] = None
                old['pop'] = old['commerce'] = old['food'] = old['samples'] = 0

        old['pop'] += team.getTotalPopulation()
        sources = cities(payer)
        old['commerce'] += sum([max(0, city.getBaseYieldRate(YieldTypes.YIELD_COMMERCE)) for city in sources])
        old['food'] += sum([max(0, city.getBaseYieldRate(YieldTypes.YIELD_FOOD)) for city in sources])
        old['samples'] += 1
        if index != INTERVAL - NOTICE:
            continue
        old['type'] = kind
        due = quota(old)
        size = old['pop'] // max(1, old['samples'])
        slaveQuota = (size + 24) // 25
        old['invoice'] = (turn + NOTICE, kind, due, slaveQuota)
        if due <= 0:
            continue
        if payerPlayer.isHuman():
            owner = payerPlayer.getID()
            canSubstitute = hasSlavery(receiver) and kind != SLAVES
            token = choice(state, owner, NOTICE_POPUP, (payer, target, start, turn + NOTICE, canSubstitute))
            notifications.append((owner, token, receiver.getCivilizationShortDescription(0), kind, due,
                                  min(due, available(payer, kind, due)), slaveQuota, hasSlavery(receiver)))
        elif kind != SLAVES and available(payer, kind, due) == 0 and hasSlavery(receiver) and available(payer, SLAVES, slaveQuota) >= slaveQuota:
            old['invoice'] = (turn + NOTICE, SLAVES, slaveQuota, slaveQuota)

    # A response to an expired invoice or an old collection belongs to no current decision.
    for token, entry in state['choices'].items():
        if turn - entry[2] >= INTERVAL or (entry[1] == NOTICE_POPUP and turn >= entry[3][3]):
            del state['choices'][token]

    summaries = []
    for target, payments in sorted(collections.items()):
        receiver = representative(target)
        totals = [0] * len(TYPE_KEYS)
        failed = []
        contributors = 0
        for payment in payments:
            payer, start, kind, due, paid, refused = payment
            totals[kind] += paid
            if paid:
                contributors += 1
            if paid < due:
                failed.append(payment)
        if not receiver.isHuman():
            for payer, start, kind, due, paid, refused in failed:
                subject = representative(payer)
                if subject is not None and receiver.AI_getAttitude(subject.getID()) <= AttitudeTypes.ATTITUDE_ANNOYED:
                    gc.getTeam(payer).cancelTributeTreaty()
                    if REPORTING_ENABLED:
                        import GameObserver
                        if GameObserver.CURRENT is not None:
                            reason = 'shortfall'
                            if refused:
                                reason = 'deliberate_refusal'
                            GameObserver.record_mechanic('tribute_cancelled', subject.getID(),
                                {'hegemon': receiver.getID(), 'signed_turn': start, 'reason': reason})
            continue
        owner = receiver.getID()
        token = None
        if failed:
            token = choice(state, owner, SUMMARY_POPUP, (target, failed, 'radio'))
        summaries.append((owner, token, totals, contributors, failed))
    storeState(state)

    for owner, token, name, kind, due, stock, slaves, allowSlaves in notifications:
        body = text.getText('TXT_KEY_TRIBUTE_NOTICE', (name, due, text.getText(TYPE_KEYS[kind], ()), stock))
        popup = showPopup(owner, token, NOTICE_POPUP, 'TXT_KEY_TRIBUTE_NOTICE_TITLE', body)
        if popup:
            popup.addButton(text.getText('TXT_KEY_TRIBUTE_PAY', ()))
            # Keep button numbers stable even when substitution is unavailable.
            if allowSlaves and kind != SLAVES:
                popup.addButton(text.getText('TXT_KEY_TRIBUTE_PAY_SLAVES', (slaves,)))
            popup.addButton(text.getText('TXT_KEY_TRIBUTE_DENY', ()))
            popup.launch(False)
    for owner, token, totals, contributors, failed in summaries:
        delivered = text.getText('TXT_KEY_TRIBUTE_RECEIPT', tuple(totals) + (contributors,))
        if failed:
            intro = text.getText('TXT_KEY_TRIBUTE_SHORTFALL', ())
            popup = showPopup(owner, token, SUMMARY_POPUP, 'TXT_KEY_TRIBUTE_SUMMARY_TITLE', delivered + u'\n' + intro)
            if popup:
                keep = text.getText('TXT_KEY_TRIBUTE_KEEP_TREATY', ())
                for group, (payer, start, kind, due, paid, refused) in enumerate(failed):
                    subject = representative(payer)
                    name = subject.getCivilizationShortDescription(0)
                    if refused:
                        label = text.getText('TXT_KEY_TRIBUTE_CANCEL_REFUSED', (name,))
                    else:
                        label = text.getText('TXT_KEY_TRIBUTE_CANCEL_SHORTFALL',
                            (name, due - paid, due, text.getText(TYPE_KEYS[kind], ())))
                    popup.createPythonRadioButtons(2, group)
                    popup.setPythonRadioButtonText(0, keep, u'', group)
                    popup.setPythonRadioButtonText(1, label, u'', group)
                popup.addButton(text.getText('TXT_KEY_TRIBUTE_CONFIRM', ()))
                popup.addButton(text.getText('TXT_KEY_TRIBUTE_KEEP_ALL', ()))
                popup.launch(False)
        elif contributors:
            notify(owner, delivered)
    return 0


def beginChoice(args=None):
    return 0


def acceptChoice(player, data, result):
    if not isinstance(data, (tuple, list)) or len(data) != 2:
        return
    owner, token = data
    if player != owner:
        return
    state = loadState()
    entry = state['choices'].get(token)
    if not entry or entry[0] != owner:
        return
    button = result.getButtonClicked()
    cancelled = []
    if entry[1] == SUMMARY_POPUP and button == 0:
        # A saved checkbox popup has no radio groups to read.
        if len(entry[3]) == 3 and entry[3][2] == 'radio':
            target, failed = entry[3][:2]
            if gc.getPlayer(owner).getTeam() == target:
                cancelled = [payment[:2] for group, payment in enumerate(failed)
                             if result.getSelectedRadioButton(group) == 1]
    # Consume the exact decision on every peer before applying its effects.
    del state['choices'][token]
    storeState(state)
    if entry[1] == NOTICE_POPUP:
        payer, target, start, dueTurn, canSubstitute = entry[3]
        team = gc.getTeam(payer)
        record = state['treaties'].get(payer)
        if (not record or not record['invoice'] or record['invoice'][0] != dueTurn or
            gc.getGame().getGameTurn() >= dueTurn or team.getTributeHegemon() != target or
            team.getTributeStartTurn() != start or gc.getPlayer(owner).getTeam() != payer):
            return
        receiver = representative(target)
        if receiver is None:
            return
        invoice = record['invoice']
        if button == 1 and canSubstitute:
            if hasSlavery(receiver):
                record['invoice'] = (dueTurn, SLAVES, invoice[3], invoice[3])
                storeState(state)
        elif button == (1 + int(canSubstitute)):
            repudiation(payer, target, 'refusal')
            team.cancelTributeTreaty()
    for payer, start in cancelled:
        team = gc.getTeam(payer)
        if team.getTributeHegemon() == target and team.getTributeStartTurn() == start:
            team.cancelTributeTreaty()
