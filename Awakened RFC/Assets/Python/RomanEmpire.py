# East-West Roman partition. Civ4 / Python 2.4.
from CvPythonExtensions import CyGlobalContext
import ScenarioGeography as geo
import cPickle as pickle
import Consts as con
import RFCUtils

gc = CyGlobalContext()
utils = RFCUtils.RFCUtils()

partitioning = False
COURTS = (con.iRome, con.iEasternRome)


def checkPartition(turn):
    global partitioning
    if geo.base_profile_name() != 'Earth200x110':
        return
    game = gc.getGame()
    year = game.getGameTurnYear()
    if not 385 <= year <= 425:
        return
    if year < 395:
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
