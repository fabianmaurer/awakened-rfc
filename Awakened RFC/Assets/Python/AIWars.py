# Rhye's and Fall of Civilization - AI Wars

from CvPythonExtensions import *
import ScenarioGeography as geo
import CvUtil
import PyHelpers        # LOQ
import Popup
import cPickle as pickle
import Consts as con
import RFCUtils

# globals
gc = CyGlobalContext()
PyPlayer = PyHelpers.PyPlayer	# LOQ
utils = RFCUtils.RFCUtils()

### Constants ###


geo.bindDate(globals(), 'iStartTurn', con._timeValues['i600BC'])
iMinIntervalEarly = 15
iMaxIntervalEarly = 30
iMinIntervalLate = 40
iMaxIntervalLate = 60
iThreshold = 100
iMinValue = 30
iNumPlayers = con.iNumMajorPlayers
iIndependent = con.iIndependent
iIndependent2 = con.iIndependent2
iNumTotalPlayers = con.iNumTotalPlayers


geo.bind(globals(), 'tWarsMap', 'AIWars.tWarsMap')

class AIWars:

        def getAttackingCivsArray( self, iCiv ):
                scriptDict = pickle.loads( gc.getGame().getScriptData() )
                return scriptDict['lAttackingCivsArray'][iCiv]

        def setAttackingCivsArray( self, iCiv, iNewValue ):
                scriptDict = pickle.loads( gc.getGame().getScriptData() )
                scriptDict['lAttackingCivsArray'][iCiv] = iNewValue
                gc.getGame().setScriptData( pickle.dumps(scriptDict) )                
                
        def getNextTurnAIWar( self ):
                scriptDict = pickle.loads( gc.getGame().getScriptData() )
                return scriptDict['iNextTurnAIWar']

        def setNextTurnAIWar( self, iNewValue ):
                scriptDict = pickle.loads( gc.getGame().getScriptData() )
                scriptDict['iNextTurnAIWar'] = iNewValue
                gc.getGame().setScriptData( pickle.dumps(scriptDict) )

        def setup(self):
                iTurn = iStartTurn
                if (gc.getGame().getStartTurn() != 0):  #late start condition
                        iTurn = con.i350BC #(RFCMP)
                        if (gc.getPlayer(con.iCeltia).getCivilizationType() == 4): #late start condition (RFCMP)
                                iTurn = con.i900AD
                iTurn = max(iTurn, gc.getGame().getStartTurn())
                self.setNextTurnAIWar(iTurn + geo.turns(utils.getFakeRandNum(iMaxIntervalEarly-iMinIntervalEarly, 'random turn')))



        def checkTurn(self, iGameTurn):

                #turn automatically peace on between independent cities and all the major civs
                if (geo.historyTurn(iGameTurn) % 20 == 7):
                        utils.restorePeaceHuman(con.iIndependent2, False)
                if (geo.historyTurn(iGameTurn) % 20 == 14):
                        utils.restorePeaceHuman(con.iIndependent, False)
                if (geo.historyTurn(iGameTurn) % 60 == 55 and iGameTurn > geo.dateTurn(50)):
                        utils.restorePeaceAI(con.iIndependent, False)
                if (geo.historyTurn(iGameTurn) % 60 == 30 and iGameTurn > geo.dateTurn(50)):
                        utils.restorePeaceAI(con.iIndependent2, False)
                #RFCMP
