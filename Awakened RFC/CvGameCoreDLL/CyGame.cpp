//
// Python wrapper class for CvGame 
// 

#include "CvGameCoreDLL.h"
#include "CvHistoricalCalendar.h"
#include "CyGame.h"
#include "CvLandBattle.h"
#include "CvUnitMastery.h"
#include "CvDLLEngineIFaceBase.h"
#include "CvDLLInterfaceIFaceBase.h"
#include "CvGameAI.h"
#include "CvRhyes.h"
#include "CyGlobalContext.h"
#include "CyPlayer.h"
//#include "CvEnums.h"
#include "CyCity.h"
#include "CyDeal.h"
#include "CyReplayInfo.h"
#include "CvReplayInfo.h"
#include "CyPlot.h"
#include "CyUnit.h"

CyGame::CyGame() : m_pGame(NULL)
{
	m_pGame = &GC.getGameINLINE();
}

CyGame::CyGame(CvGame* pGame) : m_pGame(pGame)
{

}

CyGame::CyGame(CvGameAI* pGame) : m_pGame(pGame)
{

}

int CyGame::getUnitMasteryMaxLevel(int iTech) const
{
    return iTech >= 0 && iTech < GC.getNumTechInfos() ? UnitMastery::maxLevel((TechTypes)iTech) : 0;
}

std::wstring CyGame::getUnitMasteryName(int iTech, int iTeam) const
{
    return iTech >= 0 && iTech < GC.getNumTechInfos() ?
        UnitMastery::researchName((TechTypes)iTech, (TeamTypes)iTeam) : CvWString();
}

bool CyGame::isLandBattleWidthTech(int iTech) const
{
	return ::isLandBattleWidthTech((TechTypes)iTech);
}

namespace
{
	boost::python::tuple landCombatProfileTuple(const LandCombatProfile& kProfile)
	{
		return boost::python::make_tuple(kProfile.attack, kProfile.armor, kProfile.penetration,
			kProfile.accuracy, kProfile.cover, kProfile.reach, kProfile.weapon != MELEE_WEAPON);
	}
}

boost::python::tuple CyGame::getLandCombatProfile(int iUnit) const
{
	const LandCombatProfile* pProfile = ::getLandCombatProfile((UnitTypes)iUnit);
	return pProfile == NULL ? boost::python::tuple() : landCombatProfileTuple(*pProfile);
}

boost::python::tuple CyGame::getLandCombatUnitProfile(const CyUnit* pUnit) const
{
	const CvUnit* pNative = pUnit == NULL ? NULL : pUnit->getUnit();
	if (pNative == NULL || ::getLandCombatProfile(pNative->getUnitType()) == NULL)
		return boost::python::tuple();
	return landCombatProfileTuple(::getLandCombatProfile(*pNative));
}

boost::python::tuple CyGame::takeLandBattlePhase(int iSkipPlot)
{
	LandBattlePhase kPhase;
	if (m_pGame == NULL || !m_pGame->takeLandBattlePhase(kPhase, iSkipPlot))
		return boost::python::tuple();
	const int iTotal = kPhase.strength[0] + kPhase.strength[1];
	const int iShare = iTotal == 0 ? 50 : (int)((__int64)100 * kPhase.strength[0] / iTotal);
	const int iBeforeTotal = kPhase.before[0] + kPhase.before[1];
	const int iBeforeShare = iBeforeTotal == 0 ? 50 : (int)((__int64)100 * kPhase.before[0] / iBeforeTotal);
	boost::python::list aActors;
	for (size_t i = 0; i < kPhase.attacks.size(); ++i)
		aActors.append(boost::python::make_tuple((int)kPhase.attacks[i].eOwner, kPhase.attacks[i].iID));
	boost::python::list aDamage;
	for (size_t i = 0; i < kPhase.damage.size(); ++i)
		aDamage.append(boost::python::make_tuple((int)kPhase.damage[i].unit.eOwner, kPhase.damage[i].unit.iID,
			kPhase.damage[i].damage, kPhase.damage[i].impactDelay));
	return boost::python::make_tuple(kPhase.plot, kPhase.phase, kPhase.round, kPhase.player[0], kPhase.player[1],
		iBeforeShare, iShare, kPhase.losses[0], kPhase.losses[1], aActors, aDamage, kPhase.endSlice);
}

boost::python::tuple CyGame::getLandBattlePreview() const
{
	if (m_pGame == NULL || m_pGame->getActivePlayer() == NO_PLAYER) return boost::python::tuple();
	CvDLLInterfaceIFaceBase& kInterface = *gDLL->getInterfaceIFace();
	const CvPlot* pMouse = kInterface.getMouseOverPlot();
	const CvUnit* pSelected = kInterface.getHeadSelectedUnit();
	const CvPlot* pSelectedBattle = pSelected == NULL ? NULL : m_pGame->getLandBattlePlot(*pSelected);
	const CvPlot* pCamera = kInterface.getLookAtPlot();
	const CvPlot* apCandidates[] = { pMouse, pSelectedBattle, pCamera };
	LandBattlePhase kStatus;
	for (int i = 0; i < 3; ++i)
	{
		const CvPlot* pPlot = apCandidates[i];
		if (pPlot == NULL || (i > 0 && pPlot == pMouse) || (i == 2 && pPlot == pSelectedBattle)) continue;
		if (m_pGame->getLandBattleStatus(*pPlot, kStatus))
		{
			const int iTotal = kStatus.strength[0] + kStatus.strength[1];
			const int iShare = iTotal == 0 ? 50 : (int)((__int64)100 * kStatus.strength[0] / iTotal);
			return boost::python::make_tuple(kStatus.player[0], kStatus.player[1], iShare, kStatus.round, kStatus.plot);
		}
	}

	const CvSelectionGroup* pGroup = kInterface.getSelectionList();
	if (pMouse == NULL || pGroup == NULL || pSelected == NULL || pSelected->getOwnerINLINE() != m_pGame->getActivePlayer())
		return boost::python::tuple();
	const int iRatio = m_pGame->landBattleEstimate(*pGroup, *pMouse, false, true);
	if (iRatio < 0) return boost::python::tuple();
	const TeamTypes eTeam = pSelected->getTeam();
	for (CLLNode<IDInfo>* pNode = pMouse->headUnitNode(); pNode != NULL; pNode = pMouse->nextUnitNode(pNode))
	{
		const CvUnit* pUnit = ::getUnit(pNode->m_data);
		if (pUnit != NULL && pUnit->canDefend() && pUnit->isEnemy(eTeam, pMouse) && !pUnit->isInvisible(eTeam, false))
			return boost::python::make_tuple(pSelected->getOwnerINLINE(), pUnit->getOwnerINLINE(),
				(int)((__int64)100 * iRatio / (100 + (__int64)iRatio)), 0, -1);
	}
	return boost::python::tuple();
}

namespace
{
	NiPoint3 crossed(const NiPoint3& a, const NiPoint3& b)
	{
		return NiPoint3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
	}

