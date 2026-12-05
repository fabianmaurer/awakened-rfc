#include "CvGameCoreDLL.h"
#include "CvPlayerAI.h"
#include "CvRhyes.h"
#include "CvTeamAI.h"
#include "CvGameAI.h"
#include "CvMap.h"
#include "CvPlot.h"
#include "CvCity.h"
#include "CvUnit.h"
#include "CvInitCore.h"
#include "CyArgsList.h"
#include "CvDLLPythonIFaceBase.h"
#include "CvDLLInterfaceIFaceBase.h"

namespace
{
const char* realmCivs[] = { "CIVILIZATION_ABBASID", "CIVILIZATION_FATIMID", "CIVILIZATION_UMAYYAD" };
const char* realmLeaders[] = { "LEADER_ABBASID", "LEADER_FATIMID", "LEADER_UMAYYAD" };



#if ARFC_ENABLE_REPORTING
// Keep native partition progress when a crash prevents a Python traceback.
// Numeric player/plot IDs also avoid encoding localized city names in the log.
void logPartitionStage(const char* stage, PlayerTypes player, int subject = -1)
{
    gDLL->logMsg("Caliphate.log", CvString::format("turn=%d player=%d stage=%s subject=%d",
        GC.getGameINLINE().getGameTurn(), (int)player, stage, subject).c_str(), false, true);
}

#endif
#if !ARFC_ENABLE_REPORTING
inline void logPartitionStage(const char*, PlayerTypes, int = -1) {}
#endif

// Realm, west, south, east, north. Keep these anchors in sync with Caliphate.py.


int realmAt(int x, int y)
{
    int bestRealm = -1, bestDistance = MAX_INT;
    const std::vector<int>& realmRegions = scenarioGeographyValues("Caliphate.realmRegions");
    for (int i = 0; i < (int)realmRegions.size() / 5; ++i)
    {
        const int* region = &realmRegions[i * 5];
        const int nearestX = std::max(region[1], std::min(x, region[3]));
        const int nearestY = std::max(region[2], std::min(y, region[4]));
        // Test both longitude edges as well as the clamped point so that
        // Civ4's wrapped distance also finds the nearest edge across the seam.
        int distance = plotDistance(x, y, nearestX, nearestY);
        distance = std::min(distance, plotDistance(x, y, region[1], nearestY));
        distance = std::min(distance, plotDistance(x, y, region[3], nearestY));
        if (distance < bestDistance)
        {
            bestDistance = distance;
            bestRealm = region[0];
        }
    }
    return bestRealm;
}

int realmOf(CivilizationTypes eCiv)
{
    for (int r = 0; r < 3; ++r)
        if (eCiv == GC.getInfoTypeForString(realmCivs[r])) return r;
    return -1;
}

struct PartitionCity
{
    int plot;
    int realm;
    int population;
    bool coastal;
};

CvPlot* nearestRealmCity(const std::vector<PartitionCity>& cities, int realm, CvPlot* origin, bool sea)
{
    CvPlot* best = NULL;
    int distance = MAX_INT;
    for (uint i = 0; i < cities.size(); ++i)
    {
        if (cities[i].realm != realm || (sea && !cities[i].coastal)) continue;
        CvPlot* candidate = GC.getMapINLINE().plotByIndexINLINE(cities[i].plot);
        int value = plotDistance(origin->getX_INLINE(), origin->getY_INLINE(), candidate->getX_INLINE(), candidate->getY_INLINE());
        if (value < distance) { distance = value; best = candidate; }
    }
    return best;
}

void transferUnit(CvUnit* unit, PlayerTypes owner, CvPlot* destination)
{
    // Cargo belongs to the same realm as its transport. Convert cargo first,
    // matching the game's existing gift path; preserve transport attachment.
    std::vector<CvUnit*> cargo;
    unit->getCargoUnits(cargo);
    for (uint i = 0; i < cargo.size(); ++i) transferUnit(cargo[i], owner, destination);
    if (unit->getOwnerINLINE() != owner)
    {
        CvUnit* replacement = GET_PLAYER(owner).initUnit(unit->getUnitType(), unit->getX_INLINE(), unit->getY_INLINE(), unit->AI_getUnitAIType());
        FAssert(replacement != NULL);
        if (replacement == NULL) return;
        replacement->convert(unit);
        unit->doDelayedDeath();
        unit = replacement;
    }
    if (!unit->isCargo()) unit->setXY(destination->getX_INLINE(), destination->getY_INLINE(), false, true, false);
    unit->finishMoves();
}

bool isEasternRomanProvince(int x, int y)
{
    if (y >= 63)
        return x >= 105; // Eastern Balkans, Anatolia and all holdings farther north and east.
    if (y >= 50)
        return x >= 103; // Cyrenaica, Egypt, the Levant and holdings beyond.
    return x >= 110;     // Nile hinterland and farther eastern possessions.
}

void setSuccessorCapital(CvPlayer& player, CvCity* capital)
{
    BuildingTypes palace = (BuildingTypes)GC.getInfoTypeForString("BUILDING_PALACE");
    int loop;
    for (CvCity* city = player.firstCity(&loop); city != NULL; city = player.nextCity(&loop))
        city->setNumRealBuilding(palace, city == capital ? 1 : 0);
    player.setCapitalCity(capital);
}
}