##                #turn automatically war on between independent cities and some AI major civs
##                if (iGameTurn % 13 == 6 and iGameTurn > 50): #1 turn after restorePeace()
##                        utils.minorWars(con.iIndependent)
##                if (iGameTurn % 13 == 11 and iGameTurn > 50): #1 turn after restorePeace()
##                        utils.minorWars(con.iIndependent2)

                if (iGameTurn == con.i1500AD or iGameTurn == con.i1850AD):
                        for iLoopCiv in range( iNumPlayers ):
                                self.setAttackingCivsArray(iLoopCiv, max(0,self.getAttackingCivsArray(iLoopCiv) - con.tAggressionLevel[iLoopCiv])) 

                     
                if (iGameTurn == self.getNextTurnAIWar()):
                    
                        if (iGameTurn > con.i1600AD): #longer periods due to globalization of contacts
                                iMinInterval = iMinIntervalLate
                                iMaxInterval = iMaxIntervalLate
                        else:
                                iMinInterval = iMinIntervalEarly
                                iMaxInterval = iMaxIntervalEarly

                        #skip if in a world war already
                        if (iGameTurn > con.i1500AD):
                                numCivsAtWar = 0
                                gc.getGame().countCivPlayersAlive()
                                for iLoopCiv in range( iNumPlayers ):
                                        tLoopCiv = gc.getTeam(gc.getPlayer(iLoopCiv).getTeam())
                                        if (tLoopCiv.getAtWarCount(True) != 0):
                                                numCivsAtWar += 1
                                if (numCivsAtWar*100/gc.getGame().countCivPlayersAlive() > 50): #more than half at war with someone
                                        print("Skipping AIWar (WW)")
                                        self.setNextTurnAIWar(iGameTurn + geo.turns(iMinInterval) + geo.turns(utils.getFakeRandNum(iMaxInterval-iMinInterval, 'random turn')))
                                        return                                                             
                            
                        iCiv, iTargetCiv = self.pickCivs()
                        if (iTargetCiv >= 0 and iTargetCiv <= iNumTotalPlayers):
                                self.initWar(iCiv, iTargetCiv, iGameTurn, iMaxInterval, iMinInterval)
                                return
                        else:
                                print ("AIWars iTargetCiv missing", iCiv)
                                iCiv, iTargetCiv = self.pickCivs()
                                if (iTargetCiv >= 0 and iTargetCiv <= iNumTotalPlayers):
                                        self.initWar(iCiv, iTargetCiv, iGameTurn, iMaxInterval, iMinInterval)
                                        return
                                else:
                                        print ("AIWars iTargetCiv missing again", iCiv)

                        #make sure we don't miss this
                        print("Skipping AIWar")
                        self.setNextTurnAIWar(iGameTurn + geo.turns(iMinInterval) + geo.turns(utils.getFakeRandNum(iMaxInterval-iMinInterval, 'random turn')))


        def pickCivs(self): 
                iCiv = -1
                iTargetCiv = -1
                iCiv = self.chooseAttackingPlayer()
                if (iCiv >= 0 and iCiv <= iNumPlayers):
                        iTargetCiv = self.checkGrid(iCiv)
                        return (iCiv, iTargetCiv)
                else:
                        print ("AIWars iCiv missing", iCiv)
                        return (-1, -1)

        def initWar(self, iCiv, iTargetCiv, iGameTurn, iMaxInterval, iMinInterval): 
                gc.getTeam(gc.getPlayer(iCiv).getTeam()).declareWar(iTargetCiv, True, -1) ##False?
                self.setNextTurnAIWar(iGameTurn + geo.turns(iMinInterval) + geo.turns(utils.getFakeRandNum(iMaxInterval-iMinInterval, 'random turn')))
                print("Setting AIWar", iCiv, "attacking", iTargetCiv)