	class LandBattleMapProjection
	{
	public:
		LandBattleMapProjection(const NiPoint3& kEye, int iWidth, int iHeight)
			: eye(kEye), width(iWidth), height(iHeight), wrapX(0), wrapY(0)
		{
			float fWidth, fHeight;
			gDLL->getEngineIFace()->GetLandscapeGameDimensions(fWidth, fHeight);
			if (GC.getMapINLINE().isWrapXINLINE()) wrapX = fWidth;
			if (GC.getMapINLINE().isWrapYINLINE()) wrapY = fHeight;
		}

		bool readViewport()
		{
			// Sample away from the horizon and retry closer to the centre or lower on the map.
			static const int aSamples[][4] = { { 37, 49, 63, 71 }, { 43, 54, 57, 68 }, { 39, 65, 61, 79 } };
			for (size_t i = 0; i < sizeof(aSamples) / sizeof(aSamples[0]); ++i)
				if (calibrate(width * aSamples[i][0] / 100, height * aSamples[i][1] / 100,
					width * aSamples[i][2] / 100, height * aSamples[i][3] / 100)) return true;
			return false;
		}

		bool project(const NiPoint3& kPoint, float& x, float& y) const
		{
			const NiPoint3 kRay = rayTo(kPoint);
			const float a = kRay * u;
			const float b = kRay * v;
			const float c = kRay * w;
			const float fDepth = a + b + c;
			if (fDepth <= 0.00001f) return false;
			x = left + spanX * b / fDepth;
			y = top + spanY * c / fDepth;
			return true;
		}

	private:
		bool calibrate(int x0, int y0, int x1, int y1)
		{
			CvDLLEngineIFaceBase& kEngine = *gDLL->getEngineIFace();
			NiPoint3 aPoints[4], kCentre;
			const int xMid = (x0 + x1) / 2, yMid = (y0 + y1) / 2;
			if (kEngine.pickPlot(x0, y0, aPoints[0]) == NULL || kEngine.pickPlot(x1, y0, aPoints[1]) == NULL ||
				kEngine.pickPlot(x0, y1, aPoints[2]) == NULL || kEngine.pickPlot(x1, y1, aPoints[3]) == NULL ||
				kEngine.pickPlot(xMid, yMid, kCentre) == NULL) return false;

			NiPoint3 aRays[4];
			for (int i = 0; i < 4; ++i)
			{
				aRays[i] = rayTo(aPoints[i]);
				if (aRays[i].Unitize() <= 0.00001f) return false;
			}

			// Express rays in the first three corner rays' basis. At the fourth corner,
			// homogeneous screen coordinates have corner weights (-1, 1, 1).
			const NiPoint3 kFirst = crossed(aRays[1], aRays[2]);
			const NiPoint3 kSecond = crossed(aRays[2], aRays[0]);
			const NiPoint3 kThird = crossed(aRays[0], aRays[1]);
			const float a = -(kFirst * aRays[3]), b = kSecond * aRays[3], c = kThird * aRays[3];
			if (fabs(a) < 0.00001f || fabs(b) < 0.00001f || fabs(c) < 0.00001f) return false;
			u = kFirst / a;
			v = kSecond / b;
			w = kThird / c;
			left = (float)x0;
			top = (float)y0;
			spanX = (float)(x1 - x0);
			spanY = (float)(y1 - y0);

			// Verify the fit with a fifth terrain pick before drawing any screen overlays.
			float x, y;
			return project(kCentre, x, y) && fabs(x - xMid) <= 12.0f && fabs(y - yMid) <= 12.0f;
		}

		NiPoint3 rayTo(const NiPoint3& kPoint) const
		{
			NiPoint3 kRay = kPoint - eye;
			if (wrapX > 0) kRay.x -= wrapX * (float)floor(kRay.x / wrapX + 0.5f);
			if (wrapY > 0) kRay.y -= wrapY * (float)floor(kRay.y / wrapY + 0.5f);
			return kRay;
		}

		const NiPoint3 eye;
		const int width, height;
		float wrapX, wrapY;
		float left, top, spanX, spanY;
		NiPoint3 u, v, w;
	};

#if ARFC_ENABLE_REPORTING
	void traceLandBattleProjection(int iWorldBars, int iScreenBars)
	{
		static int iLastWorldBars = -2, iLastScreenBars = -2;
		if (GC.getGameINLINE().isGameMultiPlayer() ||
			(iLastWorldBars == iWorldBars && iLastScreenBars == iScreenBars)) return;
		iLastWorldBars = iWorldBars;
		iLastScreenBars = iScreenBars;
		CvString szLine;
		szLine.Format("ms=%u unit_overlay camera_fit=%d world_slots=%d screen_slots=%d",
			timeGetTime(), iScreenBars >= 0, iWorldBars, iScreenBars);
		gDLL->logMsg("LandBattlePresentation.log", szLine, false, false);
	}
#endif
}

boost::python::tuple CyGame::getLandBattleMapBars(int iWidth, int iHeight, const NiPoint3& kEye) const
{
	boost::python::list aBattleBars, aUnitBars;
	if (m_pGame == NULL || !GC.IsGraphicsInitialized() || iWidth < 240 || iHeight < 160)
		return boost::python::make_tuple(aBattleBars, aUnitBars);
	std::vector<const CvPlot*> aPlots;
	m_pGame->getVisibleLandBattlePlots(aPlots);
	if (aPlots.empty()) return boost::python::make_tuple(aBattleBars, aUnitBars);
	LandBattleMapProjection kProjection(kEye, iWidth, iHeight);
	if (!kProjection.readViewport())
	{
#if ARFC_ENABLE_REPORTING
		traceLandBattleProjection(-1, -1);
#endif
		return boost::python::make_tuple(aBattleBars, aUnitBars);
	}

	std::vector<LandBattleUnitBar> aWorldBars;
	for (size_t i = 0; i < aPlots.size(); ++i)
	{
		const CvPlot& kPlot = *aPlots[i];
		const int iPlot = GC.getMapINLINE().plotNumINLINE(kPlot.getX_INLINE(), kPlot.getY_INLINE());
		m_pGame->getLandBattleUnitBars(iPlot, aWorldBars);
		NiPoint3 kAnchor = kPlot.getPoint();
		kAnchor.z += 0.44f * GC.getPLOT_SIZE();
		float x, y;
		if (!kProjection.project(kAnchor, x, y) || !(x >= 55 && x <= iWidth - 55 && y >= 32 && y <= iHeight - 30))
			continue;
		LandBattlePhase kStatus;
		if (!m_pGame->getLandBattleStatus(kPlot, kStatus)) continue;
		const int iTotal = kStatus.strength[0] + kStatus.strength[1];
		const int iShare = iTotal == 0 ? 50 : (int)((__int64)100 * kStatus.strength[0] / iTotal);
		aBattleBars.append(boost::python::make_tuple(kStatus.plot, (int)(x + 0.5f), (int)(y + 0.5f),
			kStatus.player[0], kStatus.player[1], iShare));
	}

	int iScreenBars = 0;
	for (size_t i = 0; i < aWorldBars.size(); ++i)
	{
		const LandBattleUnitBar& kBar = aWorldBars[i];
		NiPoint3 kHead = kBar.ground;
		kHead.z += kBar.height;
		float x, y, xGround, yGround;
		if (!kProjection.project(kHead, x, y) || !kProjection.project(kBar.ground, xGround, yGround) ||
			x < 12 || x >= iWidth - 12 || y < 7 || y >= iHeight)
			continue;
		const int iBarWidth = range((int)(fabs(yGround - y) * 0.70f), 12, 22);
		aUnitBars.append(boost::python::make_tuple((int)kBar.unit.eOwner, kBar.unit.iID,
			(int)(x + 0.5f), (int)(y + 0.5f), iBarWidth, kBar.healthPercent));
		++iScreenBars;
	}
#if ARFC_ENABLE_REPORTING
	traceLandBattleProjection((int)aWorldBars.size(), iScreenBars);
#endif
	return boost::python::make_tuple(aBattleBars, aUnitBars);
}

