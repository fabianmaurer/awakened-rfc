from Reporting import ENABLED as REPORTING_ENABLED
# Rhye's and Fall of Civilization - Barbarian units and cities

from CvPythonExtensions import *
import ScenarioGeography as geo
import CvUtil
import PyHelpers        # LOQ
import Popup
import cPickle as pickle
import RFCUtils
import Consts as con

# globals
gc = CyGlobalContext()
PyPlayer = PyHelpers.PyPlayer	# LOQ
utils = RFCUtils.RFCUtils()


### Constants ###

iIndependent = con.iIndependent
iIndependent2 = con.iIndependent2
iNative = con.iNative
iCeltia = con.iCeltia
pIndependent = gc.getPlayer(iIndependent)
pIndependent2 = gc.getPlayer(iIndependent2)
pNative = gc.getPlayer(iNative)
pCeltia = gc.getPlayer(iCeltia)
teamIndependent = gc.getTeam(pIndependent.getTeam())
teamIndependent2 = gc.getTeam(pIndependent2.getTeam())
teamNative = gc.getTeam(pNative.getTeam())
teamCeltia = gc.getTeam(pCeltia.getTeam())

iBarbarian = con.iBarbarian
pBarbarian = gc.getPlayer(iBarbarian)
teamBarbarian = gc.getTeam(pBarbarian.getTeam())
      

# city coordinates, spawn 1st turn and retries
geo.bind(globals(), 'lUr', 'Barbs.lUr') #3000BC
geo.bind(globals(), 'lJerusalem', 'Barbs.lJerusalem') #3000BC
geo.bind(globals(), 'lBabylon', 'Barbs.lBabylon') #3000BC
geo.bind(globals(), 'lSusa', 'Barbs.lSusa') #3000BC
geo.bind(globals(), 'lTyre', 'Barbs.lTyre') #2700BC #turn10
geo.bind(globals(), 'lKnossos', 'Barbs.lKnossos')
geo.bind(globals(), 'lSamarkand', 'Barbs.lSamarkand') #2000BC
geo.bind(globals(), 'lGadir', 'Barbs.lGadir') #1100BC
geo.bind(globals(), 'lLepcis', 'Barbs.lLepcis') #1100BC
geo.bind(globals(), 'lCarthage', 'Barbs.lCarthage') #814BC
geo.bind(globals(), 'lPalermo', 'Barbs.lPalermo') #700BC
geo.bind(globals(), 'lMilan', 'Barbs.lMilan') #700BC
geo.bind(globals(), 'lKaralis', 'Barbs.lKaralis') #Phoenician Sardinia, outside Rome's birth-flip area
geo.bind(globals(), 'lAugsburg', 'Barbs.lAugsburg')
geo.bind(globals(), 'lRusadir', 'Barbs.lRusadir') #650BC
geo.bind(globals(), 'lLyon', 'Barbs.lLyon') #350BC???
#lAxum = [72, 29, 121, 0] #300BC
geo.bind(globals(), 'lBordeaux', 'Barbs.lBordeaux') #300BC
geo.bind(globals(), 'lCartagena', 'Barbs.lCartagena') #230BC
geo.bind(globals(), 'lArtaxata', 'Barbs.lArtaxata') #190BC
geo.bind(globals(), 'lLutetia', 'Barbs.lLutetia') #50BC
geo.bind(globals(), 'lSeoul', 'Barbs.lSeoul') #25BC
#lTikal = [22, 35, 145, 0] #60AD
geo.bind(globals(), 'lSanaa', 'Barbs.lSanaa') #100AD
geo.bind(globals(), 'lPagan', 'Barbs.lPagan') #107AD
geo.bind(globals(), 'lInverness', 'Barbs.lInverness') #400AD
#lChichenItza = [23, 37, 170, 0] #445AD
geo.bind(globals(), 'lBaku', 'Barbs.lBaku') #600AD ca
geo.bind(globals(), 'lLhasa', 'Barbs.lLhasa') #633AD
#lAngkor = [102, 34, 201, 0] #802AD
geo.bind(globals(), 'lHanoi', 'Barbs.lHanoi') #866AD
geo.bind(globals(), 'lTucume', 'Barbs.lTucume') #900AD
geo.bind(globals(), 'lJelling', 'Barbs.lJelling') #980AD
geo.bind(globals(), 'lDublin', 'Barbs.lDublin') #990AD
geo.bind(globals(), 'lNidaros', 'Barbs.lNidaros') #1000AD
geo.bind(globals(), 'lZimbabwe', 'Barbs.lZimbabwe') #1000AD
geo.bind(globals(), 'lQuelimane', 'Barbs.lQuelimane') #1000AD
geo.bind(globals(), 'lUppsala', 'Barbs.lUppsala') #1070AD
geo.bind(globals(), 'lMombasa', 'Barbs.lMombasa') #1100AD
geo.bind(globals(), 'lKazan', 'Barbs.lKazan') #1200AD
geo.bind(globals(), 'lKongo', 'Barbs.lKongo') #1483AD



