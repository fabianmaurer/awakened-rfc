# East-West Roman partition. Civ4 / Python 2.4.
from CvPythonExtensions import CyGlobalContext, CyInterface, CyTranslator, ColorTypes
import ScenarioGeography as geo
import cPickle as pickle
import Consts as con
import RFCUtils

gc = CyGlobalContext()
utils = RFCUtils.RFCUtils()

partitioning = False
COURTS = (con.iRome, con.iEasternRome)
IMPERIUM_END = 395
WESTERN_CRISIS_START = 430
WESTERN_CRISIS_PEAK = 490
WESTERN_CRISIS_RECOVERY = 510
WESTERN_CRISIS_END = 540


def westernCrisisStability(player):
    if player != con.iRome:
        return 0
    year = gc.getGame().getGameTurnYear()
    if not WESTERN_CRISIS_START < year < WESTERN_CRISIS_END or geo.base_profile_name() != 'Earth200x110':
        return 0
    peak = 2 * (WESTERN_CRISIS_PEAK - WESTERN_CRISIS_START)
    if year >= WESTERN_CRISIS_RECOVERY:
        return -(peak * (WESTERN_CRISIS_END - year) // (WESTERN_CRISIS_END - WESTERN_CRISIS_RECOVERY))
    return -min(2 * (year - WESTERN_CRISIS_START), peak)


def checkTurn(turn):
    if geo.base_profile_name() != 'Earth200x110':
        return
    game = gc.getGame()
    year = game.getGameTurnYear()
    rome = gc.getPlayer(con.iRome)
    if year >= IMPERIUM_END and rome.isRomanGoldenAge():
        rome.setRomanGoldenAge(False)
        rome.setIntelligenceStability(utils.getStability(con.iRome))
    checkPartition(turn, game, year)
    if (year >= WESTERN_CRISIS_START and game.getTurnYear(turn - 1) < WESTERN_CRISIS_START and
        rome.isAlive() and game.getActivePlayer() == con.iRome):
        CyInterface().addMessage(con.iRome, False, con.iDuration,
            CyTranslator().getText('TXT_KEY_ROMAN_WESTERN_CRISIS_WARNING', ()),
            '', 0, '', ColorTypes(-1), -1, -1, False, False)


def checkPartition(turn, game, year):
    global partitioning
    if not 385 <= year <= 425:
        return
    if year < IMPERIUM_END:
        if game.getTurnYear(turn - 1) < 385:
            game.partitionRome(True)
        return
    partitioning = True
    try:
        completed = game.partitionRome(False)
    finally:
        partitioning = False
    if not completed:
        return

    data = pickle.loads(game.getScriptData())
    data['iRomanPartitionTurn'] = turn
    for player in COURTS:
        data['lNumCities'][player] = gc.getPlayer(player).getNumCities()
        data['lCivilWarHistory'][player] = []
    game.setScriptData(pickle.dumps(data))
    utils.setStability(con.iEasternRome, 5)
    utils.setBaseStabilityLastTurn(con.iEasternRome, 5)


def hasPartitionGrace(player, turn, data=None):
    if player not in COURTS or not gc.getPlayer(con.iEasternRome).isEverAlive():
        return False
    if data is None:
        data = pickle.loads(gc.getGame().getScriptData())
    split = data.get('iRomanPartitionTurn', -1)
    return split >= 0 and turn < split + geo.turns(5)


def hasBirthCollapseProtection(player, turn):
    # Eastern Rome has the partition grace period in place of the spawn grace.
    return player != con.iEasternRome and turn < con.tBirth[player] + geo.turns(25)