int CyGame::getLandBattleCameraPlot() const
{
	const CvPlot* pPlot = gDLL->getInterfaceIFace()->getLookAtPlot();
	return pPlot == NULL ? -1 : GC.getMapINLINE().plotNumINLINE(pPlot->getX_INLINE(), pPlot->getY_INLINE());
}

void CyGame::lookAtLandBattle(int iPlot, bool bZoom, int iPhase)
{
	if (m_pGame != NULL) m_pGame->lookAtLandBattle(iPlot, bZoom, iPhase);
}

float CyGame::playLandBattleStrikes(int iPlot, int iPhase, const boost::python::list& kAttacks)
{
	std::vector<IDInfo> aUnits;
	const int iCount = PyList_GET_SIZE(kAttacks.ptr());
	for (int i = 0; i < iCount; ++i)
	{
		const boost::python::tuple kActor = boost::python::extract<boost::python::tuple>(kAttacks[i]);
		const int iOwner = boost::python::extract<int>(kActor[0]);
		if (iOwner < 0 || iOwner >= MAX_PLAYERS) continue;
		const int iUnit = boost::python::extract<int>(kActor[1]);
		aUnits.push_back(IDInfo((PlayerTypes)iOwner, iUnit));
	}
	return m_pGame == NULL ? 0.5f : m_pGame->playLandBattleStrikes(iPlot, iPhase, aUnits);
}

void CyGame::updateScore(bool bForce)
{
	if (m_pGame)
	{
		m_pGame->updateScore(bForce);
	}
}

void CyGame::cycleCities(bool bForward, bool bAdd)
{
	if (m_pGame)
		m_pGame->cycleCities(bForward, bAdd);
}

void CyGame::cycleSelectionGroups(bool bClear, bool bForward, bool bWorkers)
{
	if (m_pGame)
		m_pGame->cycleSelectionGroups(bClear, bForward, bWorkers);
}

bool CyGame::cyclePlotUnits(CyPlot* pPlot, bool bForward, bool bAuto, int iCount)
{
	return m_pGame ? m_pGame->cyclePlotUnits(pPlot->getPlot(), bForward, bAuto, iCount) : false;
}

void CyGame::selectionListMove(CyPlot* pPlot, bool bAlt, bool bShift, bool bCtrl)
{
	GC.getGameINLINE().selectionListMove(pPlot->getPlot(), bAlt, bShift, bCtrl);
}

void CyGame::selectionListGameNetMessage(int eMessage, int iData2, int iData3, int iData4, int iFlags, bool bAlt, bool bShift)
{
	GC.getGameINLINE().selectionListGameNetMessage(eMessage, iData2, iData3, iData4, iFlags, bAlt, bShift);
}

void CyGame::selectedCitiesGameNetMessage(int eMessage, int iData2, int iData3, int iData4, bool bOption, bool bAlt, bool bShift, bool bCtrl)
{
	GC.getGameINLINE().selectedCitiesGameNetMessage(eMessage, iData2, iData3, iData4, bOption, bAlt, bShift, bCtrl);
}

void CyGame::cityPushOrder(CyCity* pCity, OrderTypes eOrder, int iData, bool bAlt, bool bShift, bool bCtrl)
{
	GC.getGameINLINE().cityPushOrder(pCity->getCity(), eOrder, iData, bAlt, bShift, bCtrl);
}

int CyGame::getSymbolID(int iSymbol)
{
	if (m_pGame)
	{
		return m_pGame->getSymbolID(iSymbol);
	}

	return -1;
}

int CyGame::getProductionPerPopulation(int /*HurryTypes*/ eHurry)
{
	return m_pGame ? m_pGame->getProductionPerPopulation((HurryTypes) eHurry) : -1;
}

int CyGame::getAdjustedPopulationPercent(int /*VictoryTypes*/ eVictory)
{
	return m_pGame ? m_pGame->getAdjustedPopulationPercent((VictoryTypes) eVictory) : -1;
}

int CyGame::getAdjustedLandPercent(int /* VictoryTypes*/ eVictory)
{
	return m_pGame ? m_pGame->getAdjustedLandPercent((VictoryTypes) eVictory) : -1;
}

bool CyGame::isTeamVote(int /*VoteTypes*/ eVote) const
{
	return m_pGame ? m_pGame->isTeamVote((VoteTypes) eVote) : false;
}

bool CyGame::isChooseElection(int /*VoteTypes*/ eVote) const
{
	return m_pGame ? m_pGame->isChooseElection((VoteTypes) eVote) : false;
}

bool CyGame::isTeamVoteEligible(int /*TeamTypes*/ eTeam, int /*VoteSourceTypes*/ eVoteSource) const
{
	return m_pGame ? m_pGame->isTeamVoteEligible((TeamTypes) eTeam, (VoteSourceTypes)eVoteSource) : false;
}

int CyGame::countPossibleVote(int /*VoteTypes*/ eVote, int /*VoteSourceTypes*/ eVoteSource) const
{
	return m_pGame ? m_pGame->countPossibleVote((VoteTypes) eVote, (VoteSourceTypes)eVoteSource) : -1;
}

int CyGame::getVoteRequired(int /*VoteTypes*/ eVote, int /*VoteSourceTypes*/ eVoteSource) const
{
	return m_pGame ? (int)m_pGame->getVoteRequired((VoteTypes)eVote, (VoteSourceTypes) eVoteSource) : -1;
}

int CyGame::getSecretaryGeneral(int /*VoteSourceTypes*/ eVoteSource) const
{
	return m_pGame ? (int)m_pGame->getSecretaryGeneral((VoteSourceTypes) eVoteSource) : -1;
}

bool CyGame::canHaveSecretaryGeneral(int /*VoteSourceTypes*/ eVoteSource) const
{
	return m_pGame ? (int)m_pGame->canHaveSecretaryGeneral((VoteSourceTypes) eVoteSource) : -1;
}

int CyGame::getVoteSourceReligion(int /*VoteSourceTypes*/ eVoteSource) const
{
	return m_pGame ? (int)m_pGame->getVoteSourceReligion((VoteSourceTypes) eVoteSource) : -1;
}