bool CvGame::partitionRome(bool bAnnounce)
{
    const int year = getGameTurnYear();
    CvMap& map = GC.getMapINLINE();
    if (map.getGridWidthINLINE() != 200 || map.getGridHeightINLINE() != 110 ||
        (bAnnounce ? year < 385 || year >= 395 : year < 395 || year > 425))
        return false;

    const PlayerTypes west = (PlayerTypes)ROME, east = (PlayerTypes)EASTERN_ROME;
    CvPlayer& rome = GET_PLAYER(west);
    CvPlayer& successor = GET_PLAYER(east);
    if (!rome.isAlive() || rome.getCivilizationType() != GC.getInfoTypeForString("CIVILIZATION_ROME") ||
        successor.isEverAlive() || successor.getCivilizationType() != NO_CIVILIZATION)
        return false;

    CvPlot* constantinople = map.plotINLINE(110, 73);
    if (!constantinople->isCity() || constantinople->getPlotCity()->getOwnerINLINE() != west)
        return false;

    CvCity* westernCapital = NULL;
    int easternPopulation = 0, loop;
    std::vector<CvPlot*> easternCities;
    for (CvCity* city = rome.firstCity(&loop); city != NULL; city = rome.nextCity(&loop))
    {
        const int x = city->getX_INLINE(), y = city->getY_INLINE();
        if (isEasternRomanProvince(x, y))
        {
            easternCities.push_back(city->plot());
            easternPopulation += city->getPopulation();
        }
        else if (x >= 92 && x <= 104 && y >= 65 && y <= 77)
        {
            if (westernCapital == NULL || (x == 97 && y == 71) ||
                ((westernCapital->getX_INLINE() != 97 || westernCapital->getY_INLINE() != 71) &&
                 city->getPopulation() > westernCapital->getPopulation()))
                westernCapital = city;
        }
    }
    if (westernCapital == NULL || easternCities.size() < 2 ||
        rome.getNumCities() - (int)easternCities.size() < 2)
        return false;

    const ColorTypes color = (ColorTypes)GC.getInfoTypeForString("COLOR_HIGHLIGHT_TEXT");
    if (bAnnounce)
    {
        CvWString cities;
        for (uint i = 0; i < easternCities.size(); ++i)
        {
            if (i) cities += L", ";
            cities += easternCities[i]->getPlotCity()->getName();
        }
        gDLL->getInterfaceIFace()->addMessage(west, false, GC.getEVENT_MESSAGE_TIME(),
            gDLL->getText("TXT_KEY_ROMAN_PARTITION_WARNING", cities.c_str()), NULL,
            MESSAGE_TYPE_MAJOR_EVENT, NULL, color);
        return false;
    }

    addPlayer(east, (LeaderHeadTypes)GC.getInfoTypeForString("LEADER_JUSTINIAN"),
        (CivilizationTypes)GC.getInfoTypeForString("CIVILIZATION_BYZANTIUM"));
    successor.setAlive(true);
    GC.getInitCore().setPlayableCiv(east, true);
    CvTeam& westTeam = GET_TEAM(rome.getTeam());
    CvTeam& eastTeam = GET_TEAM(successor.getTeam());
    for (int tech = 0; tech < GC.getNumTechInfos(); ++tech)
    {
        TechTypes eTech = (TechTypes)tech;
        if (!westTeam.isHasTech(eTech)) continue;
        eastTeam.setHasTech(eTech, true, east, false, false);
        eastTeam.setNoTradeTech(eTech, westTeam.isNoTradeTech(eTech));
    }
    for (int civic = 0; civic < GC.getNumCivicOptionInfos(); ++civic)
        successor.setCivics((CivicOptionTypes)civic, rome.getCivics((CivicOptionTypes)civic));
    successor.setLastStateReligion(rome.getStateReligion());
    const int gold = (int)((__int64)std::max(0, rome.getGold()) * easternPopulation / rome.getTotalPopulation());
    rome.changeGold(-gold);
    successor.changeGold(gold);
    eastTeam.meet(rome.getTeam(), false);
    for (int team = 0; team < MAX_CIV_TEAMS; ++team)
    {
        TeamTypes eTeam = (TeamTypes)team;
        if (eTeam == rome.getTeam() || eTeam == successor.getTeam() || !GET_TEAM(eTeam).isAlive()) continue;
        if (westTeam.isHasMet(eTeam)) eastTeam.meet(eTeam, false);
        if (westTeam.isAtWar(eTeam) && eastTeam.canDeclareWar(eTeam))
            eastTeam.declareWar(eTeam, false, WARPLAN_TOTAL);
    }

    for (uint i = 0; i < easternCities.size(); ++i)
    {
        CvPlot* plot = easternCities[i];
        std::vector<int> garrisons;
        for (CLLNode<IDInfo>* node = plot->headUnitNode(); node != NULL; node = plot->nextUnitNode(node))
        {
            CvUnit* unit = ::getUnit(node->m_data);
            if (unit != NULL && unit->getOwnerINLINE() == west && !unit->isCargo() && unit->canDefend())
                garrisons.push_back(unit->getID());
        }
        for (uint j = 0; j < garrisons.size(); ++j)
            transferUnit(rome.getUnit(garrisons[j]), east, plot);
        const int culture = plot->getPlotCity()->getCultureTimes100(west);
        successor.acquireCity(plot->getPlotCity(), false, true, false);
        CvCity* city = plot->getPlotCity();
        city->setCultureTimes100(east, culture, false, false);
        city->setCultureTimes100(west, 0, false, false);
    }
    for (int i = 0; i < map.numPlotsINLINE(); ++i)
    {
        CvPlot* plot = map.plotByIndexINLINE(i);
        if (plot->isRevealed(rome.getTeam(), false))
            plot->setRevealed(successor.getTeam(), true, false, rome.getTeam(), false);
        if (!isEasternRomanProvince(plot->getX_INLINE(), plot->getY_INLINE())) continue;
        const int culture = plot->getCulture(west);
        if (culture > 0)
        {
            plot->changeCulture(east, culture, false);
            plot->setCulture(west, 0, false, false);
            plot->updateCulture(false, false);
        }
    }
    setSuccessorCapital(rome, westernCapital);
    setSuccessorCapital(successor, constantinople->getPlotCity());
    GC.getInitCore().setLeaderName(east, L"TXT_KEY_ROMAN_PARTITION_ARCADIUS");
    rome.setCivDescription(L"TXT_KEY_ROMAN_PARTITION_WEST");
    successor.setCivDescription(L"TXT_KEY_ROMAN_PARTITION_EAST");
    rome.updatePlotGroups();
    successor.updatePlotGroups();
    rome.updateMaintenance();
    successor.updateMaintenance();
    map.updateVisibility();

    CvWString message = gDLL->getText("TXT_KEY_ROMAN_PARTITION_ANNOUNCE");
    for (int player = 0; player < MAX_CIV_PLAYERS; ++player)
    {
        CvPlayer& recipient = GET_PLAYER((PlayerTypes)player);
        if (recipient.isAlive() && GET_TEAM(recipient.getTeam()).isHasMet(rome.getTeam()))
            gDLL->getInterfaceIFace()->addMessage((PlayerTypes)player, false, GC.getEVENT_MESSAGE_TIME(),
                message, NULL, MESSAGE_TYPE_MAJOR_EVENT, NULL, color);
    }
    return true;
}