hunsCampaignOrder = 'RFCMP_HUN_CAMPAIGN:'


class Barbs:

        def checkTurn(self, iGameTurn):
                if con.i3000BC <= iGameTurn <= con.i850BC:
                        self.spawnWildlife(con.iWolf, 3, 4, iGameTurn, 5, 2)
                        self.spawnWildlife(con.iBear, 5, 6, iGameTurn, 5, 4)
                        self.spawnWildlife(con.iLion, 7, 8, iGameTurn, 4, 1)
                        self.spawnWildlife(con.iPanther, 9, 10, iGameTurn, 4, 3)

                self.checkPirak(iGameTurn)
                self.checkHunaInvasion(iGameTurn)
                self.checkHunCampaign(iGameTurn)

                #self.foundCity(iIndependent, lUr, "Ur", iGameTurn, 1, con.iWarrior, 1)
                self.foundCity(iIndependent2, lTyre, "Sur", iGameTurn, 1, con.iArcher, 1)
                self.foundCity(iIndependent, lJerusalem, "Yerushalayim", iGameTurn, 2, con.iArcher, 3)                        
                #self.foundCity(lBabylon, "Babel", iGameTurn, 1, con.iArcher, 1)
                self.foundCity(iBarbarian, lSusa, "Shushan", iGameTurn, 1, con.iArcher, 1)
                self.foundCity(iIndependent, lSamarkand, "Afrasiyab", iGameTurn, 1, con.iArcher, 1)
                if (gc.getGame().getStartTurn() == 0):
                        # An existing Phoenician port to acquire in Iberia.
                        # Outside Carthage's birth flips and shared by all contenders.
                        if (self.foundCity(iIndependent, lGadir, "Gadir", iGameTurn, 2, con.iArcher, 1)):
                                crabPlot = gc.getMap().plot(*geo.value('Barbs.plot_1'))
                                if (crabPlot.getOwner() == -1 or crabPlot.getOwner() == iIndependent):
                                        if (crabPlot.getBonusType(-1) == gc.getInfoTypeForString('BONUS_CRAB') and crabPlot.getImprovementType() == -1):
                                                crabPlot.setImprovementType(gc.getInfoTypeForString('IMPROVEMENT_FISHING_BOATS'))
                #self.foundCity(lLepcis, "Lpqy", iGameTurn, 2, -1, -1)
                #self.foundCity(lCarthage, "Qart-Hadasht", iGameTurn, 2, -1, -1)
                if (gc.getGame().getStartTurn() == 0):  #late start 800BC condition (RFCMP)
                        self.foundCity(iCeltia, lMilan, "Melpum", iGameTurn, 2, con.iArcher, 2)
                        # Found an independent port if settlers have left the
                        # Sardinian site open at its scheduled date.
                        if (self.foundCity(iIndependent2, lKaralis, "Karalis", iGameTurn, 2, con.iArcher, 1)):
                                # The small island needs its existing clam bed to
                                # support an inhabited town without mainland imports.
                                clamPlot = gc.getMap().plot(*geo.value('Barbs.plot_2'))
                                if (clamPlot.getOwner() == -1 or clamPlot.getOwner() == iIndependent):
                                        if (clamPlot.getBonusType(-1) == gc.getInfoTypeForString('BONUS_CLAM') and clamPlot.getImprovementType() == -1):
                                                clamPlot.setImprovementType(gc.getInfoTypeForString('IMPROVEMENT_FISHING_BOATS'))
                #self.foundCity(iBarbarian, lAugsburg, "Damasia", iGameTurn, 1, -1, -1)
                #self.foundCity(lRusadir, "Rusadir", iGameTurn, 2, -1, -1)
                self.foundCity(iCeltia, lLyon, "Lugodunon", iGameTurn, 2, -1, -1)
                #self.foundCity(iIndependent, lAxum, "Axum", iGameTurn, 1, -1, -1)
                self.foundCity(iCeltia, lBordeaux, "Burdigala", iGameTurn, 2, -1, -1)
                #self.foundCity(lCartagena, "Qart Hadasht", iGameTurn, 1, -1, -1)
                self.foundCity(iIndependent, lSeoul, "Hanseong", iGameTurn, 2, -1, -1)
                self.foundCity(iIndependent2, lArtaxata, "Artashat", iGameTurn, 1, -1, -1)
                self.foundCity(iCeltia, lLutetia, "Lutetia", iGameTurn, 2, -1, -1)
                #self.foundCity(iNative, lTikal, "Tikal", iGameTurn, 1, -1, -1)
                self.foundCity(iIndependent, lSanaa, "Sana'a", iGameTurn, 1, -1, -1)
                self.foundCity(iIndependent2, lPagan, "Pagan", iGameTurn, 2, -1, -1)
                self.foundCity(iCeltia, lInverness, "Inbhir Nis", iGameTurn, 2, -1, -1)
                #self.foundCity(iNative, lChichenItza, "Chichen Itza", iGameTurn, 1, -1, -1)
                self.foundCity(iBarbarian, lBaku, "Bak&#252;", iGameTurn, 2, con.iArcher, -1)
                self.foundCity(iBarbarian, lLhasa, "Lasa", iGameTurn, 2, -1, -1)
                #bLhasaResult = self.foundCity(iBarbarian, lLhasa, "Lasa", iGameTurn, 2, -1, -1)
                #if (bLhasaResult == False):
                #        self.foundCity(iBarbarian, (lLhasa[0] - 1, lLhasa[1] - 1, lLhasa[2], lLhasa[3]), "Lhasa", iGameTurn, 2, -1, -1) #try to found it nearby
                #self.foundCity(iIndependent2, lAngkor, "Angkor", iGameTurn, 1, -1, -1)
                self.foundCity(iBarbarian, lHanoi, "Hanoi", iGameTurn, 2, -1, -1)
                self.foundCity(iNative, lTucume, "Tucume", iGameTurn, 1, -1, -1)
                #self.foundCity(lJelling, "Jelling", iGameTurn, 1, -1, -1)
                if (not gc.getPlayer(con.iCeltia).getCivilizationType() == 4):  #late start condition (RFCMP)
                        self.foundCity(iCeltia, lDublin, "&#193;th Cliath", iGameTurn, 1, -1, -1)
                else:
                        self.foundCity(iIndependent, lDublin, "&#193;th Cliath", iGameTurn, 1, -1, -1)
                #self.foundCity(lNidaros, "Nidaros", iGameTurn, 1, -1, -1)
                #self.foundCity(iNative, lZimbabwe, "Zimbabwe", iGameTurn, 1, con.iZuluImpi, 1)
                self.foundCity(iNative, lQuelimane, "Quelimane", iGameTurn, 1, con.iZuluImpi, 1)
                #self.foundCity(lUppsala, "Upsala", iGameTurn, 1, -1, -1)
                self.foundCity(iNative, lMombasa, "Mombasa", iGameTurn, 1, con.iZuluImpi, 1)
                self.foundCity(iBarbarian, lKazan, "Kazan", iGameTurn, 2, con.iHorseArcher, 1)
                self.foundCity(iNative, lKongo, "Mbanza Kongo", iGameTurn, 1, con.iZuluImpi, 1)

                if (geo.base_profile_name() == 'Earth200x110' and gc.getGame().getStartTurn() in (0, geo.dateTurn(87))):
                        # Optional regional centres for both ancient XL starts.
                        # Use the shared ownership, nearby-city and retry checks.
                        self.foundCity(iIndependent, lKnossos, "Knossos", iGameTurn, 2, con.iArcher, 1)
                        self.foundCity(iIndependent, geo.value('Barbs.lJinsha'), "Jinsha", iGameTurn, 2, con.iArcher, 1)
                        self.foundCity(iIndependent, lPalermo, "Panormos", iGameTurn, 2, con.iArcher, 1)
                        self.foundCity(iNative, geo.value('Barbs.lLaVenta'), "La Venta", iGameTurn, 2, con.iNativeAmericaDogSoldier, 1)
                        self.foundCity(iNative, geo.value('Barbs.lChavin'), u"Chav\u00edn de Hu\u00e1ntar", iGameTurn, 2, con.iNativeAmericaDogSoldier, 1)
                        self.foundCity(iBarbarian, geo.value('Barbs.lBilsk'), "Bilsk", iGameTurn, 2, con.iHorseArcher, 1)
                        self.foundCity(iIndependent, geo.value('Barbs.lMerv'), "Merv", iGameTurn, 1, con.iArcher, 1)
                        self.foundCity(iIndependent, geo.value('Barbs.lUjjaini'), "Ujjaini", iGameTurn, 2, con.iArcher, 1)
                        self.foundCity(iIndependent2, geo.value('Barbs.lAnuradhapura'), "Anuradhapura", iGameTurn, 1, con.iArcher, 1)
                        self.foundCity(iIndependent, geo.value('Barbs.lPalembang'), "Palembang", iGameTurn, 1, con.iArcher, 2)
                        self.foundCity(iIndependent2, geo.value('Barbs.lGreatZimbabwe'), "Great Zimbabwe", iGameTurn, 1, con.iLongbowman, 1)


        def checkPirak(self, iGameTurn):
                if geo.profile_name() != 'Earth200x110Harappa':
                        return
                game = gc.getGame()
                if game.isOption(GameOptionTypes.GAMEOPTION_NO_BARBARIANS):
                        return
                # checkTurn runs only on the reference-calendar boundary.
                if game.getTurnYear(iGameTurn) < -1850 or game.getTurnYear(iGameTurn - geo.turns(1)) >= -1850:
                        return
                x, y = geo.value('Barbs.Pirak')
                if not pBarbarian.canFound(x, y):
                        return
                if self.foundCity(iBarbarian, [x, y, iGameTurn, 0], 'Pirak', iGameTurn, 2, con.iArcher, 1):
                        for i in range(2):
                                pBarbarian.initUnit(con.iAxeman, x, y, UnitAITypes.UNITAI_ATTACK_CITY,
                                                    DirectionTypes.DIRECTION_EAST)


        def spawnGreekCityStates(self, iGameTurn):
                if geo.base_profile_name() != 'Earth200x110':
                        return
                for name, (x, y) in geo.value('Barbs.GreekCityStates'):
                        self.foundCity(iIndependent, [x, y, iGameTurn, 0], name,
                                       iGameTurn, 2, con.iArcher, 1)

        def checkFrontierSpawns(self, iGameTurn):
                game = gc.getGame()
                iFirstSpawn = game.getStartTurn() + geo.turns(6) + 1
                if (geo.base_profile_name() != 'Earth200x110' or iGameTurn < iFirstSpawn
                    or game.isOption(GameOptionTypes.GAMEOPTION_NO_BARBARIANS)):
                        return

                # The late start also gets time to prepare and a short ramp.
                iPeak = max(con.i1800BC, iFirstSpawn + geo.turns(10))
                iChance = 10
                if iGameTurn < iPeak:
                        iChance = 5 + 20 * (iGameTurn - iFirstSpawn) // (iPeak - iFirstSpawn)
                elif iGameTurn <= con.i500AD:
                        iChance = 25
                elif iGameTurn < con.i1200AD:
                        iChance = 10 + 15 * (con.i1200AD - iGameTurn) // (con.i1200AD - con.i500AD)
                if game.getSorenRandNum(100, 'Barbarian frontier spawn') >= iChance:
                        return

                bTown = game.getSorenRandNum(2, 'Barbarian frontier spawn type') == 0
                world = gc.getMap()
                width = world.getGridWidth()
                blocked = set()
                settlements = []
                exclusionZones = [(x, y, 1) for x, y in con.tCapitals]
                bilskX, bilskY = geo.value('Barbs.lBilsk')[:2]
                exclusionZones.append((bilskX, bilskY, 1))
                if iGameTurn <= con.tBirth[con.iGreece] + geo.turns(6):
                        exclusionZones.extend((x, y, 1) for name, (x, y) in geo.value('Barbs.GreekCityStates'))
                for iPlayer in range(iBarbarian + 1):
                        if not gc.getPlayer(iPlayer).isAlive():
                                continue
                        for item in PyPlayer(iPlayer).getCityList():
                                city = item.GetCy()
                                x, y = city.getX(), city.getY()
                                radius = 3
                                if iPlayer == iBarbarian and bTown:
                                        radius = 5
                                if iPlayer != iBarbarian and (bTown or teamBarbarian.isAtWar(gc.getPlayer(iPlayer).getTeam())):
                                        settlements.append(city)
                                exclusionZones.append((x, y, radius))
                for x, y, radius in exclusionZones:
                        for dx in range(-radius, radius + 1):
                                for dy in range(-radius, radius + 1):
                                        blocked.add(((x + dx) % width, y + dy))

                # Keep looking when a settlement has no available frontier.
                # Share rejected sites so overlapping searches stay cheap.
                while settlements:
                        iChoice = game.getSorenRandNum(len(settlements), 'Barbarian frontier settlement')
                        city = settlements.pop(iChoice)
                        tSite = self.frontierSite(world, city.plot(), blocked, bTown)
                        if tSite is None:
                                continue
                        x, y = tSite
                        if bTown:
                                pBarbarian.found(x, y)
                        else:
                                self.spawnFrontierWarband(x, y)
                        return

        def frontierSite(self, world, center, blocked, bTown):
                width = world.getGridWidth()
                height = world.getGridHeight()
                centerX, centerY, iArea = center.getX(), center.getY(), center.getArea()
                iRadius = 6
                if bTown:
                        iRadius = 8
                eBarbarianTeam = TeamTypes(pBarbarian.getTeam())
                candidates = []
                for dx in range(-iRadius, iRadius + 1):
                        x = (centerX + dx) % width
                        for y in range(max(1, centerY - iRadius), min(height - 1, centerY + iRadius + 1)):
                                if (x, y) in blocked:
                                        continue
                                plot = world.plot(x, y)
                                if plot.getArea() != iArea:
                                        continue
                                if (plot.isWater() or plot.isPeak() or plot.isImpassable() or plot.isOwned()
                                    or plot.isCity() or plot.isUnit() or plot.getFortGarrisonOwner() != -1):
                                        blocked.add((x, y))
                                        continue
                                if not bTown:
                                        candidates.append((x, y))
                                        continue
                                adjacentPlots = [world.plot((x + iDX) % width, y + iDY) for iDX in range(-1, 2)
                                                 for iDY in range(-1, 2) if iDX or iDY]
                                foodTiles = sum(1 for adjacent in adjacentPlots if not adjacent.isImpassable()
                                                and adjacent.calculateNatureYield(YieldTypes.YIELD_FOOD, eBarbarianTeam, False) >= 2)
                                if foodTiles >= 2 and pBarbarian.canFound(x, y):
                                        weight = foodTiles + 2 * int(plot.isFreshWater())
                                        candidates.extend([(x, y)] * weight)
                                else:
                                        blocked.add((x, y))
                game = gc.getGame()
                while candidates:
                        iChoice = game.getSorenRandNum(len(candidates), 'Barbarian frontier site')
                        x, y = candidates.pop(iChoice)
                        if bTown:
                                return (x, y)
                        iDistance = world.calculatePathDistance(world.plot(x, y), center)
                        if 0 <= iDistance <= 9:
                                return (x, y)
                return None

        def spawnFrontierWarband(self, x, y):
                game = gc.getGame()
                iSize = 1 + game.getSorenRandNum(6, 'Barbarian frontier warband size')
                iInfantry, iRaider = con.iWarrior, con.iWarrior
                iSpear = gc.getInfoTypeForString('UNIT_LIGHT_SPEARMAN')
                if teamBarbarian.isHasTech(con.iBronzeWorking):
                        iInfantry = con.iAxeman
                if teamBarbarian.isHasTech(con.iCivilService) and teamBarbarian.isHasTech(con.iMachinery):
                        iInfantry = con.iMaceman
                if teamBarbarian.isHasTech(con.iTheWheel):
                        iRaider = con.iChariot

                if REPORTING_ENABLED:
                        import GameObserver
                roster = (iRaider, iInfantry, iSpear, con.iArcher, iInfantry, con.iArcher)
                for iIndex, iUnit in enumerate(roster[:iSize]):
                        iRole = UnitAITypes.UNITAI_PILLAGE
                        if iSize == 6 and iIndex > 0:
                                iRole = UnitAITypes.UNITAI_ATTACK_CITY
                        unit = pBarbarian.initUnit(iUnit, x, y, iRole, DirectionTypes.DIRECTION_SOUTH)
                        if iRole == UnitAITypes.UNITAI_ATTACK_CITY:
                                unit.setScriptData('RFCMP_FRONTIER_ASSAULT')
                        if REPORTING_ENABLED:
                                GameObserver.record_mechanic('scripted_spawn', iBarbarian,
                                        {'unit': iUnit, 'count': 1, 'x': x, 'y': y, 'region': 'frontier', 'period': 0})


        def checkHunCampaign(self, iGameTurn):
                if geo.base_profile_name() != 'Earth200x110':
                        return
                iArrival, iReinforcement, iExpiry = geo.value('Barbs.hunCampaignDates')
                iArrival, iReinforcement, iExpiry = map(geo.turns, (iArrival, iReinforcement, iExpiry))
                if iGameTurn < iArrival or iGameTurn > iExpiry:
                        return
                pHuns = gc.getPlayer(con.iXiongnu)
                if pHuns.isHuman() or pHuns.getCivilizationType() != gc.getInfoTypeForString('CIVILIZATION_XIONGNU'):
                        return

                world = gc.getMap()
                lFronts = geo.value('Barbs.hunCampaignFronts')
                if iGameTurn == iArrival:
                        x, y = geo.value('Barbs.hunCampaignEntry')
                        lEntry = []
                        for iX in range(x - 2, x + 3):
                                for iY in range(y - 2, y + 3):
                                        plot = world.plot(iX, iY)
                                        if (not plot.isWater() and not plot.isPeak() and not plot.isImpassable() and not plot.isCity()
                                            and not plot.isUnit() and plot.getOwner() in (-1, con.iXiongnu)):
                                                lEntry.append((plotDistance(x, y, iX, iY), iX, iY))
                        if lEntry:
                                _, iX, iY = min(lEntry)
                                self.spawnHunCampaignArmy(pHuns, iX, iY, 10, 4, 0)
                                utils.grantUnitMastery(con.iXiongnu, "HORSE_ARCHER")
                elif iGameTurn == iReinforcement and pHuns.isAlive():
                        lFootholds = []
                        for item in PyPlayer(con.iXiongnu).getCityList():
                                city = item.GetCy()
                                x, y = city.getX(), city.getY()
                                if city.getGameTurnAcquired() < iArrival:
                                        continue
                                for w, s, e, n in lFronts[:2]:
                                        if w <= x <= e and s <= y <= n:
                                                lFootholds.append((x, y))
                                                break
                        if lFootholds:
                                iX, iY = min(lFootholds)
                                self.spawnHunCampaignArmy(pHuns, iX, iY, 8, 4, 4)

                lArmy = [unit for unit in PyPlayer(con.iXiongnu).getUnitList()
                         if unit.getScriptData().startswith(hunsCampaignOrder)]
                if not lArmy:
                        return
                sOrder = ''
                if iGameTurn < iExpiry:
                        sOrder = hunsCampaignOrder
                        if pHuns.isAlive():
                                sOrder = self.hunCampaignTarget(pHuns, lArmy, lFronts, iGameTurn >= iReinforcement)
                for unit in lArmy:
                        if unit.getScriptData() != sOrder:
                                unit.setScriptData(sOrder)
                                unit.getGroup().clearMissionQueue()

        def spawnHunCampaignArmy(self, player, x, y, iAttackers, iRaiders, iSiege):
                iFlanking = gc.getInfoTypeForString('PROMOTION_FLANKING1')
                for iUnit, iCount, iRole in ((con.iHorseArcher, iAttackers, UnitAITypes.UNITAI_ATTACK_CITY),
                                             (con.iHorseArcher, iRaiders, UnitAITypes.UNITAI_PILLAGE),
                                             (con.iCatapult, iSiege, UnitAITypes.UNITAI_ATTACK_CITY)):
                        for i in range(iCount):
                                unit = player.initUnit(iUnit, x, y, iRole, DirectionTypes.DIRECTION_WEST)
                                unit.setScriptData(hunsCampaignOrder)
                                if iUnit == con.iHorseArcher:
                                        unit.setHasPromotion(iFlanking, True)

        def hunCampaignTarget(self, player, lArmy, lFronts, bSecondWave):
                lAttackers = [unit for unit in lArmy if unit.getUnitAIType() == UnitAITypes.UNITAI_ATTACK_CITY]
                leader = sorted(lAttackers or lArmy, key=lambda unit: (unit.getX(), unit.getID()))[0]
                world = gc.getMap()
                origin = leader.plot()
                team = gc.getTeam(player.getTeam())
                lTargets = []
                # Prefer nearby, reachable cities within the campaign's current front.
                if bSecondWave:
                        lFronts = lFronts[1:]
                else:
                        lFronts = lFronts[:2]
                for iPlayer in range(con.iBarbarian + 1):
                        enemy = gc.getPlayer(iPlayer)
                        iTeam = enemy.getTeam()
                        if not enemy.isAlive() or iTeam == player.getTeam():
                                continue
                        bAtWar = team.isAtWar(iTeam)
                        if not bAtWar and not team.canDeclareWar(iTeam):
                                continue
                        for item in PyPlayer(iPlayer).getCityList():
                                city = item.GetCy()
                                x, y = city.getX(), city.getY()
                                if x > origin.getX() + 2:
                                        continue
                                for iFront, (w, s, e, n) in enumerate(lFronts):
                                        if w <= x <= e and s <= y <= n:
                                                iDistance = world.calculatePathDistance(origin, city.plot())
                                                if iDistance >= 0:
                                                        lTargets.append((iFront, iDistance, not bAtWar, x, y, iTeam))
                                                break
                if not lTargets:
                        return hunsCampaignOrder
                _, _, bDeclare, x, y, iTeam = min(lTargets)
                if bDeclare:
                        team.declareWar(iTeam, False, WarPlanTypes.WARPLAN_LIMITED)
                return hunsCampaignOrder + '%d:%d' % (x, y)

        def checkHunaInvasion(self, iGameTurn):
                # One finite late-Gupta invasion, separate from China's Xiongnu.
                if (iGameTurn != con.i450AD and iGameTurn != con.i500AD):
                        return
                iTarget = con.iIndia
                if geo.base_profile_name() == "Earth200x110": iTarget = con.iGanges
                pIndia = gc.getPlayer(iTarget)
                if (not pIndia.isAlive() or pIndia.getNumCities() == 0 or
                    pIndia.getCivilizationType() == gc.getInfoTypeForString("CIVILIZATION_HARAPPA")):
                        return
                if (iGameTurn == con.i450AD):
                        CyInterface().addMessage(iTarget, True, con.iDuration,
                                CyTranslator().getText("TXT_KEY_HUNA_INVASION_WARNING", ()),
                                "", 0, "", ColorTypes(con.iOrange), geo.value('Barbs.hunaWarning')[0], geo.value('Barbs.hunaWarning')[1], True, True)
                        return

                # Punjab side of the mountains: prefer unclaimed land, then
                # Indian territory, then foreign-controlled approach tiles.
                # Adjacent cities and Indian interior territory do not block
                # entry; the entry tile itself must have no city or units.
                lOpen = []
                lIndian = []
                lForeign = []
                for x in range(*geo.value('Barbs.range_1')):
                        for y in range(*geo.value('Barbs.range_2')):
                                plot = gc.getMap().plot(x, y)
                                if (plot.isWater() or plot.isPeak() or plot.isImpassable()
                                    or plot.isCity() or plot.isUnit()):
                                        continue
                                if (plot.getTerrainType() == con.iMarsh or plot.getFeatureType() == con.iJungle):
                                        continue
                                if (plot.area().getID() != pIndia.getCapitalCity().plot().area().getID()):
                                        continue
                                if (not plot.isOwned() or plot.getOwner() == iBarbarian):
                                        lOpen.append((x, y))
                                elif (plot.getOwner() == iTarget):
                                        lIndian.append((x, y))
                                elif (plot.getOwner() != iTarget):
                                        lForeign.append((x, y))
                lPlots = lOpen or lIndian or lForeign
                if (not lPlots):
                        return
                tSpawn = lPlots[utils.getFakeRandNum(len(lPlots), 'Huna invasion')]
                # One shared entry point keeps the invasion together. Three
                # cavalry pillage; the rest of the force can assault cities.
                lArmy = ((con.iHorseArcher, 4, UnitAITypes.UNITAI_ATTACK_CITY),
                         (con.iHorseArcher, 3, UnitAITypes.UNITAI_PILLAGE),
                         (con.iSwordsman, 3, UnitAITypes.UNITAI_ATTACK_CITY),
                         (gc.getInfoTypeForString("UNIT_LIGHT_SPEARMAN"), 2, UnitAITypes.UNITAI_COUNTER))
                if REPORTING_ENABLED:
                    import GameObserver
                iFlanking1 = gc.getInfoTypeForString("PROMOTION_FLANKING1")
                iFlanking2 = gc.getInfoTypeForString("PROMOTION_FLANKING2")
                for iUnit, iCount, iAI in lArmy:
                        for i in range(iCount):
                                unit = pBarbarian.initUnit(iUnit, tSpawn[0], tSpawn[1], iAI, DirectionTypes.DIRECTION_SOUTH)
                                unit.setScriptData("RFCMP_HUNA_INVASION")
                                if (iUnit == con.iHorseArcher):
                                        unit.setHasPromotion(iFlanking1, True)
                                        unit.setHasPromotion(iFlanking2, True)
                        if REPORTING_ENABLED:
                            GameObserver.record_mechanic('scripted_spawn', iBarbarian,
                                    {'unit': iUnit, 'count': iCount,
                                     'x': tSpawn[0], 'y': tSpawn[1],
                                     'region': geo.value('Barbs.checkHunaInvasion.location_1'), 'period': 0})
                CyInterface().addMessage(iTarget, True, con.iDuration,
                        CyTranslator().getText("TXT_KEY_HUNA_INVASION_ARRIVAL", ()),
                        "", 0, "", ColorTypes(con.iOrange), tSpawn[0], tSpawn[1], True, True)


        def getCity(self, tCoords): #by LOQ
                'Returns a city at coordinates tCoords.'
                return CyGlobalContext().getMap().plot(tCoords[0], tCoords[1]).getPlotCity()

        def foundCity(self, iCiv, lCity, name, iTurn, iPopulation, iUnitType, iNumUnits):
                if iCiv == con.iIndependent2: iCiv = con.iIndependent
                if ((iTurn == lCity[2] + lCity[3]) and (lCity[3]<geo.turns(10))):
                        #print self.checkRegion(tUr)
                        bResult, lCity[3] = self.checkRegion(lCity)
                        if (bResult == True):
                                pCiv = gc.getPlayer(iCiv)
                                pCiv.found(lCity[0], lCity[1])
                                city = self.getCity((lCity[0], lCity[1]))
                                if city.isNone():
                                        return False
                                city.setName(name, False)
                                if (iPopulation != 1):
                                        city.setPopulation(iPopulation)
                                if (iNumUnits > 0):
                                        for i in range(iNumUnits):
                                                pCiv.initUnit(iUnitType, lCity[0], lCity[1],
                                                              UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
                                return True
                        if (bResult == False) and (lCity[3] == -1):
                                return False
                               

        def checkRegion(self, tCity):
                cityPlot = gc.getMap().plot(tCity[0], tCity[1])
                if cityPlot.isNone() or cityPlot.isWater() or cityPlot.isPeak() or cityPlot.isImpassable():
                        return (False, -1)
                iNumUnitsInAPlot = cityPlot.getNumUnits()
##                print iNumUnitsInAPlot
                
                #checks if the plot already belongs to someone
                if (cityPlot.isOwned()):
                        if (cityPlot.getOwner() != iBarbarian ):
                                return (False, -1)
                    
##                #checks if there's a unit on the plot
                if (iNumUnitsInAPlot):
                        for i in range(iNumUnitsInAPlot):
                                unit = cityPlot.getUnit(i)
                                iOwner = unit.getOwner()
                                if (iOwner == iBarbarian):
                                        return (False, tCity[3]+geo.turns(1))
                                #pOwner = gc.getPlayer(iOwner)
                                #if (pOwner.isHuman()):
                                #        return (False, tCity[3]+1)                    

                #checks the surroundings and allows only AI units
                for x in range(tCity[0]-1, tCity[0]+2):
                        for y in range(tCity[1]-1, tCity[1]+2):
                                currentPlot=gc.getMap().plot(x,y)
                                if (currentPlot.isCity()):
                                        return (False, -1)                                
                                iNumUnitsInAPlot = currentPlot.getNumUnits()
                                if (iNumUnitsInAPlot):
                                        for i in range(iNumUnitsInAPlot):
                                                unit = currentPlot.getUnit(i)
                                                iOwner = unit.getOwner()
                                                pOwner = gc.getPlayer(iOwner)
                                                if (pOwner.isHuman()):
                                                        return (False, tCity[3]+geo.turns(1))
                return (True, tCity[3])



        def spawnWildlife(self, iUnit, iFirstCorner, iSecondCorner, iTurn, iPeriod, iOffset):
                if geo.historyTurn(iTurn) % iPeriod != iOffset:
                        return
                tTopLeft = geo.value('Barbs.checkTurn.location_%d' % iFirstCorner)
                tBottomRight = geo.value('Barbs.checkTurn.location_%d' % iSecondCorner)
                _, plots = utils.squareSearch(tTopLeft, tBottomRight, utils.outerInvasion, [])
                if not plots:
                        return
                x, y = plots[utils.getFakeRandNum(len(plots), 'Spawn wildlife')]
                pBarbarian.initUnit(iUnit, x, y, UnitAITypes.NO_UNITAI, DirectionTypes.DIRECTION_SOUTH)
                if REPORTING_ENABLED:
                        import GameObserver
                        GameObserver.record_mechanic('scripted_spawn', iBarbarian,
                                {'unit': iUnit, 'count': 1, 'x': x, 'y': y,
                                 'region': [tTopLeft, tBottomRight], 'period': iPeriod})


        def killNeighbours(self, tCoords):
                'Kills all units in the neigbbouring tiles of plot (as well as plot itself) so late starters have some space.'
                for x in range(tCoords[0]-1, tCoords[0]+2):        # from x-1 to x+1
                        for y in range(tCoords[1]-1, tCoords[1]+2):	# from y-1 to y+1
                                killPlot = CyMap().getPlot(x, y)
                                for i in range(killPlot.getNumUnits()):
                                        unit = killPlot.getUnit(0)	# 0 instead of i because killing units changes the indices
                                        unit.kill(False, iBarbarian)