void CyGame::setVoteSourceReligion(int /*VoteSourceTypes*/ eVoteSource, int /*ReligionTypes*/ eReligion, bool bAnnounce)
{
	if (m_pGame)
	{
		m_pGame->setVoteSourceReligion((VoteSourceTypes)eVoteSource, (ReligionTypes)eReligion, bAnnounce);
	}
}

int CyGame::countCivPlayersAlive()
{
	return m_pGame ? m_pGame->countCivPlayersAlive() : -1;
}

int CyGame::countCivPlayersEverAlive()
{
	return m_pGame ? m_pGame->countCivPlayersEverAlive() : -1;
}

int CyGame::countCivTeamsAlive()
{
	return m_pGame ? m_pGame->countCivTeamsAlive() : -1;
}

int CyGame::countCivTeamsEverAlive()
{
	return m_pGame ? m_pGame->countCivTeamsEverAlive() : -1;
}

int CyGame::countHumanPlayersAlive()
{
	return m_pGame ? m_pGame->countHumanPlayersAlive() : -1;
}

int CyGame::countTotalCivPower()
{
	return m_pGame ? m_pGame->countTotalCivPower() : -1;
}

int CyGame::countTotalNukeUnits()
{
	return m_pGame ? m_pGame->countTotalNukeUnits() : -1;
}

int CyGame::countKnownTechNumTeams(int /*TechTypes*/ eTech)
{
	return m_pGame ? m_pGame->countKnownTechNumTeams((TechTypes) eTech) : -1;
}

int CyGame::getNumFreeBonuses(int /*BuildingTypes*/ eBuilding)
{
	return m_pGame ? m_pGame->getNumFreeBonuses((BuildingTypes) eBuilding) : -1;
}

int CyGame::countReligionLevels(int /*ReligionTypes*/ eReligion)
{
	return m_pGame ? m_pGame->countReligionLevels((ReligionTypes) eReligion) : -1;
}

int CyGame::countCorporationLevels(int /*CorporationTypes*/ eCorporation)
{
	return m_pGame ? m_pGame->countCorporationLevels((CorporationTypes) eCorporation) : -1;
}

int CyGame::calculateReligionPercent(int /*ReligionTypes*/ eReligion)
{
	return m_pGame ? m_pGame->calculateReligionPercent((ReligionTypes) eReligion) : -1;
}

int CyGame::goldenAgeLength()
{
	return m_pGame ? m_pGame->goldenAgeLength() : -1;
}

int CyGame::victoryDelay(int iVictory)
{
	return m_pGame ? m_pGame->victoryDelay((VictoryTypes)iVictory) : -1;
}

int CyGame::getImprovementUpgradeTime(int /*ImprovementTypes*/ eImprovement)
{
	return m_pGame ? m_pGame->getImprovementUpgradeTime((ImprovementTypes) eImprovement) : -1;
}

bool CyGame::canTrainNukes()
{
	return m_pGame ? m_pGame->canTrainNukes() : false;
}

int CyGame::getCurrentEra()
{
	return m_pGame ? (int) m_pGame->getCurrentEra() : (int) NO_ERA;
}

int CyGame::getActiveTeam()
{
	return m_pGame ? (int) m_pGame->getActiveTeam() : (int) NO_TEAM;
}

int /* CivilizationTypes */ CyGame::getActiveCivilizationType()
{
	return m_pGame ? (int) m_pGame->getActiveCivilizationType() : (int) NO_CIVILIZATION;
}

bool CyGame::isNetworkMultiPlayer()
{
	return m_pGame ? m_pGame->isNetworkMultiPlayer() : false;
}

bool CyGame::isGameMultiPlayer()
{
	return m_pGame ? m_pGame->isGameMultiPlayer() : false;
}

bool CyGame::isTeamGame()
{
	return m_pGame ? m_pGame->isTeamGame() : false;
}

bool CyGame::isModem()
{
	return m_pGame ? m_pGame->isModem() : true;	// err on the side of caution
}

void CyGame::setModem(bool bModem)
{
	if (m_pGame)
		m_pGame->setModem(bModem);
}

void CyGame::reviveActivePlayer()
{
	if (m_pGame)
		m_pGame->reviveActivePlayer();
}

int CyGame::getNumHumanPlayers()
{
	return m_pGame ? m_pGame->getNumHumanPlayers() : -1;
}

int CyGame::getGameTurn()
{
	return m_pGame ? m_pGame->getGameTurn() : -1;
}

void CyGame::setGameTurn(int iNewValue)
{
	if (m_pGame)
		m_pGame->setGameTurn(iNewValue);
}

int CyGame::getHistoricalDateTurn(int iReferenceTurn)
{
	return historicalDateTurn(iReferenceTurn);
}

int CyGame::getTurnYear(int iGameTurn)
{
	return  m_pGame ? m_pGame->getTurnYear(iGameTurn) : -1;
}

int CyGame::getGameTurnYear()
{
	return  m_pGame ? m_pGame->getGameTurnYear() : -1;
}

int CyGame::getElapsedGameTurns()
{
	return m_pGame ? m_pGame->getElapsedGameTurns() : -1;
}

int CyGame::getMaxTurns() const
{
	return (NULL != m_pGame ? m_pGame->getMaxTurns() : -1);
}

void CyGame::setMaxTurns(int iNewValue)
{
	if (NULL != m_pGame)
	{
		m_pGame->setMaxTurns(iNewValue);
	}
}

void CyGame::changeMaxTurns(int iChange)
{
	if (NULL != m_pGame)
	{
		m_pGame->changeMaxTurns(iChange);
	}
}

int CyGame::getMaxCityElimination() const
{
	return (NULL != m_pGame ? m_pGame->getMaxCityElimination() : -1);
}

void CyGame::setMaxCityElimination(int iNewValue)
{
	if (NULL != m_pGame)
	{
		m_pGame->setMaxCityElimination(iNewValue);
	}
}

int CyGame::getNumAdvancedStartPoints() const
{
	return (NULL != m_pGame ? m_pGame->getNumAdvancedStartPoints() : -1);
}

void CyGame::setNumAdvancedStartPoints(int iNewValue)
{
	if (NULL != m_pGame)
	{
		m_pGame->setNumAdvancedStartPoints(iNewValue);
	}
}

int CyGame::getStartTurn() const
{
	return (NULL != m_pGame ? m_pGame->getStartTurn() : -1);
}

int CyGame::getStartYear() const
{
	return (NULL != m_pGame ? m_pGame->getStartYear() : -1);
}

void CyGame::setStartYear(int iNewValue)
{
	if (NULL != m_pGame)
	{
		m_pGame->setStartYear(iNewValue);
	}
}

int CyGame::getEstimateEndTurn() const
{
	return (NULL != m_pGame ? m_pGame->getEstimateEndTurn() : -1);
}

void CyGame::setEstimateEndTurn(int iNewValue)
{
	if (NULL != m_pGame)
	{
		m_pGame->setEstimateEndTurn(iNewValue);
	}
}

int CyGame::getTurnSlice() const
{
	return (NULL != m_pGame ? m_pGame->getTurnSlice() : -1);
}

