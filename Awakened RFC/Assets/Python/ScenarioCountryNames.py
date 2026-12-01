# Short civilization names for the XL scenario selection screen (Python 2.4).
from CvPythonExtensions import CyGlobalContext
import ScenarioGeography


def descriptions(description, filename):
    names = {}
    if ScenarioGeography.scenarioSpeed(filename) != "GAMESPEED_XL":
        return names

    gc = CyGlobalContext()
    for iPlayer, player in enumerate(description.playersDesc):
        if not player.isPlayableCiv:
            continue
        civType = gc.getInfoTypeForString(player.civType)
        if civType >= 0:
            names[iPlayer] = gc.getCivilizationInfo(civType).getShortDescription(0)
    return names