##        def initArray(self):
##                for k in range( iNumPlayers ):
##                        grid = []                
##                        for j in range( 68 ):
##                                line = []
##                                for i in range( 124 ):
##                                        line.append( gc.getPlayer(iCiv).getSettlersMaps( 67-j, i ) )
##                                grid.append( line )
##                        self.lSettlersMap.append( grid )
##                print self.lSettlersMap




        def chooseAttackingPlayer(self): 
                #finding max teams ever alive (countCivTeamsEverAlive() doesn't work as late human starting civ gets killed every turn)
                iMaxCivs = iNumPlayers
                for i in range( iNumPlayers ):
                        j = iNumPlayers -1 - i
                        if (gc.getPlayer(j).isAlive()):
                                iMaxCivs = j
                                break 
                #print ("iMaxCivs", iMaxCivs)
                
                if (gc.getGame().countCivPlayersAlive() <= 2):
                        return -1
                else:
                        iRndnum = utils.getFakeRandNum(iMaxCivs, 'attacking civ index') 
                        #print ("iRndnum", iRndnum)
                        iAlreadyAttacked = -100
                        iMin = 100
                        iCiv = -1
                        for i in range( iRndnum, iRndnum + iMaxCivs ):
                                iLoopCiv = i % iMaxCivs
                                if (gc.getPlayer(iLoopCiv).isAlive() and not gc.getPlayer(iLoopCiv).isHuman()):
                                        if (utils.getPlagueCountdown(iLoopCiv) >= -10 and utils.getPlagueCountdown(iLoopCiv) <= 0): #civ is not under plague or quit recently from it
                                                iAlreadyAttacked = self.getAttackingCivsArray(iLoopCiv)
                                                if (utils.isAVassal(iLoopCiv)):
                                                        iAlreadyAttacked += 1 #less likely to attack
                                                if (iLoopCiv == con.iPortugal or iLoopCiv == con.iNetherlands):
                                                        iAlreadyAttacked += 1 #less likely to attack, would cripple them
                                                #check if a world war is already in place
                                                iNumAlreadyWar = 0
                                                tLoopCiv = gc.getTeam(gc.getPlayer(iLoopCiv).getTeam())
                                                for kLoopCiv in range( iNumPlayers ):
                                                        if (tLoopCiv.isAtWar(kLoopCiv)):
                                                                iNumAlreadyWar += 1
                                                if (iNumAlreadyWar >= 5):
                                                        iAlreadyAttacked += 2 #much less likely to attack
                                                elif (iNumAlreadyWar >= 3):
                                                        iAlreadyAttacked += 1 #less likely to attack
                                                            
                                                if (iAlreadyAttacked < iMin):
                                                        iMin = iAlreadyAttacked
                                                        iCiv = iLoopCiv
                        #print ("attacking civ", iCiv)
                        if (iAlreadyAttacked != -100):
                                self.setAttackingCivsArray(iCiv, iAlreadyAttacked + 1)                        
                                return iCiv
                        else:
                                return -1
                return -1
                    
             

        def checkGrid(self, iCiv):
                pCiv = gc.getPlayer(iCiv)
                tCiv = gc.getTeam(pCiv.getTeam())
                iGameTurn = gc.getGame().getGameTurn()
                bPunicCampaign = (iCiv == con.iCarthage and geo.base_profile_name() == 'Earth200x110' and
                                  iGameTurn >= con.tBirth[con.iCarthage] + geo.turns(20) and iGameTurn <= con.i300AD)
                bArabianCampaign = (iCiv == con.iArabia)
                lTargetCivs = []
                #lTargetCivs = con.l0ArrayTotal

                #clean it, sometimes it takes old values in memory
                for k in range( iNumTotalPlayers ):
                        lTargetCivs.append(0)
                        #lTargetCivs[k] = 0

                ##set alive civs to 1 to differentiate them from dead civs
                for k in range( iNumPlayers ):
                        if (gc.getPlayer(k).isAlive() and tCiv.isHasMet(k)): #canContact here?
                                if (lTargetCivs[k] == 0):
                                        lTargetCivs[k] = 1
                for k in range( iNumTotalPlayers ):
                        if (k >= iNumPlayers):
                                if (gc.getPlayer(k).isAlive() and tCiv.isHasMet(k)):
                                        lTargetCivs[k] = 1

                ##set master or vassal to 0
                for k in range( iNumPlayers ):                                
                        if (gc.getTeam(gc.getPlayer(k).getTeam()).isVassal(iCiv) or tCiv.isVassal(k)):
                                 lTargetCivs[k] = 0

                #if already at war
                for k in range( iNumTotalPlayers ): 
                        if (tCiv.isAtWar(k)):
                                lTargetCivs[k] = 0

                lTargetCivs[iCiv] = 0
                                
                for j in range(geo.height()):
                        for i in range(geo.width()):
                                pPlot = gc.getMap().plot(i, j)
                                iOwner = pPlot.getOwner()
                                if (iOwner >= 0 and iOwner < iNumTotalPlayers and iOwner != iCiv):
                                        if (lTargetCivs[iOwner] > 0):
                                                lTargetCivs[iOwner] += tWarsMap[iCiv][(geo.height() - 1) - j][i]
                                                # Prefer actual western Mediterranean footholds
                                                # over broad inland territory. The ordinary
                                                # contact, vassal, attitude and peace checks apply.
                                                if (bPunicCampaign and
                                                    ((81 <= i <= 88 and 65 <= j <= 68) or
                                                     (93 <= i <= 95 and 67 <= j <= 69) or
                                                     (96 <= i <= 98 and 65 <= j <= 66)) and
                                                    pPlot.isCity() and pPlot.isCoastalLand()):
                                                        lTargetCivs[iOwner] += 60
                                                # Egypt must be conquered rather than inherited at birth.
                                                # Prefer its cities regardless of their current owner.
                                                if (bArabianCampaign and 65 <= i <= 72 and 30 <= j <= 37 and
                                                    pPlot.isCity()):
                                                        lTargetCivs[iOwner] += 60
                                                
                #there are other routines for this
                #RFCMP
                #lTargetCivs[iIndependent] /= 3
                #lTargetCivs[iIndependent2] /= 3

                #can they attack civs with lost contact?
                for k in range( iNumPlayers ): 
                        if (not pCiv.canContact(k)):
                                lTargetCivs[k] /= 8

                #print(lTargetCivs)
                
                #normalization
                iMaxTempValue = -1
                for k in range( iNumTotalPlayers ):
                        if (lTargetCivs[k] > iMaxTempValue):
                                iMaxTempValue = lTargetCivs[k]
                #print(iMaxTempValue)
                if (iMaxTempValue > 0):
                        for k in range( iNumTotalPlayers ):
                                if (lTargetCivs[k] > 0):
                                        #lTargetCivs[k] *= 500 #non va!
                                        #lTargetCivs[k] / iMaxTempValue
                                        lTargetCivs[k] = lTargetCivs[k]*500/iMaxTempValue
                                        
                #print(lTargetCivs)
                
                for iLoopCiv in range( iNumTotalPlayers ):

                        if (lTargetCivs[iLoopCiv] <= 0):
                                continue
                            
                        #add a random value
                        if (lTargetCivs[iLoopCiv] <= iThreshold):
                                lTargetCivs[iLoopCiv] += utils.getFakeRandNum(100, 'random modifier')
                        if (lTargetCivs[iLoopCiv] > iThreshold):
                                lTargetCivs[iLoopCiv] += utils.getFakeRandNum(300, 'random modifier')
                        #balanced with attitude
                        attitude = 2*(pCiv.AI_getAttitude(iLoopCiv) - 2)
                        if (attitude > 0):
                                lTargetCivs[iLoopCiv] /= attitude
                        #exploit plague
                        if (utils.getPlagueCountdown(iLoopCiv) > 0 or utils.getPlagueCountdown(iLoopCiv) < -10 and not (gc.getGame().getGameTurn() <= con.tBirth[iLoopCiv] + geo.turns(20))):
                                lTargetCivs[iLoopCiv] *= 3
                                lTargetCivs[iLoopCiv] /= 2

                        #balanced with master's attitude
                        for j in range( iNumTotalPlayers ):
                                if (tCiv.isVassal(j)):
                                        attitude = 2*(gc.getPlayer(j).AI_getAttitude(iLoopCiv) - 2)
                                        if (attitude > 0):
                                                lTargetCivs[iLoopCiv] /= attitude

                        #if already at war 
                        if (not tCiv.isAtWar(iLoopCiv)):
                                #consider peace counter
                                iCounter = min(7,max(1,tCiv.AI_getAtPeaceCounter(iLoopCiv)))
                                if (iCounter <= 7):
                                        lTargetCivs[iLoopCiv] *= 20 + 10*iCounter
                                        lTargetCivs[iLoopCiv] /= 100
                                        
                        #if under pact
                        if (tCiv.isDefensivePact(iLoopCiv)):
                                lTargetCivs[iLoopCiv] /= 4
                        #if friend of a friend