int CyGame::getMinutesPlayed() const
{
	return (NULL != m_pGame ? m_pGame->getMinutesPlayed() : 0);
}

int CyGame::getTargetScore() const
{
	return (NULL != m_pGame ? m_pGame->getTargetScore() : -1);
}

void CyGame::setTargetScore(int iNewValue)
{
	if (NULL != m_pGame)
	{
		m_pGame->setTargetScore(iNewValue);
	}
}

int CyGame::getNumGameTurnActive()
{
	return m_pGame ? m_pGame->getNumGameTurnActive() : -1;
}

int CyGame::countNumHumanGameTurnActive()
{
	return m_pGame ? m_pGame->countNumHumanGameTurnActive() : -1;
}

int CyGame::getNumCities()
{
	return m_pGame ? m_pGame->getNumCities() : -1;
}

int CyGame::getNumCivCities()
{
	return m_pGame ? m_pGame->getNumCivCities() : -1;
}

int CyGame::getTotalPopulation()
{
	return m_pGame ? m_pGame->getTotalPopulation() : -1;
}

int CyGame::getTradeRoutes() const
{
	return m_pGame ? m_pGame->getTradeRoutes() : -1;
}

void CyGame::changeTradeRoutes(int iChange)
{
	if (m_pGame)
		m_pGame->changeTradeRoutes(iChange);
}

int CyGame::getFreeTradeCount() const
{
	return m_pGame ? m_pGame->getFreeTradeCount() : -1;
}

bool CyGame::isFreeTrade() const
{
	return m_pGame ? m_pGame->isFreeTrade() : false;
}

void CyGame::changeFreeTradeCount(int iChange)
{
	if (m_pGame)
		m_pGame->changeFreeTradeCount(iChange);
}

int CyGame::getNoNukesCount() const
{
	return m_pGame ? m_pGame->getNoNukesCount() : -1;
}

bool CyGame::isNoNukes() const
{
	return m_pGame ? m_pGame->isNoNukes() : false;
}

void CyGame::changeNoNukesCount(int iChange)
{
	if (m_pGame)
		m_pGame->changeNoNukesCount(iChange);
}

int CyGame::getSecretaryGeneralTimer(int iVoteSource) const
{
	return m_pGame ? m_pGame->getSecretaryGeneralTimer((VoteSourceTypes)iVoteSource) : -1;
}

int CyGame::getVoteTimer(int iVoteSource) const
{
	return m_pGame ? m_pGame->getVoteTimer((VoteSourceTypes)iVoteSource) : -1;
}

int CyGame::getNukesExploded() const
{
	return m_pGame ? m_pGame->getNukesExploded() : -1;
}

void CyGame::changeNukesExploded(int iChange)
{
	if (m_pGame)
		m_pGame->changeNukesExploded(iChange);
}

int CyGame::getMaxPopulation() const
{
	return (NULL != m_pGame ? m_pGame->getMaxPopulation() : 0);
}

int CyGame::getMaxLand() const
{
	return (NULL != m_pGame ? m_pGame->getMaxLand() : 0);
}

int CyGame::getMaxTech() const
{
	return (NULL != m_pGame ? m_pGame->getMaxTech() : 0);
}

int CyGame::getMaxWonders() const
{
	return (NULL != m_pGame ? m_pGame->getMaxWonders() : 0);
}

int CyGame::getInitPopulation() const
{
	return (NULL != m_pGame ? m_pGame->getInitPopulation() : 0);
}

int CyGame::getInitLand() const
{
	return (NULL != m_pGame ? m_pGame->getInitLand() : 0);
}

int CyGame::getInitTech() const
{
	return (NULL != m_pGame ? m_pGame->getInitTech() : 0);
}

int CyGame::getInitWonders() const
{
	return (NULL != m_pGame ? m_pGame->getInitWonders() : 0);
}

#if ARFC_ENABLE_REPORTING
void CyGame::saveObserverCheckpoint(std::string path)
{
	if (m_pGame && !m_pGame->isGameMultiPlayer())
	{
		CvString filename(path.c_str());
		gDLL->getEngineIFace()->SaveGame(filename, SAVEGAME_NORMAL);
	}
}

void CyGame::setObserverAutoPlay(bool enabled)
{
	if (m_pGame) m_pGame->setObserverAutoPlay(enabled);
}

void CyGame::setObserverRevealMap(bool enabled)
{
	if (m_pGame) m_pGame->setObserverRevealMap(enabled);
}

#endif
int CyGame::getTurnSkipMode() const
{
	return m_pGame ? m_pGame->getTurnSkipMode() : 0;
}

void CyGame::setTurnSkipMode(int iMode)
{
	if (m_pGame) m_pGame->setTurnSkipMode(iMode);
}

bool CyGame::isObserverAutoPlay() const
{
	return m_pGame && m_pGame->isObserverAutoPlay();
}

int CyGame::getAIAutoPlay() const
{
	return (NULL != m_pGame ? m_pGame->getAIAutoPlay() : 0);
}

void CyGame::setAIAutoPlay(int iNewValue)
{
	if (m_pGame)
		m_pGame->setAIAutoPlay(iNewValue);
}

bool CyGame::isScoreDirty() const
{
	return m_pGame ? m_pGame->isScoreDirty() : false;
}

void CyGame::setScoreDirty(bool bNewValue)
{
	if (m_pGame)
		m_pGame->setScoreDirty(bNewValue);
}

bool CyGame::isCircumnavigated() const
{
	return m_pGame ? m_pGame->isCircumnavigated() : false;
}

void CyGame::makeCircumnavigated()								 
{
	if (m_pGame)
		m_pGame->makeCircumnavigated();
}

//Rhye - start
int CyGame::getCircumnavigated()
{
	return m_pGame ? m_pGame->getCircumnavigated() : false;
}

void CyGame::setCircumnavigated(int i)								 
{
	if (m_pGame)
		m_pGame->setCircumnavigated(i);
}
//Rhye - end

bool CyGame::isDiploVote(int /*VoteSourceTypes*/ eVoteSource) const
{
	return m_pGame ? m_pGame->isDiploVote((VoteSourceTypes)eVoteSource) : false;
}

void CyGame::changeDiploVote(int /*VoteSourceTypes*/ eVoteSource, int iChange)
{
	if (m_pGame)
		m_pGame->changeDiploVote((VoteSourceTypes)eVoteSource, iChange);
}

bool CyGame::isDebugMode() const
{
	return m_pGame ? m_pGame->isDebugMode() : false;
}

void CyGame::toggleDebugMode()
{
	if (m_pGame)
		m_pGame->toggleDebugMode();
}

int CyGame::getPitbossTurnTime()
{
	return m_pGame ? m_pGame->getPitbossTurnTime() : -1;
}

void CyGame::setPitbossTurnTime(int iHours)
{
	if (m_pGame)
		m_pGame->setPitbossTurnTime(iHours);
}

bool CyGame::isHotSeat()
{
	return m_pGame ? m_pGame->isHotSeat() : false;
}