int CvPlayer::getCaliphateRealmMask() const
{
    int mask = 0, loop;
    for (CvCity* city = firstCity(&loop); city != NULL; city = nextCity(&loop))
        mask |= 1 << realmAt(city->getX_INLINE(), city->getY_INLINE());
    return mask;
}

void CvPlayer::configureCaliphateSuccessor()
{
    if (getID() >= NUM_MAJOR_PLAYERS) return;
    const int realm = realmOf(getCivilizationType());
    if (realm < 0)
    {
        if (getID() == ARABIA) resetSettlerMap(ARABIA);
        return;
    }
    // The authored 900 AD Umayyad state is still the emirate (caliphate: 929).
    // Apply on initialization and reload, alongside the successor's regional AI.
    const bool bCordoba = realm == 2 && getID() == CALIPHATE_SLOT_1 &&
        GC.getGameINLINE().getStartTurn() == 211;
    setCivDescription(bCordoba ? L"TXT_KEY_RFCMP_900_CORDOBA_DESC" :
        GC.getCivilizationInfo(getCivilizationType()).getTextKeyWide());
    GC.getInitCore().setCivShortDesc(getID(), bCordoba ? L"TXT_KEY_RFCMP_900_CORDOBA_SHORT" :
        GC.getCivilizationInfo(getCivilizationType()).getShortDescriptionKey());
    GC.getInitCore().setCivAdjective(getID(), GC.getCivilizationInfo(getCivilizationType()).getAdjectiveKey());
    for (int y = 0; y < GC.getMapINLINE().getGridHeightINLINE(); ++y)
        for (int x = 0; x < GC.getMapINLINE().getGridWidthINLINE(); ++x)
        {
            bool bHomeland = realmAt(x, y) == realm;
            if (GC.getGameINLINE().getStartTurn() == 211)
            {
                if (realm == 0) bHomeland = x >= scenarioGeographyValue("CvCaliphate.bound_1") && x <= scenarioGeographyValue("CvCaliphate.bound_2") && y >= scenarioGeographyValue("CvCaliphate.bound_3") && y <= scenarioGeographyValue("CvCaliphate.bound_4") &&
                    !(x <= scenarioGeographyValue("CvCaliphate.bound_5") && y >= scenarioGeographyValue("CvCaliphate.bound_6")); // Tulunid southern Syria is autonomous.
                if (realm == 1) bHomeland = x >= scenarioGeographyValue("CvCaliphate.bound_7") && x <= scenarioGeographyValue("CvCaliphate.bound_8") && y >= scenarioGeographyValue("CvCaliphate.bound_9") && y <= scenarioGeographyValue("CvCaliphate.bound_10");
                if (realm == 2) bHomeland = x >= scenarioGeographyValue("CvCaliphate.bound_11") && x <= scenarioGeographyValue("CvCaliphate.bound_12") && y >= scenarioGeographyValue("CvCaliphate.bound_13") && y <= scenarioGeographyValue("CvCaliphate.bound_14");
            }
            setSettlerMapValue(getID(), GC.getMapINLINE().getGridHeightINLINE() - 1 - y, x, bHomeland ? 300 : 20);
        }
}