##                        for jLoopCiv in range( iNumTotalPlayers ):
##                                if (tCiv.isDefensivePact(jLoopCiv) and gc.getTeam(gc.getPlayer(iLoopCiv).getTeam()).isDefensivePact(jLoopCiv)):
##                                        lTargetCivs[iLoopCiv] /= 2
                                
                        #spare them
                        if (iLoopCiv == con.iNetherlands or iLoopCiv == con.iPortugal):
                                lTargetCivs[iLoopCiv] *= 4
                                lTargetCivs[iLoopCiv] /= 5
                        #no suicide
                        if (iCiv == con.iNetherlands):
                                if (iLoopCiv == con.iFrance or iLoopCiv == con.iGermany):
                                        lTargetCivs[iLoopCiv] *= 1
                                        lTargetCivs[iLoopCiv] /= 2
                        if (iCiv == con.iPortugal):
                                if (iLoopCiv == con.iSpain):
                                        lTargetCivs[iLoopCiv] *= 1
                                        lTargetCivs[iLoopCiv] /= 2
                                
                                
                #print(lTargetCivs)
                
                #find max
                iMaxValue = 0
                iTargetCiv = -1
                for iLoopCiv in range( iNumTotalPlayers ):
                        if (lTargetCivs[iLoopCiv] > iMaxValue):
                                iMaxValue = lTargetCivs[iLoopCiv]
                                iTargetCiv = iLoopCiv

                #print ("maxvalue", iMaxValue)
                #print("target civ", iTargetCiv)

                if (iMaxValue >= iMinValue):
                        return iTargetCiv
                return -1

                                        
	    
        def forgetMemory(self, iTech, iPlayer):
                if (iTech == con.iCommunism or iTech == con.iMassMedia):
                        for iLoopCiv in range( iNumPlayers ):
                                pPlayer = gc.getPlayer(iPlayer)
                                if (pPlayer.AI_getMemoryCount(iLoopCiv,0) > 0):
                                        pPlayer.AI_changeMemoryCount(iLoopCiv,0,-1)
                                if (pPlayer.AI_getMemoryCount(iLoopCiv,1) > 0):
                                        pPlayer.AI_changeMemoryCount(iLoopCiv,1,-1)