bool CyGame::isPbem()
{
	return m_pGame ? m_pGame->isPbem() : false;
}

bool CyGame::isPitboss()
{
	return m_pGame ? m_pGame->isPitboss() : false;
}

bool CyGame::isSimultaneousTeamTurns()
{
	return m_pGame ? m_pGame->isSimultaneousTeamTurns() : false;
}

bool CyGame::isFinalInitialized()
{
	return m_pGame ? m_pGame->isFinalInitialized() : false;
}

int /*PlayerTypes*/ CyGame::getActivePlayer() 
{
	return m_pGame ? (int)m_pGame->getActivePlayer() : -1;
}

void CyGame::setActivePlayer(int /*PlayerTypes*/ eNewValue, bool bForceHotSeat)
{
	if (m_pGame)
		m_pGame->setActivePlayer((PlayerTypes)eNewValue, bForceHotSeat);
}

//Rhye - start (RFCMP)
void CyGame::beginBirthFlip()
{
	if (m_pGame) m_pGame->beginBirthFlip();
}

void CyGame::refreshDroughtIrrigation()
{
	if (m_pGame) m_pGame->refreshDroughtIrrigation();
}

void CyGame::endBirthFlip()
{
	if (m_pGame) m_pGame->endBirthFlip();
}

bool CyGame::transferBirthControl(int oldPlayer, int newPlayer)
{
	return m_pGame && m_pGame->transferBirthControl((PlayerTypes)oldPlayer, (PlayerTypes)newPlayer);
}

//void CyGame::switchActivePlayer(int eOldPlayerNetID, int /*PlayerTypes*/ eNewValue, bool bForceHotSeat)
//{
//	if (m_pGame)
//		m_pGame->switchActivePlayer(eOldPlayerNetID, (PlayerTypes)eNewValue, bForceHotSeat);
//}
void CyGame::switchActivePlayer(int /*PlayerTypes*/ eOldActivePlayer, int /*PlayerTypes*/ eNewValue, bool bForceHotSeat)
{
	if (m_pGame)
		m_pGame->switchActivePlayer((PlayerTypes)eOldActivePlayer, (PlayerTypes)eNewValue, bForceHotSeat);
}
//Rhye - end

int CyGame::getPausePlayer()
{
	return m_pGame ? m_pGame->getPausePlayer() : -1;
}

bool CyGame::isPaused()
{
	return m_pGame ? m_pGame->isPaused() : false;
}

int /*PlayerTypes*/ CyGame::getBestLandUnit() 
{
	return m_pGame ? (int)m_pGame->getBestLandUnit() : -1;
}

int CyGame::getBestLandUnitCombat() 
{
	return m_pGame ? m_pGame->getBestLandUnitCombat() : -1;
}

int /*TeamTypes*/ CyGame::getWinner() 
{
	return m_pGame ? (int)m_pGame->getWinner() : -1;
}

int /*VictoryTypes*/ CyGame::getVictory() 
{
	return m_pGame ? (int)m_pGame->getVictory() : -1;
}

void CyGame::setWinner(int /*TeamTypes*/ eNewWinner, int /*VictoryTypes*/ eNewVictory)
{
	if (m_pGame)
		m_pGame->setWinner((TeamTypes) eNewWinner, (VictoryTypes) eNewVictory);
}

int /*GameStateTypes*/ CyGame::getGameState() 
{
	return m_pGame ? (int)m_pGame->getGameState() : -1;
}

int /* HandicapTypes */ CyGame::getHandicapType()
{
	return m_pGame ? (int) m_pGame->getHandicapType() : (int) NO_HANDICAP;
}

CalendarTypes CyGame::getCalendar() const
{
	return m_pGame ? m_pGame->getCalendar() : CALENDAR_DEFAULT;
}

int /*EraTypes*/ CyGame::getStartEra()
{
	return m_pGame ? m_pGame->getStartEra() : -1;
}

int /*GameSpeedTypes*/ CyGame::getGameSpeedType()
{
	return m_pGame ? m_pGame->getGameSpeedType() : -1;
}

int /*PlayerTypes*/ CyGame::getRankPlayer(int iRank)
{
	return m_pGame ? m_pGame->getRankPlayer(iRank) : -1;
}

int CyGame::getPlayerRank(int /*PlayerTypes*/ ePlayer)
{
	return m_pGame ? m_pGame->getPlayerRank((PlayerTypes)ePlayer) : -1;
}

int CyGame::getPlayerScore(int /*PlayerTypes*/ ePlayer)
{
	return m_pGame ? m_pGame->getPlayerScore((PlayerTypes)ePlayer) : -1;
}

int /*TeamTypes*/ CyGame::getRankTeam(int iRank)
{
	return m_pGame ? m_pGame->getRankTeam(iRank) : -1;
}

int CyGame::getTeamRank(int /*TeamTypes*/ eTeam)
{
	return m_pGame ? m_pGame->getTeamRank((TeamTypes)eTeam) : -1;
}

int CyGame::getTeamScore(int /*TeamTypes*/ eTeam)
{
	return m_pGame ? m_pGame->getTeamScore((TeamTypes)eTeam) : -1;
}

bool CyGame::isOption(int /*GameOptionTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isOption((GameOptionTypes)eIndex) : -1;
}

void CyGame::setOption(int /*GameOptionTypes*/ eIndex, bool bEnabled)
{
	if (m_pGame)
		m_pGame->setOption((GameOptionTypes)eIndex, bEnabled);
}

bool CyGame::isMPOption(int /*MultiplayerOptionTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isMPOption((MultiplayerOptionTypes)eIndex) : -1;
}

bool CyGame::isForcedControl(int /*ForceControlTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isForcedControl((ForceControlTypes)eIndex) : -1;
}

int CyGame::getUnitCreatedCount(int /*UnitTypes*/ eIndex)
{
	return m_pGame ? m_pGame->getUnitCreatedCount((UnitTypes)eIndex) : -1;
}

int CyGame::getUnitClassCreatedCount(int /*UnitClassTypes*/ eIndex)
{
	return m_pGame ? m_pGame->getUnitClassCreatedCount((UnitClassTypes)eIndex) : -1;
}

bool CyGame::isUnitClassMaxedOut(int /*UnitClassTypes*/ eIndex, int iExtra)
{
	return m_pGame ? m_pGame->isUnitClassMaxedOut((UnitClassTypes)eIndex, iExtra) : -1;
}

int CyGame::getBuildingClassCreatedCount(int /*BuildingClassTypes*/ eIndex) 
{
	return m_pGame ? m_pGame->getBuildingClassCreatedCount((BuildingClassTypes) eIndex) : -1;
}

bool CyGame::isBuildingClassMaxedOut(int /*BuildingClassTypes*/ eIndex, int iExtra)
{
	return m_pGame ? m_pGame->isBuildingClassMaxedOut((BuildingClassTypes)eIndex, iExtra) : false;
}

int CyGame::getProjectCreatedCount(int /*ProjectTypes*/ eIndex) 
{
	return m_pGame ? m_pGame->getProjectCreatedCount((ProjectTypes) eIndex) : -1;
}

