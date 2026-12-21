# Civilization-specific civic labels. Compatible with Civ4's Python 2.4.
from CvPythonExtensions import CyGlobalContext


def listedCivics(iPlayer=-1):
    """Put the civilization's starting government in the Tribal System slot."""
    import StartingCivics

    gc = CyGlobalContext()
    game = gc.getGame()
    if iPlayer < 0:
        iPlayer = game.getActivePlayer()
    civics = range(gc.getNumCivicInfos())
    if iPlayer < 0:
        return civics

    tribal = gc.getInfoTypeForString("CIVIC_TRIBAL_SYSTEM")
    variants = [gc.getInfoTypeForString("CIVIC_" + name)
                for name in StartingCivics.GOVERNMENTS_3000BC.values()
                if name != "TRIBAL_SYSTEM"]
    civics = [civic for civic in civics if civic not in variants]
    civilization = gc.getPlayer(iPlayer).getCivilizationType()
    if game.getStartTurn() == 0 and civilization >= 0:
        civType = gc.getCivilizationInfo(civilization).getType()
        name = StartingCivics.GOVERNMENTS_3000BC.get(civType, "TRIBAL_SYSTEM")
        replacement = gc.getInfoTypeForString("CIVIC_" + name)
        if replacement >= 0 and tribal in civics:
            civics[civics.index(tribal)] = replacement
    return civics


def description(iCivic, iPlayer=-1):
    gc = CyGlobalContext()
    if iPlayer < 0:
        iPlayer = gc.getGame().getActivePlayer()
    iCivilization = -1
    if iPlayer >= 0:
        iCivilization = gc.getPlayer(iPlayer).getCivilizationType()
    return gc.getCivicInfo(iCivic).getCivilizationDescription(iCivilization)


def upkeep(iCivic, iPlayer=-1):
    gc = CyGlobalContext()
    if iPlayer < 0:
        iPlayer = gc.getGame().getActivePlayer()
    iCivilization = -1
    if iPlayer >= 0:
        iCivilization = gc.getPlayer(iPlayer).getCivilizationType()
    return gc.getCivicInfo(iCivic).getCivilizationUpkeep(iCivilization)


def button(iCivic, iPlayer=-1):
    gc = CyGlobalContext()
    if iPlayer < 0:
        iPlayer = gc.getGame().getActivePlayer()
    iCivilization = -1
    if iPlayer >= 0:
        iCivilization = gc.getPlayer(iPlayer).getCivilizationType()
    return gc.getCivicInfo(iCivic).getCivilizationButton(iCivilization)