void CvPlayer::resolveCaliphatePartition(int decision, int chosen)
{
    if (decision < 0 || decision != m_iCaliphatePartitionDecision || m_bCaliphatePartitioned || !isAlive() ||
        getCivilizationType() != GC.getInfoTypeForString("CIVILIZATION_ARABIA")) return;
    if (GET_PLAYER((PlayerTypes)CALIPHATE_SLOT_1).isEverAlive() || GET_PLAYER((PlayerTypes)CALIPHATE_SLOT_2).isEverAlive()) return;

    std::vector<PartitionCity> cities;
    int weights[3] = { 0, 0, 0 };
    bool coastal[3] = { false, false, false };
    int loop, total = 0;
    for (CvCity* city = firstCity(&loop); city != NULL; city = nextCity(&loop))
    {
        PartitionCity entry;
        entry.plot = GC.getMapINLINE().plotNum(city->getX_INLINE(), city->getY_INLINE());
        entry.realm = realmAt(city->getX_INLINE(), city->getY_INLINE());
        entry.population = city->getPopulation();
        entry.coastal = city->isCoastal(GC.getMIN_WATER_SIZE_FOR_OCEAN());
        cities.push_back(entry);
        weights[entry.realm] += entry.population;
        coastal[entry.realm] = coastal[entry.realm] || entry.coastal;
        total += entry.population;
    }
    if (total == 0) return;
    if (chosen == -1 && (!isHuman() || GC.getGameINLINE().isObserverAutoPlay()))
    {
        chosen = 0;
        if (!weights[0]) chosen = weights[1] >= weights[2] ? 1 : 2;
    }
    if (chosen < 0 || chosen > 2 || !weights[chosen]) return;
    logPartitionStage("begin", getID(), chosen);

    // Each successor's city limit rewards expansion into multiple regions.
    // Release the most distant cities of realms exceeding their own limit.
    int cityCounts[3] = { 0, 0, 0 };
    int realmCount = 0;
    for (uint i = 0; i < cities.size(); ++i) ++cityCounts[cities[i].realm];
    for (int r = 0; r < 3; ++r) if (cityCounts[r]) ++realmCount;
    const int cityLimit = 2 + 2 * realmCount; // 4, 6 or 8 per successor.
    std::vector<PartitionCity> independentCities;
    while (cityCounts[0] > cityLimit || cityCounts[1] > cityLimit || cityCounts[2] > cityLimit)
    {
        int farthest = -1, distance = -1;
        for (uint i = 0; i < cities.size(); ++i)
        {
            const int realm = cities[i].realm;
            if (cityCounts[realm] <= cityLimit) continue;
            CvPlot* plot = GC.getMapINLINE().plotByIndexINLINE(cities[i].plot);
            int d = plotDistance(plot->getX_INLINE(), plot->getY_INLINE(), scenarioGeographyValue("Caliphate.capitalX", realm), scenarioGeographyValue("Caliphate.capitalY", realm));
            if (d > distance || (d == distance && cities[i].plot > cities[farthest].plot))
            { farthest = i; distance = d; }
        }
        --cityCounts[cities[farthest].realm];
        independentCities.push_back(cities[farthest]);
        cities.erase(cities.begin() + farthest);
    }
    // Treasury, troops and ports follow the cities the successors actually keep.
    total = 0;
    for (int r = 0; r < 3; ++r) { weights[r] = 0; coastal[r] = false; }
    for (uint i = 0; i < cities.size(); ++i)
    {
        weights[cities[i].realm] += cities[i].population;
        coastal[cities[i].realm] = coastal[cities[i].realm] || cities[i].coastal;
        total += cities[i].population;
    }
    // Consume before transfers, Python callbacks, or save opportunities.
    m_iCaliphatePartitionDecision = -1;
    m_bCaliphatePartitioned = true;

    PlayerTypes owners[3] = { NO_PLAYER, NO_PLAYER, NO_PLAYER };
    owners[chosen] = getID();
    int nextSlot = CALIPHATE_SLOT_1;
    const LeaderHeadTypes leader = (LeaderHeadTypes)GC.getInfoTypeForString(realmLeaders[chosen]);
    GC.getGameINLINE().changePlayer(getID(), GC.getInfoTypeForString(realmCivs[chosen]), leader, -1, isHuman(), true);
    configureCaliphateSuccessor();
    for (int r = 0; r < 3; ++r)
    {
        if (!weights[r] || r == chosen) continue;
        owners[r] = (PlayerTypes)nextSlot++;
        GC.getGameINLINE().addPlayer(owners[r], (LeaderHeadTypes)GC.getInfoTypeForString(realmLeaders[r]),
            (CivilizationTypes)GC.getInfoTypeForString(realmCivs[r]));
        CvPlayer& successor = GET_PLAYER(owners[r]);
        successor.setAlive(true);
        successor.m_bCaliphatePartitioned = true;
        successor.m_bArabianJihadTriggered = true;
        successor.configureCaliphateSuccessor();
        for (int c = 0; c < GC.getNumCivicOptionInfos(); ++c)
            successor.setCivics((CivicOptionTypes)c, getCivics((CivicOptionTypes)c));
        successor.setLastStateReligion(getStateReligion());
        for (int tech = 0; tech < GC.getNumTechInfos(); ++tech)
            if (GET_TEAM(getTeam()).isHasTech((TechTypes)tech))
            {
                GET_TEAM(successor.getTeam()).setHasTech((TechTypes)tech, true, owners[r], false, false);
                GET_TEAM(successor.getTeam()).setNoTradeTech((TechTypes)tech, GET_TEAM(getTeam()).isNoTradeTech((TechTypes)tech));
            }
    }
    // Preserve contact, map knowledge and current foreign wars, but no vassalage
    // between successors. They begin at peace with one another.
    for (int r = 0; r < 3; ++r)
    {
        if (owners[r] == NO_PLAYER || owners[r] == getID()) continue;
        CvTeam& team = GET_TEAM(GET_PLAYER(owners[r]).getTeam());
        for (int t = 0; t < MAX_TEAMS; ++t)
        {
            bool sibling = false;
            for (int s = 0; s < 3; ++s)
                if (owners[s] != NO_PLAYER && GET_PLAYER(owners[s]).getTeam() == t) sibling = true;
            if (GET_TEAM(getTeam()).isHasMet((TeamTypes)t) || sibling) team.meet((TeamTypes)t, false);
            if (!sibling && GET_TEAM(getTeam()).isAtWar((TeamTypes)t) && team.canDeclareWar((TeamTypes)t))
                team.declareWar((TeamTypes)t, false, WARPLAN_TOTAL);
        }
        team.meet(getTeam(), false);
    }
    const int treasury = getGold();
    int remainder = treasury;
    for (int r = 0; r < 3; ++r)
        if (owners[r] != NO_PLAYER && r != chosen)
        {
            int share = (int)((__int64)treasury * weights[r] / total);
            GET_PLAYER(owners[r]).setGold(share);
            remainder -= share;
        }
    setGold(remainder);
    logPartitionStage("successors_ready", getID());

    // Divide each unit class by population share using deterministic weighted
    // allocation. Prefer nearby realm cities on ties; transports retain cargo.
    std::vector<int> units;
    for (CvUnit* unit = firstUnit(&loop); unit != NULL; unit = nextUnit(&loop))
        if (!unit->isCargo() && !unit->isDelayedDeath()) units.push_back(unit->getID());
    std::vector<int> assigned(GC.getNumUnitClassInfos() * 3, 0);
    for (uint u = 0; u < units.size(); ++u)
    {
        CvUnit* unit = getUnit(units[u]);
        if (unit == NULL) continue;
        const bool sea = unit->getDomainType() == DOMAIN_SEA;
        int classId = unit->getUnitClassType(), count = 0, eligibleWeight = 0;
        bool hasPort = false;
        for (int r = 0; r < 3; ++r) if (weights[r] && coastal[r]) hasPort = true;
        for (int r = 0; r < 3; ++r)
            if (weights[r] && (!sea || !hasPort || coastal[r]))
            { count += assigned[classId * 3 + r]; eligibleWeight += weights[r]; }
        int best = chosen;
        __int64 bestScore = -((__int64)MAX_INT * MAX_INT);
        for (int r = 0; r < 3; ++r)
        {
            if (!weights[r] || (sea && hasPort && !coastal[r])) continue;
            CvPlot* destination = nearestRealmCity(cities, r, unit->plot(), sea && hasPort);
            int distance = plotDistance(unit->getX_INLINE(), unit->getY_INLINE(), destination->getX_INLINE(), destination->getY_INLINE());
            __int64 score = ((__int64)weights[r] * (count + 1) - (__int64)assigned[classId * 3 + r] * eligibleWeight) * 1000 - distance;
            if (score > bestScore) { bestScore = score; best = r; }
        }
        ++assigned[classId * 3 + best];
        CvPlot* destination = nearestRealmCity(cities, best, unit->plot(), sea && hasPort);
        // A fleet with no remaining home port keeps its legal sea position.
        if (sea && !hasPort) destination = unit->plot();
        transferUnit(unit, owners[best], destination);
    }

    // Political transfer, never conquest: no casualties, recruitment or loot.
    logPartitionStage("units_transferred", getID());
    m_bCaliphatePartitionInProgress = true;
    for (uint i = 0; i < cities.size(); ++i)
    {
        CvPlot* plot = GC.getMapINLINE().plotByIndexINLINE(cities[i].plot);
        PlayerTypes owner = owners[cities[i].realm];
        if (owner == getID()) continue;
        logPartitionStage("acquire_successor_city", owner, cities[i].plot);
        CvCity* city = plot->getPlotCity();
        const int culture = city->getCultureTimes100(getID());
        GET_PLAYER(owner).acquireCity(city, false, true, false);
        city = plot->getPlotCity();
        city->setCultureTimes100(owner, city->getCultureTimes100(owner) + culture, false, false);
        city->setCultureTimes100(getID(), 0, false, false);
        logPartitionStage("successor_city_complete", owner, cities[i].plot);
    }
    m_bCaliphatePartitionInProgress = false;
    logPartitionStage("divide_plot_culture", getID());
    for (int p = 0; p < GC.getMapINLINE().numPlotsINLINE(); ++p)
    {
        CvPlot* plot = GC.getMapINLINE().plotByIndexINLINE(p);
        for (int r = 0; r < 3; ++r)
            if (owners[r] != NO_PLAYER && r != chosen && plot->isRevealed(getTeam(), false))
                plot->setRevealed(GET_PLAYER(owners[r]).getTeam(), true, false, getTeam(), false);
        int realm = realmAt(plot->getX_INLINE(), plot->getY_INLINE());
        if (owners[realm] == NO_PLAYER || owners[realm] == getID()) continue;
        // Partition Arabian culture without taking any third country's culture.
        int culture = plot->getCulture(getID());
        if (culture > 0)
        {
            plot->changeCulture(owners[realm], culture, false);
            plot->setCulture(getID(), 0, false, false);
        }
    }
    // Release surplus cities after regional culture has been divided, so their
    // city plots cannot be reassigned to a successor by that division.
    m_bCaliphatePartitionInProgress = true;
    for (uint i = 0; i < independentCities.size(); ++i)
    {
        CvPlot* plot = GC.getMapINLINE().plotByIndexINLINE(independentCities[i].plot);
        PlayerTypes owner = (PlayerTypes)INDEPENDENT;
        logPartitionStage("acquire_independent_city", owner, independentCities[i].plot);
        CvCity* city = plot->getPlotCity();
        const int culture = city->getCultureTimes100(getID());
        GET_PLAYER(owner).acquireCity(city, false, true, false);
        city = plot->getPlotCity();
        city->setCultureTimes100(owner, city->getCultureTimes100(owner) + culture, false, false);
        city->setCultureTimes100(getID(), 0, false, false);
        PlayerTypes regionalOwner = owners[independentCities[i].realm];
        const int plotCulture = plot->getCulture(regionalOwner);
        plot->changeCulture(owner, plotCulture, false);
        plot->setCulture(regionalOwner, 0, false, false);
        logPartitionStage("independent_city_complete", owner, independentCities[i].plot);
    }
    m_bCaliphatePartitionInProgress = false;
    const BuildingTypes palace = (BuildingTypes)GC.getInfoTypeForString("BUILDING_PALACE");
    for (int r = 0; r < 3; ++r)
    {
        if (owners[r] == NO_PLAYER) continue;
        logPartitionStage("assign_capital", owners[r], r);
        CvPlayer& successor = GET_PLAYER(owners[r]);
        CvCity* best = NULL;
        int distance = MAX_INT;
        for (CvCity* city = successor.firstCity(&loop); city != NULL; city = successor.nextCity(&loop))
        {
            city->setNumRealBuilding(palace, 0);
            int d = plotDistance(city->getX_INLINE(), city->getY_INLINE(), scenarioGeographyValue("Caliphate.capitalX", r), scenarioGeographyValue("Caliphate.capitalY", r));
            if (d < distance) { distance = d; best = city; }
        }
        if (best != NULL) { best->setNumRealBuilding(palace, 1); successor.setCapitalCity(best); }
    }
    logPartitionStage("update_cultural_owners", getID());
    for (int p = 0; p < GC.getMapINLINE().numPlotsINLINE(); ++p)
        GC.getMapINLINE().plotByIndexINLINE(p)->updateCulture(false, false);
    for (int r = 0; r < 3; ++r)
        if (owners[r] != NO_PLAYER)
        {
            logPartitionStage("update_maintenance", owners[r]);
            GET_PLAYER(owners[r]).updateMaintenance();
            logPartitionStage("update_plot_groups", owners[r]);
            GET_PLAYER(owners[r]).updatePlotGroups();
        }
    logPartitionStage("update_visibility", getID());
    GC.getMapINLINE().updateVisibility();
    logPartitionStage("python_partition_callback", getID());
    CyArgsList args;
    // MakeFunctionArgs packages one Python argument list. Do not pass it an
    // empty native array; give this notification its source player explicitly.
    args.add((int)getID());
    gDLL->getPythonIFace()->callFunction("CvEventInterface", "onCaliphatePartition", args.makeFunctionArgs());
    logPartitionStage("announce", getID());
    CvWString message = gDLL->getText("TXT_KEY_CALIPHATE_PARTITION_ANNOUNCE");
    for (int p = 0; p < MAX_CIV_PLAYERS; ++p)
        if (GET_PLAYER((PlayerTypes)p).isAlive() && GET_TEAM(GET_PLAYER((PlayerTypes)p).getTeam()).isHasMet(getTeam()))
            gDLL->getInterfaceIFace()->addMessage((PlayerTypes)p, false, GC.getEVENT_MESSAGE_TIME(), message, "AS2D_REVOLTEND", MESSAGE_TYPE_MAJOR_EVENT, NULL, (ColorTypes)GC.getInfoTypeForString("COLOR_HIGHLIGHT_TEXT"));
    logPartitionStage("complete", getID());
}