bool CyGame::isProjectMaxedOut(int /*ProjectTypes*/ eIndex, int iExtra)
{
	return m_pGame ? m_pGame->isProjectMaxedOut((ProjectTypes)eIndex, iExtra) : false;
}

int CyGame::getForceCivicCount(int /*CivicTypes*/ eIndex) 
{
	return m_pGame ? m_pGame->getForceCivicCount((CivicTypes) eIndex) : -1;
}

bool CyGame::isForceCivic(int /*CivicTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isForceCivic((CivicTypes)eIndex) : false;
}

bool CyGame::isForceCivicOption(int /*CivicOptionTypes*/ eCivicOption)
{
	return m_pGame ? m_pGame->isForceCivicOption((CivicOptionTypes)eCivicOption) : false;
}

int CyGame::getVoteOutcome(int /*VoteTypes*/ eIndex) 
{
	return m_pGame ? m_pGame->getVoteOutcome((VoteTypes) eIndex) : NO_PLAYER_VOTE;
}

int CyGame::getReligionGameTurnFounded(int /*ReligionTypes*/ eIndex)
{
	return m_pGame ? m_pGame->getReligionGameTurnFounded((ReligionTypes) eIndex) : -1;
}

bool CyGame::isReligionFounded(int /*ReligionTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isReligionFounded((ReligionTypes) eIndex) : false;
}

bool CyGame::isReligionSlotTaken(int /*ReligionTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isReligionSlotTaken((ReligionTypes) eIndex) : false;
}

int CyGame::getCorporationGameTurnFounded(int /*CorporationTypes*/ eIndex)
{
	return m_pGame ? m_pGame->getCorporationGameTurnFounded((CorporationTypes) eIndex) : -1;
}

bool CyGame::isCorporationFounded(int /*CorporationTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isCorporationFounded((CorporationTypes) eIndex) : false;
}

bool CyGame::isVotePassed(int /*VoteTypes*/ eIndex) const
{
	return m_pGame ? m_pGame->isVotePassed((VoteTypes)eIndex) : false;
}

bool CyGame::isVictoryValid(int /*VictoryTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isVictoryValid((VictoryTypes)eIndex) : false;
}

bool CyGame::isSpecialUnitValid(int /*SpecialUnitTypes*/ eSpecialUnitType)
{
	return m_pGame ? m_pGame->isSpecialUnitValid((SpecialUnitTypes)eSpecialUnitType) : false;
}

void CyGame::makeSpecialUnitValid(int /*SpecialUnitTypes*/ eSpecialUnitType)
{
	if (m_pGame)
		m_pGame->makeSpecialUnitValid((SpecialUnitTypes) eSpecialUnitType);
}

bool CyGame::isSpecialBuildingValid(int /*SpecialBuildingTypes*/ eIndex)
{
	return m_pGame ? m_pGame->isSpecialBuildingValid((SpecialBuildingTypes)eIndex) : false;
}

void CyGame::makeSpecialBuildingValid(int /*SpecialBuildingTypes*/ eIndex)
{
	if (m_pGame)
		m_pGame->makeSpecialBuildingValid((SpecialBuildingTypes) eIndex);
}

bool CyGame::isNukesValid()
{
	return m_pGame ? m_pGame->isNukesValid() : false;
}

void CyGame::makeNukesValid(bool bValid)
{
	if (m_pGame)
		m_pGame->makeNukesValid(bValid);
}

bool CyGame::isInAdvancedStart()
{
	return m_pGame ? m_pGame->isInAdvancedStart() : false;
}

CyCity* CyGame::getHolyCity(int /*ReligionTypes*/ eIndex)
{
	return m_pGame ? new CyCity(m_pGame->getHolyCity((ReligionTypes) eIndex)) : NULL;
}

void CyGame::setHolyCity(int /*ReligionTypes*/ eIndex, CyCity* pNewValue, bool bAnnounce)
{
	if (m_pGame)
		m_pGame->setHolyCity((ReligionTypes) eIndex, pNewValue->getCity(), bAnnounce);
}

void CyGame::clearHolyCity(int /*ReligionTypes*/ eIndex)
{
	if (m_pGame)
		m_pGame->setHolyCity((ReligionTypes) eIndex, NULL, false);
}

CyCity* CyGame::getHeadquarters(int /*CorporationTypes*/ eIndex)
{
	return m_pGame ? new CyCity(m_pGame->getHeadquarters((CorporationTypes) eIndex)) : NULL;
}

void CyGame::setHeadquarters(int /*CorporationTypes*/ eIndex, CyCity* pNewValue, bool bAnnounce)
{
	if (m_pGame)
		m_pGame->setHeadquarters((CorporationTypes) eIndex, pNewValue->getCity(), bAnnounce);
}

void CyGame::clearHeadquarters(int /*CorporationTypes*/ eIndex)
{
	if (m_pGame)
		m_pGame->setHeadquarters((CorporationTypes) eIndex, NULL, false);
}

int CyGame::getPlayerVote(int /*PlayerTypes*/ eOwnerIndex, int iVoteId)
{
	return m_pGame ? m_pGame->getPlayerVote((PlayerTypes) eOwnerIndex, iVoteId) : NO_PLAYER_VOTE;
}

std::string CyGame::getScriptData() const
{
	return m_pGame ? m_pGame->getScriptData() : "";
}

void CyGame::setScriptData(std::string szNewValue)
{
	if (m_pGame)
		m_pGame->setScriptData(szNewValue);
}

std::string CyGame::getDroughtData() const
{
	return m_pGame ? m_pGame->getDroughtData() : "";
}

void CyGame::setDroughtData(std::string szNewValue)
{
	if (m_pGame)
		m_pGame->setDroughtData(szNewValue);
}

void CyGame::setName(TCHAR* szNewValue)
{
	if (m_pGame)
		m_pGame->setName(szNewValue);
}

std::wstring CyGame::getName()
{
	return m_pGame ? m_pGame->getName() : "";
}

int CyGame::getIndexAfterLastDeal() 
{
	return m_pGame ? m_pGame->getIndexAfterLastDeal() : -1;
}

int CyGame::getNumDeals() 
{
	return m_pGame ? m_pGame->getNumDeals() : -1;
}

CyDeal* CyGame::getDeal(int iID)
{
	if (m_pGame)
	{
		return new CyDeal(m_pGame->getDeal(iID));
	}
	else
	{
		return NULL;
	}
}

CyDeal* CyGame::addDeal()
{
	if (m_pGame)
	{
		return new CyDeal(m_pGame->addDeal());
	}
	else
	{
		return NULL;
	}
}

void CyGame::deleteDeal(int iID)
{
	if (m_pGame)
	{
		m_pGame->deleteDeal(iID);
	}
}

CvRandom& CyGame::getMapRand()
{
	FAssert(m_pGame);
	return (m_pGame->getMapRand());
}

int CyGame::getMapRandNum(int iNum, TCHAR* pszLog) 
{
	return m_pGame ? m_pGame->getMapRandNum(iNum, pszLog) : -1;
}

CvRandom& CyGame::getSorenRand()
{
	FAssert(m_pGame);
	return (m_pGame->getSorenRand());
}

int CyGame::getSorenRandNum(int iNum, TCHAR* pszLog) 
{
	return m_pGame ? m_pGame->getSorenRandNum(iNum, pszLog) : -1;
}

int CyGame::calculateSyncChecksum()
{
	return m_pGame ? m_pGame->calculateSyncChecksum() : -1;
}

int CyGame::calculateOptionsChecksum()
{
	return m_pGame ? m_pGame->calculateOptionsChecksum() : -1;
}


// Rhye - start (jdog)

bool CyGame::changePlayer( int playerIdx, int newCivType, int newLeader, int teamIdx, bool bIsHuman, bool bChangeGraphics )
{
	if(m_pGame)
		return m_pGame->changePlayer(playerIdx,newCivType,newLeader,teamIdx,bIsHuman,bChangeGraphics);
	return false;
}

void CyGame::convertUnits( int playerIdx )
{
	if(m_pGame)
		m_pGame->convertUnits(playerIdx);
}
// Rhye - end


// JS - can't access protected member declared in class CvGame

bool CyGame::GetWorldBuilderMode() const				// remove once CvApp is exposed
{
	return gDLL->GetWorldBuilderMode();
}

bool CyGame::isPitbossHost() const				// remove once CvApp is exposed
{
	return gDLL->IsPitbossHost();
}

int CyGame::getCurrentLanguage() const				// remove once CvApp is exposed
{
	return gDLL->getCurrentLanguage();
}

void CyGame::setCurrentLanguage(int iNewLanguage)			// remove once CvApp is exposed
{
	gDLL->setCurrentLanguage(iNewLanguage);
}

int CyGame::getReplayMessageTurn(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessageTurn(i) : -1);
}

ReplayMessageTypes CyGame::getReplayMessageType(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessageType(i) : NO_REPLAY_MESSAGE);
}

int CyGame::getReplayMessagePlotX(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessagePlotX(i) : -1);
}

int CyGame::getReplayMessagePlotY(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessagePlotY(i) : -1);
}

int CyGame::getReplayMessagePlayer(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessagePlayer(i) : -1);
}

ColorTypes CyGame::getReplayMessageColor(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessageColor(i) : NO_COLOR);
}

std::wstring CyGame::getReplayMessageText(int i) const
{
	return (NULL != m_pGame ? m_pGame->getReplayMessageText(i) : L"");
}

uint CyGame::getNumReplayMessages() const
{
	return (NULL != m_pGame ? m_pGame->getNumReplayMessages() : 0);
}

CyReplayInfo* CyGame::getReplayInfo() const
{
	return (NULL != m_pGame ? (new CyReplayInfo(m_pGame->getReplayInfo())) : NULL);
}

bool CyGame::hasSkippedSaveChecksum() const
{
	return (NULL != m_pGame ? m_pGame->hasSkippedSaveChecksum() : false);
}

void CyGame::saveReplay(int iPlayer)
{
	if (m_pGame)
	{
		m_pGame->saveReplay((PlayerTypes)iPlayer);
	}
}

bool CyGame::partitionRome(bool bAnnounce)
{
	return m_pGame != NULL && m_pGame->partitionRome(bAnnounce);
}

void CyGame::addPlayer(int eNewPlayer, int eLeader, int eCiv)
{
	if (m_pGame)
	{
		m_pGame->addPlayer((PlayerTypes)eNewPlayer, (LeaderHeadTypes)eLeader, (CivilizationTypes)eCiv);
	}
}

int CyGame::getCultureThreshold(int eLevel)
{
	return (m_pGame ? m_pGame->getCultureThreshold((CultureLevelTypes) eLevel) : -1);
}

void CyGame::setPlotExtraYield(int iX, int iY, int /*YieldTypes*/ eYield, int iExtraYield)
{
	if (m_pGame)
	{
		m_pGame->setPlotExtraYield(iX, iY, (YieldTypes)eYield, iExtraYield);
	}
}

void CyGame::changePlotExtraCost(int iX, int iY, int iCost)
{
	if (m_pGame)
	{
		m_pGame->changePlotExtraCost(iX, iY, iCost);
	}
}

bool CyGame::isCivEverActive(int /*CivilizationTypes*/ eCivilization)
{
	return (NULL != m_pGame ? m_pGame->isCivEverActive((CivilizationTypes)eCivilization) : false);
}

bool CyGame::isLeaderEverActive(int /*LeaderHeadTypes*/ eLeader)
{
	return (NULL != m_pGame ? m_pGame->isLeaderEverActive((LeaderHeadTypes)eLeader) : false);
}

bool CyGame::isUnitEverActive(int /*UnitTypes*/ eUnit)
{
	return (NULL != m_pGame ? m_pGame->isUnitEverActive((UnitTypes)eUnit) : false);
}

bool CyGame::isBuildingEverActive(int /*BuildingTypes*/ eBuilding)
{
	return (NULL != m_pGame ? m_pGame->isBuildingEverActive((BuildingTypes)eBuilding) : false);
}

bool CyGame::isEventActive(int /*EventTriggerTypes*/ eTrigger)
{
	return (NULL != m_pGame ? m_pGame->isEventActive((EventTriggerTypes)eTrigger) : false);
}

void CyGame::doControl(int iControl)
{
	if (m_pGame)
	{
		m_pGame->doControl((ControlTypes) iControl);
	}
}

bool CyGame::isReportingEnabled() const
{
    return ARFC_ENABLE_REPORTING != 0;
}

int CyGame::getCouncilVoteId() const { return m_pGame ? m_pGame->getCouncilVoteId() : -1; }
int CyGame::getCouncilTally(int iVoteId, int iCategory, bool bNations) const { return m_pGame ? m_pGame->getCouncilTally(iVoteId, iCategory, bNations) : 0; }
int CyGame::getCouncilTurnsLeft(int iVoteId) const { return m_pGame ? m_pGame->getCouncilTurnsLeft(iVoteId) : 0; }
std::wstring CyGame::getCouncilVoteText(int iVoteId) const { return m_pGame ? m_pGame->getCouncilVoteText(iVoteId) : L""; }

bool CyGame::isCrusadeParticipant(int iPlayer) const { return m_pGame && m_pGame->isCrusadeParticipant((PlayerTypes)iPlayer); }
int CyGame::getCrusadeTurnsLeft() const { return m_pGame ? m_pGame->getCrusadeTurnsLeft() : 0; }
int CyGame::getCrusadePlunder(int iPlayer) const { return m_pGame ? m_pGame->getCrusadePlunder(iPlayer) : 0; }
std::wstring CyGame::getActiveCrusadeName() const { return m_pGame ? m_pGame->getActiveCrusadeName() : L""; }

bool CyGame::isCrusadeHolyState(int iPlayer) const { return m_pGame && m_pGame->isCrusadeHolyState((PlayerTypes)iPlayer); }

bool CyGame::isPapalState(int iPlayer) const { return m_pGame && m_pGame->isPapalState((PlayerTypes)iPlayer); }
