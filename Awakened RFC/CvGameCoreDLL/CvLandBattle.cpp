#include "CvGameCoreDLL.h"
#include "CvGame.h"
#include "CvLandBattle.h"
#include "CvUnit.h"
#include "CvUnitMastery.h"
#include "CvSelectionGroup.h"
#include "CvEventReporter.h"
#include "CvDLLInterfaceIFaceBase.h"
#include "CvDLLPythonIFaceBase.h"
#include "CvDLLEngineIFaceBase.h"
#include "CyArgsList.h"
#include "ObserverPerformance.h"
#include <set>

namespace
{
	enum { ATTACK = 0, DEFENSE = 1, MAX_MORALE = 100, BARBARIAN_ENTRY_MORALE_PERCENT = 90, ROUNDS_PER_TURN = 3 };
	const double MORALE_DAMAGE_MULTIPLIER = 1.70;
	typedef std::pair<int, int> UnitKey;
	typedef std::vector<CvUnit*> Units;

	UnitKey unitKey(const IDInfo& kUnit)
	{
		return UnitKey(kUnit.eOwner, kUnit.iID);
	}

	int entryMorale(const CvUnit& kUnit)
	{
		const int iHP = kUnit.currHitPoints();
		return kUnit.isBarbarian() ? std::max(1, iHP * BARBARIAN_ENTRY_MORALE_PERCENT / 100) : iHP;
	}

	int plotIndex(const CvPlot& kPlot)
	{
		return GC.getMapINLINE().plotNumINLINE(kPlot.getX_INLINE(), kPlot.getY_INLINE());
	}

	bool combatant(const CvUnit* pUnit)
	{
		return pUnit != NULL && !pUnit->isDead() && !pUnit->isDelayedDeath() &&
			pUnit->getDomainType() == DOMAIN_LAND && pUnit->canDefend() && !pUnit->isCargo() &&
			!pUnit->getUnitInfo().isHiddenNationality() && !pUnit->isSuicide();
	}

	enum { MAX_REGULAR_BATTLE_WIDTH = 7, BATTLE_WING_LANES = 2 };
	enum { DISPLAY_ROWS = 3, CENTER_SLOT = 40, DISPLAY_SLOTS = CENTER_SLOT * 2 + 1 };
	const int BATTLE_MODEL_SCALE_PERCENT = 38;
	const float BATTLE_FORMATION_SLOT_SPACING = 0.02f;
	const float afBattleRowDepth[DISPLAY_ROWS] = { 0.29f, 0.60f, 0.91f };
	int firstBattleFormation = -1;
	const char* const aWidthTechs[] = {
		"TECH_IRON_WORKING", "TECH_FEUDALISM", "TECH_MILITARY_TRADITION", "TECH_MILITARY_SCIENCE"
	};

#if ARFC_ENABLE_REPORTING
	bool traceBattleFor(TeamTypes eFirst, TeamTypes eSecond = NO_TEAM)
	{
		const CvGame& kGame = GC.getGameINLINE();
		const TeamTypes eViewer = kGame.getActiveTeam();
		return !kGame.isGameMultiPlayer() && !kGame.isObserverAutoPlay() && eViewer != NO_TEAM &&
			(eViewer == eFirst || eViewer == eSecond);
	}

	void traceBattle(const char* szFormat, ...)
	{
		char szMessage[512];
		va_list kArgs;
		va_start(kArgs, szFormat);
		_vsnprintf(szMessage, sizeof(szMessage) - 1, szFormat, kArgs);
		va_end(kArgs);
		szMessage[sizeof(szMessage) - 1] = '\0';
		CvString szLine;
		szLine.Format("turn=%d ms=%u %s", GC.getGameINLINE().getGameTurn(), timeGetTime(), szMessage);
		gDLL->logMsg("LandBattlePresentation.log", szLine, false, false);
	}

	void traceBattleModel(const char* szEvent, const CvUnit& kUnit, const LandBattleModel& kModel)
	{
		const int iSlot = kModel.formation - firstBattleFormation;
		traceBattle("%s unit=%d:%d type=%s logical=(%d,%d) entity=%p battle=%d formation=%d row=%d slot=%d "
			"facing=%d scale=%d placement_requested=%d reveal_at_ms=%u revealed=%d formation_reads=%u facing_reads=%u",
			szEvent, kUnit.getOwnerINLINE(), kUnit.getID(), kUnit.getUnitInfo().getType(),
			kUnit.getX_INLINE(), kUnit.getY_INLINE(), (const void*)kUnit.getEntity(), kModel.drawPlot, kModel.formation,
			iSlot >= 0 ? iSlot / DISPLAY_SLOTS : -1, iSlot >= 0 ? iSlot % DISPLAY_SLOTS : -1,
			kModel.facing, kModel.scalePercent, kModel.atBattlePlot, kModel.arrivalStart, kModel.arrivalPlayed,
			kModel.formationReads, kModel.facingReads);
	}
#endif

	class BattleFormationInfo : public CvUnitFormationInfo
	{
	public:
		BattleFormationInfo(int iRow, int iSlot, const std::vector<EntityEventTypes>& kEvents)
		{
			m_szFormationType.Format("FORMATION_TYPE_LAND_BATTLE_%d_%d", iRow, iSlot);
			m_szType = m_szFormationType;
			m_bGraphicalOnly = true;
			m_vctEventTypes = kEvents;
			// A deployed unit has an exact slot rather than an area for the renderer to fill.
			const CvUnitEntry kEntry(NiPoint2((iSlot - CENTER_SLOT) * BATTLE_FORMATION_SLOT_SPACING,
				afBattleRowDepth[iRow]), 0.0f, 3.14159265f, 0.0f);
			m_vctUnitEntries.push_back(kEntry);
			m_vctGreatUnitEntries.push_back(kEntry);
			m_vctSiegeUnitEntries.push_back(kEntry);
		}
	};

	class BattleAnimationMissionInfo : public CvMissionInfo
	{
	public:
		BattleAnimationMissionInfo(const char* szType, const char* szCategory, bool bLoop = false)
		{
			m_szType = szType;
			const AnimationPathTypes ePath = (AnimationPathTypes)GC.getNumAnimationPathInfos();
			GC.getAnimationPathInfo().push_back(new CvAnimationPathInfo(szType, GC.getInfoTypeForString(szCategory), bLoop));
			m_eEntityEvent = (EntityEventTypes)GC.getNumEntityEventInfos();
			GC.getEntityEventInfo().push_back(new CvEntityEventInfo(ePath));
		}
	};

	const LandCombatProfile* findLandCombatProfile(UnitTypes eUnit)
	{
		if (eUnit < 0 || eUnit >= GC.getNumUnitInfos()) return NULL;
		struct Entry { const char* name; LandCombatProfile profile; };
		static const Entry aProfiles[] = {
			// Attack, armor, penetration, accuracy, cover, reach, weapon.
			{ "UNIT_LION",                          { 2, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_BEAR",                          { 3, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_PANTHER",                       { 2, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_WOLF",                          { 1, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_ICE_BEAR",                      { 5, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_SCOUT",                         { 1, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_EXPLORER",                      { 4, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_ARCTIC_HUNTER",                 { 4, 0,  0,  0, 0, 0, BOW_WEAPON } },
			{ "UNIT_WARRIOR",                       { 2, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_ADENA_WOODLAND_WARRIOR",         { 2, 0,  0,  0, 1, 1, MELEE_WEAPON } },

			{ "UNIT_AXEMAN",                        { 5, 0,  1,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_INCAN_QUECHUA",                 { 6, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_GREEK_PHALANX",                 { 5, 2,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_SUMERIAN_VULTURE",               { 6, 0,  1,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_NATIVE_AMERICA_DOG_SOLDIER",      { 4, 0,  2,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_SPEARMAN",                      { 3, 2,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_LIGHT_SPEARMAN",                { 3, 1,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_ZULU_IMPI",                     { 3, 1,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_MAYA_HOLKAN",                   { 4, 1,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_PERSIA_IMMORTAL",               { 4, 2,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_SWORDSMAN",                     { 6, 2,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_HEAVY_SWORDSMAN",               { 7, 3,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_AZTEC_JAGUAR",                  { 6, 1,  0,  0, 1, 1, MELEE_WEAPON } },
			{ "UNIT_CELTIC_GALLIC_WARRIOR",          { 6, 1,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_ROME_PRAETORIAN",                { 6, 3,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_PIKEMAN",                       { 4, 2,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_HOLY_ROMAN_LANDSKNECHT",         { 5, 2,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_VIJ_UNIQUE",                    { 5, 2,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_MACEMAN",                       { 7, 0,  2,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_JAPAN_SAMURAI",                 { 7, 2,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_VIKING_BESERKER",                { 8, 0,  2,  0, 0, 1, MELEE_WEAPON } },

			{ "UNIT_ARCHER",                        { 3, 0,  0,  0, 0, 0, BOW_WEAPON } },
			{ "UNIT_MALI_SKIRMISHER",                { 4, 0,  0,  1, 1, 1, BOW_WEAPON } },
			{ "UNIT_BABYLON_BOWMAN",                { 4, 0,  0,  1, 0, 0, BOW_WEAPON } },
			{ "UNIT_LONGBOWMAN",                    { 4, 0,  1,  0, 0, 1, BOW_WEAPON } },
			{ "UNIT_CROSSBOWMAN",                   { 4, 0,  2,  0, 0, 0, BOW_WEAPON } },
			{ "UNIT_CHINA_CHOKONU",                 { 4, 0,  2,  1, 0, 1, BOW_WEAPON } },
			{ "UNIT_BEN_UNIQUE",                    { 4, 0,  2,  1, 0, 1, BOW_WEAPON } },

			{ "UNIT_CHARIOT",                       { 5, 0,  0,  0, 0, 2, MELEE_WEAPON } },
			{ "UNIT_LIGHT_CAVALRY",                 { 5, 0,  0,  0, 0, 3, MELEE_WEAPON } },
			{ "UNIT_EGYPT_WARCHARIOT",               { 6, 0,  0,  0, 0, 2, MELEE_WEAPON } },
			{ "UNIT_HORSE_ARCHER",                  { 4, 0,  0,  0, 0, 1, MOUNTED_BOW_WEAPON } },
			{ "UNIT_CARTHAGE_NUMIDIAN_CAVALRY",      { 4, 0,  0,  1, 0, 1, MOUNTED_BOW_WEAPON } },
			{ "UNIT_MONGOL_KESHIK",                 { 4, 0,  1,  1, 0, 2, MOUNTED_BOW_WEAPON } },
			{ "UNIT_ARABIA_CAMELARCHER",             { 4, 1,  0,  0, 0, 2, MOUNTED_BOW_WEAPON } },
			{ "UNIT_KNIGHT",                        { 7, 1,  0,  0, 0, 2, MELEE_WEAPON } },
			{ "UNIT_BYZANTINE_CATAPHRACT",           { 7, 3,  0,  0, 0, 2, MELEE_WEAPON } },
			{ "UNIT_DEL_UNIQUE",                    { 8, 1,  0,  0, 0, 2, MELEE_WEAPON } },
			{ "UNIT_CUIRASSIER",                    { 8, 2,  0,  0, 0, 2, MELEE_WEAPON } },
			{ "UNIT_SPANISH_CONQUISTADOR",           { 8, 0,  3,  0, 0, 2, MELEE_WEAPON } },
			{ "UNIT_CAVALRY",                       { 6, 0,  7,  0, 0, 2, GUN_WEAPON } },
			{ "UNIT_RUSSIA_COSSACK",                { 6, 0,  7,  1, 0, 2, GUN_WEAPON } },
			{ "UNIT_WAR_ELEPHANT",                  { 7, 2,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_KHMER_BALLISTA_ELEPHANT",       { 4, 1,  2,  0, 0, 1, BOW_WEAPON } },
			{ "UNIT_GAN_UNIQUE",                    { 8, 2,  0,  0, 0, 1, MELEE_WEAPON } },

			{ "UNIT_MUSKETMAN",                     { 5, 0,  6,  1, 0, 1, GUN_WEAPON } },
			{ "UNIT_FRENCH_MUSKETEER",               { 5, 0,  6,  1, 1, 1, GUN_WEAPON } },
			{ "UNIT_OTTOMAN_JANISSARY",             { 6, 0,  6,  1, 0, 1, GUN_WEAPON } },
			{ "UNIT_ETHIOPIAN_OROMO_WARRIOR",        { 5, 0,  6,  1, 1, 2, GUN_WEAPON } },
			{ "UNIT_GRENADIER",                     { 7, 0,  7,  0, 0, 1, GUN_WEAPON } },
			{ "UNIT_RIFLEMAN",                      { 6, 0,  8,  1, 0, 1, GUN_WEAPON } },
			{ "UNIT_ENGLISH_REDCOAT",               { 6, 0,  8,  2, 0, 1, GUN_WEAPON } },
			{ "UNIT_MACHINE_GUN",                  { 8, 0, 10,  1, 1, 3, GUN_WEAPON } },
			{ "UNIT_AT_INFANTRY",                   { 5, 0, 17,  0, 1, 1, GUN_WEAPON } },
			{ "UNIT_INFANTRY",                      { 8, 0, 10,  1, 1, 2, GUN_WEAPON } },
			{ "UNIT_SAM_INFANTRY",                  { 7, 0, 10,  1, 1, 2, GUN_WEAPON } },
			{ "UNIT_MOBILE_SAM",                    { 8, 6, 12,  1, 0, 2, VEHICLE_WEAPON } },
			{ "UNIT_MARINE",                        { 9, 0, 12,  1, 1, 2, GUN_WEAPON } },
			{ "UNIT_AMERICAN_NAVY_SEAL",             { 9, 0, 12,  2, 2, 2, GUN_WEAPON } },
			{ "UNIT_PARATROOPER",                   { 8, 0, 12,  1, 2, 2, GUN_WEAPON } },
			{ "UNIT_MECHANIZED_INFANTRY",           { 9,10, 17,  1, 1, 2, VEHICLE_WEAPON } },
			{ "UNIT_GUNSHIP",                       { 9, 4, 22,  1, 0, 3, VEHICLE_WEAPON } },

			{ "UNIT_CATAPULT",                      { 3, 0,  6, -1, 0, 1, SIEGE_WEAPON } },
			{ "UNIT_TREBUCHET",                     { 2, 0,  6,  0, 0, 3, SIEGE_WEAPON } },
			{ "UNIT_KOREAN_HWACHA",                 { 4, 0,  4,  0, 0, 1, SIEGE_WEAPON } },
			{ "UNIT_CANNON",                        { 5, 0,  9,  0, 0, 1, SIEGE_WEAPON } },
			{ "UNIT_ARTILLERY",                     { 7, 0, 16,  1, 0, 1, SIEGE_WEAPON } },
			{ "UNIT_MOBILE_ARTILLERY",              { 9, 4, 25,  1, 0, 1, SIEGE_WEAPON } },
			{ "UNIT_TANK",                          { 7,16, 11,  0, 0, 1, VEHICLE_WEAPON } },
			{ "UNIT_GERMAN_PANZER",                 { 7,16, 14,  0, 0, 1, VEHICLE_WEAPON } },
			{ "UNIT_MODERN_ARMOR",                  {10,27, 21,  1, 0, 2, VEHICLE_WEAPON } },
			{ "UNIT_AUTONOMOUS_COMBAT_VEHICLE",      {11,21, 23,  2, 1, 2, VEHICLE_WEAPON } },
			{ "UNIT_AUTONOMOUS_TANK",               {13,36, 28,  2, 0, 2, VEHICLE_WEAPON } },

			{ "UNIT_SLAVE",                         { 1, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_ARMED_SLAVE",                   { 3, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_SLAVE_SWORDSMAN",               { 4, 0,  0,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_SLAVE_MACEMAN",                 { 5, 0,  1,  0, 0, 1, MELEE_WEAPON } },
			{ "UNIT_SLAVE_MUSKETMAN",               { 4, 0,  5,  0, 0, 1, GUN_WEAPON } },
			{ "UNIT_SLAVE_RIFLEMAN",                { 5, 0,  7,  0, 0, 1, GUN_WEAPON } },
			{ "UNIT_SLAVE_INFANTRY",                { 6, 0,  9,  0, 0, 1, GUN_WEAPON } },
			{ "UNIT_SLAVE_MODERN_INFANTRY",         { 7, 0, 11,  1, 0, 2, GUN_WEAPON } }
		};
		static std::vector<LandCombatProfile> aByUnit;
		if (aByUnit.empty())
		{
			const LandCombatProfile kUnspecified = { 0, 0, 0, 0, 0, 1, MELEE_WEAPON };
			aByUnit.assign(GC.getNumUnitInfos(), kUnspecified);
			for (size_t i = 0; i < sizeof(aProfiles) / sizeof(aProfiles[0]); ++i)
			{
				const int iUnit = GC.getInfoTypeForString(aProfiles[i].name);
				if (iUnit >= 0 && iUnit < (int)aByUnit.size()) aByUnit[iUnit] = aProfiles[i].profile;
			}
		}
		const LandCombatProfile& kProfile = aByUnit[eUnit];
		return kProfile.attack > 0 ? &kProfile : NULL;
	}

    enum TrainingEffect
    {
        TRAINING_BASIC, TRAINING_CHARGE, TRAINING_SHIELDS, TRAINING_FLANK, TRAINING_RANGE,
        TRAINING_MARKSMAN, TRAINING_ENTRENCH, TRAINING_KESHIK, TRAINING_BOMBARD,
        TRAINING_RECOVERY, TRAINING_GUNNERY, TRAINING_NAVIGATION, TRAINING_LOOKOUT,
        TRAINING_FLIGHT_RANGE, TRAINING_EVASION,
#define UNIT_TRAINING_ENUM
#include "UnitPromotionPaths.inc"
#undef UNIT_TRAINING_ENUM
        NUM_TRAINING_EFFECTS
    };

    struct TrainingPromotion
    {
        const char* type;
        const char* help;
        int aiValue;
        const char* unit;
        bool appendStockHelp;
    };

    const TrainingPromotion trainingPromotions[] = {
        { "PROMOTION_TRAINING_BASIC", "TXT_KEY_PROMOTION_TRAINING_BASIC_LAND_HELP", 10 },
        { "PROMOTION_TRAINING_CHARGE", "TXT_KEY_PROMOTION_TRAINING_CHARGE_HELP", 10 },
        { "PROMOTION_TRAINING_SHIELDS", "TXT_KEY_PROMOTION_TRAINING_SHIELDS_HELP", 11 },
        { "PROMOTION_TRAINING_FLANK", "TXT_KEY_PROMOTION_TRAINING_FLANK_HELP", 12 },
        { "PROMOTION_TRAINING_RANGE", "TXT_KEY_PROMOTION_TRAINING_RANGE_HELP", 12 },
        { "PROMOTION_TRAINING_MARKSMAN", "TXT_KEY_PROMOTION_TRAINING_MARKSMAN_HELP", 13 },
        { "PROMOTION_TRAINING_ENTRENCH", "TXT_KEY_PROMOTION_TRAINING_ENTRENCH_HELP", 8 },
        { "PROMOTION_TRAINING_KESHIK", "TXT_KEY_PROMOTION_TRAINING_KESHIK_HELP", 9 },
        { "PROMOTION_TRAINING_BOMBARD", NULL, 0 },
        { "PROMOTION_TRAINING_RECOVERY", NULL, 0 },
        { "PROMOTION_TRAINING_GUNNERY", NULL, 0 },
        { "PROMOTION_TRAINING_NAVIGATION", NULL, 0 },
        { "PROMOTION_TRAINING_LOOKOUT", NULL, 0 },
        { "PROMOTION_TRAINING_FLIGHT_RANGE", NULL, 0 },
        { "PROMOTION_TRAINING_EVASION", NULL, 0 },
#define UNIT_TRAINING_METADATA
#include "UnitPromotionPaths.inc"
#undef UNIT_TRAINING_METADATA
    };

    struct TrainingRequirements
    {
        int minimum;
        std::vector<TrainingEffect> options, exclusions;
        bool showCount;
        TrainingRequirements() : minimum(0), showCount(false) {}
    };

    struct TrainingModelSet
    {
        std::vector<std::vector<TrainingEffect> > layers;
        std::map<int, TrainingModelVariant> variants;

        void addVariant(int iKey, int iVariant, const char* szSuffix, const char* szAnimation)
        {
            const TrainingModelVariant kVariant = { iVariant, szSuffix, szAnimation };
            variants.insert(std::make_pair(iKey, kVariant));
        }
    };

    struct TrainingRegistry
    {
        PromotionTypes ids[NUM_TRAINING_EFFECTS];
        UnitTypes owners[NUM_TRAINING_EFFECTS];
        TrainingRequirements requirements[NUM_TRAINING_EFFECTS];
        std::vector<int> effects;
        std::vector<UnitTypes> trees;
        typedef std::pair<PromotionTypes, LandCombatProfile> ProfileBonus;
        std::vector<std::vector<ProfileBonus> > profileBonuses;
        std::vector<const char*> plotAttackHelp;
        std::vector<PromotionTypes> cityAttack, hillsAttack;
        std::vector<std::vector<PromotionTypes> > terrainAttack, featureAttack;
        std::map<UnitTypes, TrainingModelSet> models;

        TrainingRegistry() : effects(GC.getNumPromotionInfos(), -1), trees(GC.getNumUnitInfos(), NO_UNIT),
            profileBonuses(GC.getNumUnitInfos()), plotAttackHelp(GC.getNumPromotionInfos()),
            terrainAttack(GC.getNumTerrainInfos()), featureAttack(GC.getNumFeatureInfos())
        {
            for (int i = 0; i < NUM_TRAINING_EFFECTS; ++i)
            {
                ids[i] = (PromotionTypes)GC.getInfoTypeForString(trainingPromotions[i].type);
                if (ids[i] != NO_PROMOTION) effects[ids[i]] = i;
                const char* szUnit = trainingPromotions[i].unit;
                owners[i] = szUnit == NULL ? NO_UNIT : (UnitTypes)GC.getInfoTypeForString(szUnit);
                if (owners[i] != NO_UNIT) trees[owners[i]] = owners[i];
            }
#include "UnitPromotionPaths.inc"
        }

        void addProfileBonus(TrainingEffect eEffect, int iAttack, int iArmor, int iPenetration,
            int iAccuracy, int iCover, int iReach, int iCityCover, int iWoodsAttack, int iOpenAccuracy, int iMountedAttack,
            int iCityAttack)
        {
            const LandCombatProfile kBonus = { iAttack, iArmor, iPenetration, iAccuracy, iCover, iReach, MELEE_WEAPON,
                iCityCover, iWoodsAttack, iOpenAccuracy, iMountedAttack, iCityAttack };
            if (ids[eEffect] != NO_PROMOTION && owners[eEffect] != NO_UNIT)
                profileBonuses[owners[eEffect]].push_back(std::make_pair(ids[eEffect], kBonus));
        }

        void addPlotAttack(const char* szPromotion, const char* szPlot, const char* szHelp)
        {
            const PromotionTypes ePromotion = (PromotionTypes)GC.getInfoTypeForString(szPromotion);
            if (ePromotion == NO_PROMOTION) return;
            plotAttackHelp[ePromotion] = szHelp;
            if (strcmp(szPlot, "CITY") == 0) cityAttack.push_back(ePromotion);
            else if (strcmp(szPlot, "HILLS") == 0) hillsAttack.push_back(ePromotion);
            else
            {
                const int iPlotType = GC.getInfoTypeForString(szPlot);
                if (iPlotType < 0) return;
                if (strncmp(szPlot, "TERRAIN_", 8) == 0) terrainAttack[iPlotType].push_back(ePromotion);
                else featureAttack[iPlotType].push_back(ePromotion);
            }
        }
    };

    const TrainingRegistry& trainingRegistry()
    {
        static const TrainingRegistry registry;
        return registry;
    }

    int trainingEffect(PromotionTypes ePromotion)
    {
        return ePromotion == NO_PROMOTION ? -1 : trainingRegistry().effects[ePromotion];
    }

    bool hasTraining(const CvUnit& kUnit, TrainingEffect eEffect)
    {
        const PromotionTypes ePromotion = trainingRegistry().ids[eEffect];
        return ePromotion != NO_PROMOTION && kUnit.isHasPromotion(ePromotion) &&
            canTrainPromotion(ePromotion, kUnit.getUnitType());
    }

    int masteryBonus(const CvUnit& kUnit, UnitMastery::Effect eEffect)
    {
        return UnitMastery::modifier(kUnit.getUnitType(), kUnit.getTeam(), eEffect);
    }

	LandCombatProfile combatProfile(const CvUnit& kUnit)
	{
		const LandCombatProfile* pProfile = findLandCombatProfile(kUnit.getUnitType());
		const LandCombatProfile kFallback = { std::max(1, kUnit.baseCombatStr()), 0, 0, 0, 0, 1, MELEE_WEAPON };
		LandCombatProfile kProfile = pProfile == NULL ? kFallback : *pProfile;
		kProfile.attack += hasTraining(kUnit, WARRIOR_LEGENDARY);
		kProfile.armor += masteryBonus(kUnit, UnitMastery::MASTERY_BATTLE_ARMOR) +
			hasTraining(kUnit, TRAINING_SHIELDS) + hasTraining(kUnit, WARRIOR_SHIELD);
		kProfile.penetration += masteryBonus(kUnit, UnitMastery::MASTERY_BATTLE_PENETRATION) + hasTraining(kUnit, WARRIOR_SPIKES);
		kProfile.accuracy += masteryBonus(kUnit, UnitMastery::MASTERY_BATTLE_ACCURACY) + hasTraining(kUnit, TRAINING_MARKSMAN);
		kProfile.cover += masteryBonus(kUnit, UnitMastery::MASTERY_BATTLE_COVER) +
			hasTraining(kUnit, WARRIOR_CAMOUFLAGE) + hasTraining(kUnit, WARRIOR_LEGENDARY);
		kProfile.reach += masteryBonus(kUnit, UnitMastery::MASTERY_BATTLE_REACH) +
			hasTraining(kUnit, TRAINING_FLANK) + hasTraining(kUnit, TRAINING_RANGE);
		const TrainingRegistry& kTraining = trainingRegistry();
		const UnitTypes eTree = kTraining.trees[kUnit.getUnitType()];
		if (eTree != NO_UNIT)
		{
			const std::vector<TrainingRegistry::ProfileBonus>& aBonuses = kTraining.profileBonuses[eTree];
			for (size_t i = 0; i < aBonuses.size(); ++i)
			{
				if (!kUnit.isHasPromotion(aBonuses[i].first)) continue;
				const LandCombatProfile& kBonus = aBonuses[i].second;
				kProfile.attack += kBonus.attack;
				kProfile.armor += kBonus.armor;
				kProfile.penetration += kBonus.penetration;
				kProfile.accuracy += kBonus.accuracy;
				kProfile.cover += kBonus.cover;
				kProfile.reach += kBonus.reach;
				kProfile.cityCover += kBonus.cityCover;
				kProfile.woodsAttack += kBonus.woodsAttack;
				kProfile.openAccuracy += kBonus.openAccuracy;
				kProfile.mountedAttack += kBonus.mountedAttack;
				kProfile.cityAttack += kBonus.cityAttack;
			}
		}
		return kProfile;
	}

	bool isCavalry(const CvUnit& kUnit)
	{
		static const int iMounted = GC.getInfoTypeForString("UNITCOMBAT_MOUNTED");
		return kUnit.getUnitCombatType() == iMounted;
	}

	bool hasCavalryReach(const CvUnit& kUnit)
	{
		static const int iElephantClass = GC.getInfoTypeForString("UNITCLASS_WAR_ELEPHANT");
		return isCavalry(kUnit) && kUnit.getUnitClassType() != iElephantClass;
	}

	bool isMountedBow(const CvUnit& kUnit)
	{
		return combatProfile(kUnit).weapon == MOUNTED_BOW_WEAPON;
	}

	bool isMeleeCavalry(const CvUnit& kUnit)
	{
		return hasCavalryReach(kUnit) && combatProfile(kUnit).weapon == MELEE_WEAPON;
	}

	int rowRole(const CvUnit& kUnit)
	{
		const BattleWeapon eWeapon = combatProfile(kUnit).weapon;
		return eWeapon == SIEGE_WEAPON ? 2 : (eWeapon == MELEE_WEAPON ? 0 : 1);
	}

	bool isWooded(const CvPlot& kPlot)
	{
		static const int iForest = GC.getInfoTypeForString("FEATURE_FOREST");
		static const int iJungle = GC.getInfoTypeForString("FEATURE_JUNGLE");
		return kPlot.getFeatureType() == iForest || kPlot.getFeatureType() == iJungle;
	}

	bool isMarsh(const CvPlot& kPlot)
	{
		static const int iMarsh = GC.getInfoTypeForString("TERRAIN_MARSH");
		static const int iMud = GC.getInfoTypeForString("FEATURE_MUD");
		return kPlot.getTerrainType() == iMarsh || kPlot.getFeatureType() == iMud;
	}

	bool openMountedGround(const CvPlot& kPlot)
	{
		return !kPlot.isCity() && !kPlot.isHills() && !isWooded(kPlot) && !isMarsh(kPlot);
	}

	bool canReachByFire(const CvUnit& kUnit, const CvPlot& kPlot, int iReach,
		int iSourceRow, int iTargetRow, int iLaneGap, int iGap = 0)
	{
		const int iLateral = isMountedBow(kUnit) && openMountedGround(kPlot) ? std::max(0, iLaneGap - 1) : iLaneGap;
		return iGap + iLateral + 2 * std::max(0, iSourceRow + iTargetRow - 1) <= iReach;
	}

	bool isFootArcher(const CvUnit& kUnit)
	{
		static const int iArcher = GC.getInfoTypeForString("UNITCOMBAT_ARCHER");
		return kUnit.getUnitCombatType() == iArcher;
	}

	bool canFightSecondRow(const CvUnit& kUnit)
	{
		static const int iSamurai = GC.getInfoTypeForString("UNIT_JAPAN_SAMURAI");
		return kUnit.getUnitType() == iSamurai || masteryBonus(kUnit, UnitMastery::MASTERY_SUPPORT_ROW) > 0;
	}

	bool canScreenSiege(const CvUnit& kUnit)
	{
		static const int iGun = GC.getInfoTypeForString("UNITCOMBAT_GUN");
		static const int iMechanized = GC.getInfoTypeForString("UNIT_MECHANIZED_INFANTRY");
		return kUnit.getUnitType() == iMechanized ||
			(kUnit.getUnitCombatType() == iGun && combatProfile(kUnit).weapon == GUN_WEAPON);
	}

	int trainedReach(const CvUnit& kUnit, int iRating)
	{
		if (rowRole(kUnit) == 2) return iRating;
		static const PromotionTypes aeDrill[] = {
			(PromotionTypes)GC.getInfoTypeForString("PROMOTION_DRILL1"),
			(PromotionTypes)GC.getInfoTypeForString("PROMOTION_DRILL2"),
			(PromotionTypes)GC.getInfoTypeForString("PROMOTION_DRILL3"),
			(PromotionTypes)GC.getInfoTypeForString("PROMOTION_DRILL4")
		};
		for (int i = 0; i < 4 && (rowRole(kUnit) != 0 || hasCavalryReach(kUnit)); ++i)
			if (aeDrill[i] != NO_PROMOTION && kUnit.isHasPromotion(aeDrill[i])) ++iRating;
		static const PromotionTypes eFlanking = (PromotionTypes)GC.getInfoTypeForString("PROMOTION_FLANKING2");
		if (hasCavalryReach(kUnit) && eFlanking != NO_PROMOTION && kUnit.isHasPromotion(eFlanking)) ++iRating;
		return iRating;
	}

	int flankingRating(const CvUnit& kUnit, const CvPlot& kPlot)
	{
		int iRating = trainedReach(kUnit, combatProfile(kUnit).reach);
		if (rowRole(kUnit) == 2) return iRating;
		static const PromotionTypes eWoodsman = (PromotionTypes)GC.getInfoTypeForString("PROMOTION_WOODSMAN3");
		const bool bWoods = isWooded(kPlot);
		if (bWoods && (rowRole(kUnit) != 0 || hasCavalryReach(kUnit)) && eWoodsman != NO_PROMOTION && kUnit.isHasPromotion(eWoodsman)) ++iRating;
		if (hasCavalryReach(kUnit))
			iRating = std::max(isMeleeCavalry(kUnit) ? 1 : 0, iRating - (isMarsh(kPlot) ? 2 : (bWoods ? 1 : 0)));
		return iRating;
	}

	int profileRating(const CvUnit& kUnit);

	int formationRating(const CvUnit& kUnit)
	{
		return profileRating(kUnit) * kUnit.currHitPoints();
	}

	int combatWidth(TeamTypes eTeam, const CvPlot& kPlot)
	{
		int iField = 3;
		if (eTeam != NO_TEAM)
		{
			for (size_t i = 0; i < sizeof(aWidthTechs) / sizeof(aWidthTechs[0]); ++i)
			{
				const TechTypes eTech = (TechTypes)GC.getInfoTypeForString(aWidthTechs[i]);
				if (eTech != NO_TECH && GET_TEAM(eTeam).isHasTech(eTech)) ++iField;
			}
		}
		iField = std::min(iField, (int)MAX_REGULAR_BATTLE_WIDTH);
		if (const CvCity* pCity = kPlot.getPlotCity())
		{
			const int iDefense = pCity->getDefenseModifier(false);
			if (iDefense >= 40) return std::max(2, iField / 2);
			if (iDefense > 0) return std::max(2, iField * 3 / 5);
			return std::max(2, iField * 3 / 4);
		}
		return iField;
	}

	struct BattleFrontage
	{
		BattleFrontage(const CvPlot& kPlot, TeamTypes eAttack, TeamTypes eDefense)
			: attack(combatWidth(eAttack, kPlot)), defense(combatWidth(eDefense, kPlot)), grid(std::max(attack, defense)) {}

		int attack, defense, grid;
	};

	struct StrongerUnit
	{
		const CvPlot& plot;
		const std::set<UnitKey>* held;
		StrongerUnit(const CvPlot& kPlot, const std::set<UnitKey>* pHeld = NULL) : plot(kPlot), held(pHeld) {}

		bool operator()(const CvUnit* pLeft, const CvUnit* pRight) const
		{
			if (held != NULL && !held->empty())
			{
				const bool bLeft = held->find(unitKey(pLeft->getIDInfo())) != held->end();
				const bool bRight = held->find(unitKey(pRight->getIDInfo())) != held->end();
				if (bLeft != bRight) return bLeft;
			}
			const int iLeft = formationRating(*pLeft);
			const int iRight = formationRating(*pRight);
			if (iLeft != iRight) return iLeft > iRight;
			return unitKey(pLeft->getIDInfo()) < unitKey(pRight->getIDInfo());
		}
	};

	void placeCavalryOnWings(Units& kRow)
	{
		Units aLeft, aCenter, aRight;
		bool bLeft = true;
		for (size_t i = 0; i < kRow.size(); ++i)
		{
			CvUnit* pUnit = kRow[i];
			if (hasCavalryReach(*pUnit))
			{
				(bLeft ? aLeft : aRight).push_back(pUnit);
				bLeft = !bLeft;
			}
			else
				aCenter.push_back(pUnit);
		}
		aLeft.insert(aLeft.end(), aCenter.begin(), aCenter.end());
		aLeft.insert(aLeft.end(), aRight.rbegin(), aRight.rend());
		kRow.swap(aLeft);
	}

	struct NearerBattleCenter
	{
		const int centerTwice;
		explicit NearerBattleCenter(int iWidth) : centerTwice(iWidth + 1) {}
		bool operator()(int iLeft, int iRight) const
		{
			return abs(2 * iLeft - centerTwice) < abs(2 * iRight - centerTwice);
		}
	};

	CvUnit* findTerrainFrontUnit(const Units& kFront, bool bWooded, int iRank, const CvUnit* pExclude = NULL)
	{
		const PromotionTypes eTraining = CvUnit::landBattleWidthPromotion(bWooded, iRank);
		const PromotionTypes eAdvanced = bWooded && iRank == 0 ? CvUnit::landBattleWidthPromotion(true, 1) : NO_PROMOTION;
		for (size_t i = 0; i < kFront.size(); ++i)
		{
			CvUnit* pUnit = kFront[i];
			if (pUnit != pExclude && ((eTraining != NO_PROMOTION && pUnit->isHasPromotion(eTraining)) ||
				(eAdvanced != NO_PROMOTION && pUnit->isHasPromotion(eAdvanced))))
				return pUnit;
		}
		return NULL;
	}

	enum { FRONT_ROW, RANGED_ROW, SIEGE_ROW, EXPOSED_ROW, BATTLE_ROWS };

	struct Formation
	{
		Units rows[BATTLE_ROWS];
		std::vector<int> lanes[BATTLE_ROWS];
		Units targets;
		std::vector<int> targetLanes;
		Units reserves;
		const CvPlot& plot;
		int width;
		int firstStandardLane;
		int sideWidth;

		Formation(const Units& kUnits, int iWidth, int iSideWidth, const CvPlot& kPlot, const LandBattleSide* pSide = NULL)
			: plot(kPlot), width(iWidth), firstStandardLane(1 + (iWidth - iSideWidth) / 2), sideWidth(iSideWidth)
		{
			std::set<UnitKey> aHeld, aFortified, aPinnedFire;
			std::map<int, CvUnit*> aPreviousLanes;
			if (pSide != NULL)
			{
				for (size_t i = 0; i < pSide->units.size(); ++i)
				{
					const LandBattleUnit& kMember = pSide->units[i];
					if (kMember.fortifiedArcher) aFortified.insert(unitKey(kMember.unit));
					if (kMember.pinned) aPinnedFire.insert(unitKey(kMember.unit));
					if (kMember.frontLane < 0) continue;
					CvUnit* pUnit = ::getUnit(kMember.unit);
					if (combatant(pUnit) && 2 * pUnit->currHitPoints() >= pUnit->maxHitPoints() && rowRole(*pUnit) == 0 &&
						std::find(kUnits.begin(), kUnits.end(), pUnit) != kUnits.end())
					{
						aHeld.insert(unitKey(kMember.unit));
						aPreviousLanes[kMember.frontLane] = pUnit;
					}
				}
			}
			Units aRoles[3];
			for (size_t i = 0; i < kUnits.size(); ++i)
				aRoles[rowRole(*kUnits[i])].push_back(kUnits[i]);
			std::sort(aRoles[0].begin(), aRoles[0].end(), StrongerUnit(kPlot, &aHeld));
			for (int iRole = 1; iRole <= 2; ++iRole)
				std::sort(aRoles[iRole].begin(), aRoles[iRole].end(), StrongerUnit(kPlot));

			const bool bCity = kPlot.isCity();
			const bool bWooded = isWooded(kPlot);
			const bool bMarsh = isMarsh(kPlot);
			const int iPenalty = bCity ? 0 : (bWooded || bMarsh ? 2 : (kPlot.isHills() ? 1 : 0));
			const int iTerrainWidth = std::max(2, sideWidth - iPenalty);
			const int iExtraSlots = bMarsh ? 0 : range((int)aRoles[0].size() - iTerrainWidth, 0, sideWidth - iTerrainWidth);
			Units aTrained;
			if (iExtraSlots == 2)
			{
				CvUnit* pAdvanced = findTerrainFrontUnit(aRoles[0], true, 1);
				CvUnit* pBasic = findTerrainFrontUnit(aRoles[0], true, 0, pAdvanced);
				if (pAdvanced != NULL && pBasic != NULL)
				{
					aTrained.push_back(pBasic);
					aTrained.push_back(pAdvanced);
				}
			}
			if (iExtraSlots > 0 && aTrained.empty())
			{
				CvUnit* pTrained = findTerrainFrontUnit(aRoles[0], bWooded, 0);
				if (pTrained != NULL) aTrained.push_back(pTrained);
			}
			const int iWingSlots = !bCity && iPenalty == 0 ?
				range((int)aRoles[0].size() - iTerrainWidth, 0, BATTLE_WING_LANES) : 0;
			Units aWings, aCore;
			for (size_t i = 0; i < aRoles[0].size(); ++i)
			{
				CvUnit* pUnit = aRoles[0][i];
				if (std::find(aTrained.begin(), aTrained.end(), pUnit) != aTrained.end()) continue;
				if ((int)aWings.size() < iWingSlots && isMeleeCavalry(*pUnit))
					aWings.push_back(pUnit);
				else
					((int)aCore.size() < iTerrainWidth ? aCore : reserves).push_back(pUnit);
			}

			const size_t iScreens = aCore.size() + aTrained.size();
			const int iFreeWings = BATTLE_WING_LANES - (int)aWings.size();
			const int iHorseWings = openMountedGround(kPlot) ?
				range((int)aRoles[1].size() - (iScreens == 0 ? 1 : 0), 0, iFreeWings) : 0;
			Units aExposed;
			for (Units::iterator it = aRoles[1].begin(); it != aRoles[1].end() && (int)aExposed.size() < iHorseWings;)
			{
				if (isMountedBow(**it) && aPinnedFire.find(unitKey((*it)->getIDInfo())) == aPinnedFire.end())
				{
					aExposed.push_back(*it);
					it = aRoles[1].erase(it);
				}
				else
					++it;
			}
			const int iExtraRanged = !bCity && iScreens > 0 ?
				range((int)aRoles[1].size() - (int)iScreens, 0, iFreeWings - (int)aExposed.size()) : 0;
			const int iExposedSlots = (int)aExposed.size() + iExtraRanged;
			for (Units::iterator it = aRoles[1].begin(); it != aRoles[1].end() && (int)aExposed.size() < iExposedSlots;)
			{
				if ((*it)->getUnitCombatType() == GC.getInfoTypeForString("UNITCOMBAT_GUN") ||
					aFortified.find(unitKey((*it)->getIDInfo())) != aFortified.end())
				{
					aExposed.push_back(*it);
					it = aRoles[1].erase(it);
				}
				else
					++it;
			}

			Units aRanged = aRoles[1];
			for (size_t i = 0; i < reserves.size(); ++i)
				if (canFightSecondRow(*reserves[i])) aRanged.push_back(reserves[i]);
			std::sort(aRanged.begin(), aRanged.end(), StrongerUnit(kPlot));
			Units& kSecond = rows[RANGED_ROW];
			const int iFrontVacancies = std::max(0, iTerrainWidth - (int)iScreens);
			const int iSecondSlots = range(std::max((int)iScreens, (int)aRanged.size() - iFrontVacancies),
				0, std::min(iTerrainWidth, (int)aRanged.size()));
			kSecond.assign(aRanged.begin(), aRanged.begin() + iSecondSlots);
			for (size_t i = 0; i < kSecond.size(); ++i)
			{
				reserves.erase(std::remove(reserves.begin(), reserves.end(), kSecond[i]), reserves.end());
				aRoles[1].erase(std::remove(aRoles[1].begin(), aRoles[1].end(), kSecond[i]), aRoles[1].end());
			}
			// Fill vacant front slots with infantry as needed to screen siege.
			size_t iSiegeScreens = iScreens;
			for (Units::iterator it = aRoles[1].begin(); it != aRoles[1].end() &&
				(int)aCore.size() < iTerrainWidth && iSiegeScreens < aRoles[2].size();)
			{
				if (canScreenSiege(**it))
				{
					aCore.push_back(*it);
					it = aRoles[1].erase(it);
					++iSiegeScreens;
				}
				else
					++it;
			}
			Units aThird = aRoles[2];
			for (size_t i = 0; i < aRoles[1].size(); ++i)
				if (!isMountedBow(*aRoles[1][i]) && flankingRating(*aRoles[1][i], plot) >= 2) aThird.push_back(aRoles[1][i]);
			rows[SIEGE_ROW].assign(aThird.begin(), aThird.begin() + std::min(iSiegeScreens, aThird.size()));
			for (int iRole = 1; iRole <= 2; ++iRole)
				for (size_t i = 0; i < aRoles[iRole].size(); ++i)
				{
					CvUnit* pUnit = aRoles[iRole][i];
					if (std::find(rows[SIEGE_ROW].begin(), rows[SIEGE_ROW].end(), pUnit) == rows[SIEGE_ROW].end())
						((int)aCore.size() < iTerrainWidth ? aCore : reserves).push_back(pUnit);
				}

			const int iFirstCore = 1 + (iWidth - (int)aCore.size()) / 2;
			int iFirst = 1 + (iWidth - (int)(aCore.size() + aTrained.size())) / 2;
			placeCavalryOnWings(aCore);
			Units aPinned(aCore.size(), NULL);
			for (size_t i = 0; i < aCore.size(); ++i)
			{
				const std::map<int, CvUnit*>::const_iterator it = aPreviousLanes.find(iFirstCore + (int)i);
				if (it != aPreviousLanes.end() && std::find(aCore.begin(), aCore.end(), it->second) != aCore.end())
					aPinned[i] = it->second;
			}
			Units::const_iterator itNext = aCore.begin();
			Units& kFront = rows[FRONT_ROW];
			const Units::iterator itRightTrained = aTrained.begin() + (iFirstCore - iFirst);
			kFront.insert(kFront.end(), aTrained.begin(), itRightTrained);
			if (!aWings.empty())
			{
				--iFirst;
				kFront.push_back(aWings.front());
			}
			for (size_t i = 0; i < aPinned.size(); ++i)
			{
				if (aPinned[i] != NULL)
					kFront.push_back(aPinned[i]);
				else
				{
					while (std::find(aPinned.begin(), aPinned.end(), *itNext) != aPinned.end()) ++itNext;
					kFront.push_back(*itNext++);
				}
			}
			kFront.insert(kFront.end(), itRightTrained, aTrained.end());
			if (aWings.size() == 2)
				kFront.push_back(aWings.back());
			for (size_t i = 0; i < kFront.size(); ++i)
				lanes[FRONT_ROW].push_back(iFirst + (int)i);
			const int aiExposedLanes[] = { iFirst - 1, iFirst + (int)kFront.size() };
			size_t iExposed = 0;
			for (int iWing = 0; iWing < 2 && iExposed < aExposed.size(); ++iWing)
			{
				const int iLane = aiExposedLanes[iWing];
				if (iLane < 0 || iLane > width + 1) continue;
				rows[EXPOSED_ROW].push_back(aExposed[iExposed++]);
				lanes[EXPOSED_ROW].push_back(iLane);
			}
			reserves.insert(reserves.end(), aExposed.begin() + iExposed, aExposed.end());
		}

		bool canAimFrom(const Formation& kEnemy, int iRow, const CvUnit& kSource, int iLane) const
		{
			const int iSourceRow = iRow == EXPOSED_ROW ? FRONT_ROW : iRow;
			const int iRole = rowRole(kSource);
			const int iReach = flankingRating(kSource, plot);
			for (int iTargetRow = 0; iTargetRow < BATTLE_ROWS; ++iTargetRow)
			{
				const int iDepth = iTargetRow == EXPOSED_ROW ? FRONT_ROW : iTargetRow;
				for (size_t i = 0; i < kEnemy.lanes[iTargetRow].size(); ++i)
				{
					const int iTargetLane = kEnemy.lanes[iTargetRow][i];
					const int iDistance = abs(iLane - iTargetLane);
					bool bCanStrike = false;
					if (iRole == 2)
						bCanStrike = iSourceRow == SIEGE_ROW ? iDepth == FRONT_ROW : iDistance == 0 && iDepth <= RANGED_ROW;
					else if (iRole == 1)
						bCanStrike = canReachByFire(kSource, plot, iReach, iSourceRow, iDepth, iDistance) ||
							(iSourceRow == FRONT_ROW && iDistance == 0 && iDepth <= RANGED_ROW);
					else if (iSourceRow == RANGED_ROW)
						bCanStrike = iDepth == FRONT_ROW && iDistance == 0;
					else if (isMeleeCavalry(kSource))
						bCanStrike = iDepth + 1 + iDistance <= iReach;
					else
						bCanStrike = iDepth == FRONT_ROW ? iDistance == 0 ||
							iTargetLane == iLane + (2 * iLane <= width + 1 ? 1 : -1) : iDepth == RANGED_ROW && iDistance == 0;
					if (bCanStrike) return true;
				}
			}
			return false;
		}

		bool trim(const Formation& kEnemy, int iRow)
		{
			bool bChanged = false;
			for (int i = (int)rows[iRow].size() - 1; i >= 0; --i)
			{
				const int iLane = lanes[iRow][i];
				const std::vector<int>& kFront = lanes[FRONT_ROW];
				const bool bRemainsWing = iRow != EXPOSED_ROW || (!kFront.empty() &&
					(iLane == kFront.front() - 1 || iLane == kFront.back() + 1));
				if (bRemainsWing && canAimFrom(kEnemy, iRow, *rows[iRow][i], iLane)) continue;
				reserves.push_back(rows[iRow][i]);
				rows[iRow].erase(rows[iRow].begin() + i);
				lanes[iRow].erase(lanes[iRow].begin() + i);
				bChanged = true;
			}
			return bChanged;
		}

		bool placeSupportUnit(const Formation& kEnemy, int iRow, int iUnit, const std::vector<int>& aScreened,
			std::vector<int>& aOccupants, std::vector<bool>& aVisited) const
		{
			const CvUnit& kUnit = *rows[iRow][iUnit];
			const bool bPreferWing = hasCavalryReach(kUnit);
			// Try free positions first. Move a deployed unit only if keeping it
			// there would leave another unit without a reachable target.
			for (int iPass = 0; iPass < 2; ++iPass)
			{
				for (size_t i = 0; i < aScreened.size(); ++i)
				{
					const size_t iSlot = bPreferWing ? aScreened.size() - 1 - i : i;
					const int iOccupant = aOccupants[iSlot];
					if (aVisited[iSlot] || (iOccupant >= 0) != (iPass == 1) ||
						!canAimFrom(kEnemy, iRow, kUnit, aScreened[iSlot])) continue;
					aVisited[iSlot] = true;
					if (iOccupant >= 0 && !placeSupportUnit(kEnemy, iRow, iOccupant, aScreened, aOccupants, aVisited))
						continue;
					aOccupants[iSlot] = iUnit;
					return true;
				}
			}
			return false;
		}

		void finish(const Formation& kEnemy)
		{
			std::vector<int> aScreened;
			for (size_t i = 0; i < rows[FRONT_ROW].size(); ++i)
			{
				const int iLane = lanes[FRONT_ROW][i];
				if (iLane >= firstStandardLane && iLane < firstStandardLane + sideWidth)
					aScreened.push_back(iLane);
			}
			std::stable_sort(aScreened.begin(), aScreened.end(), NearerBattleCenter(width));
			for (int iRow = RANGED_ROW; iRow <= SIEGE_ROW; ++iRow)
			{
				Units& kRow = rows[iRow];
				std::vector<int> aOccupants(aScreened.size(), -1);
				for (size_t i = 0; i < kRow.size(); ++i)
				{
					std::vector<bool> aVisited(aScreened.size(), false);
					if (!placeSupportUnit(kEnemy, iRow, (int)i, aScreened, aOccupants, aVisited))
						reserves.push_back(kRow[i]);
				}
				Units aDeployed;
				std::vector<int>& kLanes = lanes[iRow];
				for (size_t i = 0; i < aOccupants.size(); ++i)
				{
					if (aOccupants[i] < 0) continue;
					aDeployed.push_back(kRow[aOccupants[i]]);
					kLanes.push_back(aScreened[i]);
				}
				kRow.swap(aDeployed);
			}
			std::map<int, CvUnit*> aTargets;
			for (int iRow = FRONT_ROW; iRow <= EXPOSED_ROW; iRow += EXPOSED_ROW)
				for (size_t i = 0; i < rows[iRow].size(); ++i)
					aTargets[lanes[iRow][i]] = rows[iRow][i];
			for (std::map<int, CvUnit*>::const_iterator it = aTargets.begin(); it != aTargets.end(); ++it)
			{
				targetLanes.push_back(it->first);
				targets.push_back(it->second);
			}
		}

		bool isFrontLane(int iLane) const
		{
			const std::vector<int>& kLanes = lanes[FRONT_ROW];
			return std::find(kLanes.begin(), kLanes.end(), iLane) != kLanes.end();
		}
	};

	void deployAgainst(Formation& kAttack, Formation& kDefense)
	{
		// Removing one position may remove the only target of another.
		for (;;)
		{
			bool bChanged = kAttack.trim(kDefense, FRONT_ROW);
			if (kDefense.trim(kAttack, FRONT_ROW)) bChanged = true;
			if (kAttack.trim(kDefense, EXPOSED_ROW)) bChanged = true;
			if (kDefense.trim(kAttack, EXPOSED_ROW)) bChanged = true;
			if (!bChanged) break;
		}
		kAttack.finish(kDefense);
		kDefense.finish(kAttack);
	}

	int profileRating(const CvUnit& kUnit)
	{
		const LandCombatProfile kStats = combatProfile(kUnit);
		return kStats.attack + kStats.armor + kStats.penetration;
	}

	int cityCover(const CvPlot& kPlot)
	{
		const CvCity* pCity = kPlot.getPlotCity();
		const int iDefense = pCity == NULL ? 0 : pCity->getDefenseModifier(false);
		return iDefense >= 40 ? 2 : (iDefense > 0 ? 1 : 0);
	}

	int plotAttack(const CvUnit& kUnit, const CvPlot& kPlot, int iCityAttack)
	{
		const TrainingRegistry& kTraining = trainingRegistry();
		const std::vector<PromotionTypes>* aBonuses[] = {
			kPlot.isCity() ? &kTraining.cityAttack : NULL,
			kPlot.isHills() ? &kTraining.hillsAttack : NULL,
			kPlot.getTerrainType() != NO_TERRAIN ? &kTraining.terrainAttack[kPlot.getTerrainType()] : NULL,
			kPlot.getFeatureType() != NO_FEATURE ? &kTraining.featureAttack[kPlot.getFeatureType()] : NULL
		};
		int iBonus = kPlot.isCity() ? iCityAttack : 0;
		for (size_t i = 0; i < sizeof(aBonuses) / sizeof(aBonuses[0]); ++i)
		{
			if (aBonuses[i] == NULL) continue;
			for (size_t j = 0; j < aBonuses[i]->size(); ++j)
				iBonus += kUnit.isHasPromotion((*aBonuses[i])[j]);
		}
		return iBonus;
	}

	double damage(const CvUnit& kSource, const CvUnit& kTarget, const CvPlot& kPlot, bool bAttacker,
		bool bRanged, int iCover, double fShare = 1.0, int iPercent = 100)
	{
		LandCombatProfile kSourceStats = combatProfile(kSource);
		LandCombatProfile kTargetStats = combatProfile(kTarget);
		const int iRole = rowRole(kSource);
		if (!bRanged && kSourceStats.woodsAttack && isWooded(kPlot)) kSourceStats.attack += kSourceStats.woodsAttack;
		if (bRanged && kSourceStats.openAccuracy && openMountedGround(kPlot)) kSourceStats.accuracy += kSourceStats.openAccuracy;
		if (!bRanged && hasTraining(kSource, TRAINING_CHARGE)) ++kSourceStats.attack;
		if (!bRanged && hasTraining(kSource, WARRIOR_CLUB) && !isWooded(kPlot)) ++kSourceStats.attack;
		if (bRanged && hasTraining(kTarget, WARRIOR_DEFLECTION)) ++kTargetStats.armor;
		if (bRanged && hasTraining(kSource, TRAINING_KESHIK) && openMountedGround(kPlot)) ++kSourceStats.accuracy;
		if (!bRanged && iRole != 0 && kSourceStats.weapon != VEHICLE_WEAPON)
		{
			if (kSourceStats.weapon == GUN_WEAPON || kSourceStats.weapon == SIEGE_WEAPON) kSourceStats.attack *= 2;
			kSourceStats.penetration = 0;
		}
		static const int iSpearman = GC.getInfoTypeForString("UNITCLASS_SPEARMAN");
		static const int iLightSpearman = GC.getInfoTypeForString("UNITCLASS_LIGHT_SPEARMAN");
		static const int iPikeman = GC.getInfoTypeForString("UNITCLASS_PIKEMAN");
		static const int iPhalanx = GC.getInfoTypeForString("UNIT_GREEK_PHALANX");
		static const int iChariot = GC.getInfoTypeForString("UNITCLASS_CHARIOT");
		if (!bRanged && ((isCavalry(kTarget) &&
			(kSource.getUnitClassType() == iSpearman || kSource.getUnitClassType() == iLightSpearman ||
				kSource.getUnitClassType() == iPikeman)) ||
			(kSource.getUnitType() == iPhalanx && kTarget.getUnitClassType() == iChariot)))
			kSourceStats.attack *= 2;
		if (!bRanged && kSourceStats.mountedAttack && isCavalry(kTarget)) kSourceStats.attack += kSourceStats.mountedAttack;
		const int iBonus = kSource.getExtraCombatPercent() + (kPlot.isCity() && bAttacker ? kSource.cityAttackModifier() : 0);
		const int iPlotAttack = plotAttack(kSource, kPlot, kSourceStats.cityAttack);
		const double fAttack = (kSourceStats.attack * std::max(0, 100 + iBonus) + 100 * iPlotAttack) * iPercent / 10000.0;
		const int iArmorBonus = kPlot.isCity() && bAttacker ? kTarget.cityDefenseModifier() : 0;
		const double fArmor = kTargetStats.armor * std::max(0, 100 + iArmorBonus) / 100.0;
		const int iNet = kSourceStats.accuracy - iCover;
		const double fCover = !bRanged ? 1.0 : (iNet >= 0 ? 2.0 * (iNet + 1) / (iNet + 2) : 2.0 / (2 - iNet));
		const int iSiegeDamage = bRanged && kTargetStats.weapon == SIEGE_WEAPON ?
			masteryBonus(kSource, UnitMastery::MASTERY_SIEGE_DAMAGE) : 0;
		return (4 * std::max(0.0, fAttack - std::max(0.0, fArmor - kSourceStats.penetration)) * fCover + iSiegeDamage) * fShare;
	}

	struct BattleSlot
	{
		CvUnit* unit;
		int row, lane;
		BattleSlot(CvUnit* pUnit, int iRow, int iLane) : unit(pUnit), row(iRow), lane(iLane) {}
	};

	typedef std::vector<BattleSlot> BattleSlots;
	typedef std::map<UnitKey, LandBattleUnit*> BattleMembers;

	BattleSlots battleSlots(const Formation& kFormation)
	{
		BattleSlots aSlots;
		for (int iRow = 0; iRow < BATTLE_ROWS; ++iRow)
			for (size_t i = 0; i < kFormation.rows[iRow].size(); ++i)
				aSlots.push_back(BattleSlot(kFormation.rows[iRow][i], iRow == EXPOSED_ROW ? FRONT_ROW : iRow,
					kFormation.lanes[iRow][i]));
		return aSlots;
	}

	void battleStrengthSplit(const BattleSlots& kSlots, const Units& kUnits, const LandBattleSide* pSide, int& iPower)
	{
		iPower = 0;
		for (size_t i = 0; i < kUnits.size(); ++i)
		{
			const CvUnit& kUnit = *kUnits[i];
			const LandBattleUnit* pMember = NULL;
			if (pSide != NULL)
				for (size_t j = 0; j < pSide->units.size(); ++j)
					if (unitKey(pSide->units[j].unit) == unitKey(kUnit.getIDInfo())) { pMember = &pSide->units[j]; break; }
			if (!combatant(&kUnit) || (pMember != NULL && pMember->morale <= 0)) continue;
			bool bDeployed = false;
			for (size_t j = 0; j < kSlots.size(); ++j)
				if (kSlots[j].unit == &kUnit) { bDeployed = true; break; }
			const LandCombatProfile kStats = combatProfile(kUnit);
			const int iMorale = pMember == NULL ? 100 : std::min(100, 100 * pMember->morale / std::max(1, pMember->entryMorale));
			iPower += (kStats.attack + kStats.armor + kStats.penetration) * kUnit.currHitPoints() * iMorale *
				(bDeployed ? 2 : 1) / 100;
		}
	}

	bool ready(const BattleSlot& kSlot, const BattleMembers& kMembers)
	{
		return combatant(kSlot.unit) && kMembers.find(unitKey(kSlot.unit->getIDInfo()))->second->morale > 0;
	}

	int shotCover(const BattleSlot& kTarget, bool bDefending, const CvPlot& kPlot, const BattleMembers& kMembers)
	{
		static const int iForest = GC.getInfoTypeForString("FEATURE_FOREST");
		const LandBattleUnit& kMember = *kMembers.find(unitKey(kTarget.unit->getIDInfo()))->second;
		const LandCombatProfile kProfile = combatProfile(*kTarget.unit);
		int iCover = kProfile.cover + (kPlot.getFeatureType() == iForest ? 1 : 0);
		if (bDefending && kPlot.isCity()) iCover += kProfile.cityCover;
		if (isMountedBow(*kTarget.unit) && openMountedGround(kPlot) && !kMember.pinned) ++iCover;
		if (bDefending && kProfile.weapon != MELEE_WEAPON) iCover += cityCover(kPlot) + kMember.fortifyCover;
		if (bDefending && kMember.fortifyCover > 0 && hasTraining(*kTarget.unit, TRAINING_ENTRENCH)) ++iCover;
		return iCover;
	}

	struct BattleStrike
	{
		int side, source, target, damage;
		BattleStrike(int iSide, int iSource, int iTarget, int iDamage)
			: side(iSide), source(iSource), target(iTarget), damage(iDamage) {}
	};

	typedef std::vector<BattleStrike> BattleStrikes;

	std::vector<IDInfo> firingUnits(const BattleSlots aSlots[2], const std::vector<bool> aFired[2])
	{
		std::vector<IDInfo> aUnits;
		for (int iSide = 0; iSide < 2; ++iSide)
			for (size_t i = 0; i < aFired[iSide].size(); ++i)
				if (aFired[iSide][i]) aUnits.push_back(aSlots[iSide][i].unit->getIDInfo());
		return aUnits;
	}

	std::vector<IDInfo> strikingUnits(const BattleSlots aSlots[2], const BattleStrikes& kStrikes)
	{
		std::vector<IDInfo> aUnits;
		std::set<UnitKey> aSeen;
		for (size_t i = 0; i < kStrikes.size(); ++i)
		{
			const BattleStrike& kStrike = kStrikes[i];
			const IDInfo kID = aSlots[kStrike.side][kStrike.source].unit->getIDInfo();
			if (aSeen.insert(unitKey(kID)).second) aUnits.push_back(kID);
		}
		return aUnits;
	}

	void planFire(const BattleSlots aSlots[2], const BattleMembers aMembers[2], const CvPlot& kPlot, int iGap,
		BattleStrikes& kStrikes, std::vector<bool> aFired[2])
	{
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			const BattleSlots& kOwn = aSlots[iSide];
			const BattleSlots& kEnemy = aSlots[1 - iSide];
			aFired[iSide].assign(kOwn.size(), false);
			std::vector<double> aExpected(kEnemy.size(), 0);
			std::vector<int> aSplash(kEnemy.size(), 0);
			for (size_t i = 0; i < kOwn.size(); ++i)
			{
				const BattleSlot& kSource = kOwn[i];
				const int iRole = rowRole(*kSource.unit);
				const bool bSupport = iRole == 0 && kSource.row == RANGED_ROW && canFightSecondRow(*kSource.unit);
				if (!ready(kSource, aMembers[iSide]) || (iRole == 0 && !bSupport) ||
					aMembers[iSide].find(unitKey(kSource.unit->getIDInfo()))->second->pinned ||
					(iRole == 2 && kSource.row != SIEGE_ROW)) continue;
				const int iReach = bSupport ? 0 : flankingRating(*kSource.unit, kPlot);
				if (iRole == 2 && iGap > iReach) continue;
				const double fShare = bSupport ? 0.5 : 1.0;
				int iTarget = -1;
				double fBest = -1;
				for (size_t j = 0; j < kEnemy.size(); ++j)
				{
					const BattleSlot& kTarget = kEnemy[j];
					if (!ready(kTarget, aMembers[1 - iSide])) continue;
					const int iLaneGap = abs(kSource.lane - kTarget.lane);
					if (iRole == 2 ? kTarget.row != FRONT_ROW :
						!canReachByFire(*kSource.unit, kPlot, iReach, kSource.row, kTarget.row, iLaneGap, iGap)) continue;
					const double fDamage = damage(*kSource.unit, *kTarget.unit, kPlot, iSide == ATTACK, true,
						shotCover(kTarget, iSide == ATTACK, kPlot, aMembers[1 - iSide]), fShare);
					double fScore = std::min(fDamage, std::max(0.0, kTarget.unit->currHitPoints() - aExpected[j]));
					if (kTarget.row == FRONT_ROW)
					{
						int iScreenHP = 0;
						for (size_t n = 0; n < kOwn.size(); ++n)
							if (kOwn[n].row == FRONT_ROW && kOwn[n].lane == kTarget.lane && ready(kOwn[n], aMembers[iSide]))
								iScreenHP = kOwn[n].unit->currHitPoints();
						fScore *= 1.5 + std::max(0, kTarget.unit->currHitPoints() - iScreenHP) / 100.0;
					}
					if (iRole == 2) fScore = 1.0 / (1 + iLaneGap);
					if (fScore > fBest)
					{
						fBest = fScore;
						iTarget = (int)j;
					}
				}
				if (iTarget < 0) continue;
				aFired[iSide][i] = true;
				const BattleSlot& kAim = kEnemy[iTarget];
				aExpected[iTarget] += damage(*kSource.unit, *kAim.unit, kPlot, iSide == ATTACK, true,
					shotCover(kAim, iSide == ATTACK, kPlot, aMembers[1 - iSide]), fShare);
				const int iRoll = 65 + GC.getGameINLINE().getSorenRandNum(71, "Land battle fire");
				if (iRole == 2)
				{
					const int iAccuracy = combatProfile(*kSource.unit).accuracy;
					const int iScatterPerSide = range(20 - 5 * iAccuracy, 0, 50);
					const int iScatter = GC.getGameINLINE().getSorenRandNum(100, "Land battle siege scatter");
					const int iImpact = kAim.lane + (iScatter >= 100 - iScatterPerSide ? 1 :
						(iScatter < iScatterPerSide ? -1 : 0));
					const int iSplash = masteryBonus(*kSource.unit, UnitMastery::MASTERY_SPLASH);
					for (size_t j = 0; j < kEnemy.size(); ++j)
					{
						const BattleSlot& kTarget = kEnemy[j];
						const int iOffset = abs(kTarget.lane - iImpact);
						if (iOffset > (iSplash > 0 ? 1 : 0) || kTarget.row != FRONT_ROW ||
							!ready(kTarget, aMembers[1 - iSide])) continue;
						int iDamage = (int)(damage(*kSource.unit, *kTarget.unit, kPlot, iSide == ATTACK, true,
							shotCover(kTarget, iSide == ATTACK, kPlot, aMembers[1 - iSide]), iOffset == 0 ? 1.0 : iSplash / 100.0, iRoll) + 0.5);
						if (iOffset != 0)
						{
							iDamage = std::min(iDamage, std::max(0, kTarget.unit->currHitPoints() - 1 - aSplash[j]));
							aSplash[j] += iDamage;
						}
						kStrikes.push_back(BattleStrike(iSide, (int)i, (int)j, iDamage));
					}
				}
				else
				{
					double fDamage = damage(*kSource.unit, *kAim.unit, kPlot, iSide == ATTACK, true,
						shotCover(kAim, iSide == ATTACK, kPlot, aMembers[1 - iSide]), fShare, iRoll);
					const int iDoubleChance = masteryBonus(*kSource.unit, UnitMastery::MASTERY_FOREST_DOUBLE_DAMAGE);
					static const int iForest = GC.getInfoTypeForString("FEATURE_FOREST");
					if (fDamage > 0 && iDoubleChance > 0 && kPlot.getFeatureType() == iForest &&
						GC.getGameINLINE().getSorenRandNum(100, "Land battle fire arrows") < iDoubleChance)
						fDamage *= 2;
					kStrikes.push_back(BattleStrike(iSide, (int)i, iTarget, (int)(fDamage + 0.5)));
				}
			}
		}
	}

	int meleeTarget(const BattleSlot& kSource, const BattleSlots& kOwn, const BattleSlots& kEnemy,
		const BattleMembers& kMembers, const CvPlot& kPlot, int iWidth, bool bAttacker)
	{
		const int iInward = 2 * kSource.lane <= iWidth + 1 ? 1 : -1;
		if (!isMeleeCavalry(*kSource.unit))
		{
			const int aiRows[] = { FRONT_ROW, FRONT_ROW, RANGED_ROW };
			const int aiLanes[] = { kSource.lane, kSource.lane + iInward, kSource.lane };
			for (int i = 0; i < 3; ++i)
				for (size_t j = 0; j < kEnemy.size(); ++j)
					if (kEnemy[j].row == aiRows[i] && kEnemy[j].lane == aiLanes[i] && ready(kEnemy[j], kMembers))
						return (int)j;
			return -1;
		}

		const int iReach = std::max(1, flankingRating(*kSource.unit, kPlot));
		std::vector<int> aRoute;
		std::vector<int> aDistance(4 * (iWidth + 2), -1);
		const int iStride = iWidth + 2;
		aRoute.push_back(kSource.lane);
		aDistance[kSource.lane] = 0;
		int iBest = -1;
		double fBest = -1;
		for (size_t i = 0; i < aRoute.size(); ++i)
		{
			const int iCell = aRoute[i];
			const int iRow = iCell / iStride;
			const int iLane = iCell % iStride;
			const int aiRows[] = { iRow + 1, iRow, iRow, iRow - 1 };
			const int aiLanes[] = { iLane, iLane - 1, iLane + 1, iLane };
			for (int iStep = 0; iStep < 4; ++iStep)
			{
				const int iNextRow = aiRows[iStep], iNextLane = aiLanes[iStep];
				if (iNextRow < 0 || iNextRow > 3 || iNextLane < 0 || iNextLane >= iStride ||
					((kPlot.isCity() || isWooded(kPlot) || isMarsh(kPlot)) && (iNextLane == 0 || iNextLane == iWidth + 1))) continue;
				const int iNext = iNextRow * iStride + iNextLane;
				if (aDistance[iNext] >= 0) continue;
				aDistance[iNext] = aDistance[iCell] + 1;
				int iBlock = 0;
				for (size_t j = 0; j < kEnemy.size(); ++j)
				{
					const BattleSlot& kTarget = kEnemy[j];
					if (kTarget.row + 1 != iNextRow || kTarget.lane != iNextLane || !ready(kTarget, kMembers)) continue;
					iBlock = kTarget.unit->currHitPoints();
					double fScore = std::min((double)iBlock, damage(*kSource.unit, *kTarget.unit, kPlot, bAttacker, false, 0));
					if (iNextRow == 1)
					{
						int iScreenHP = 0;
						for (size_t n = 0; n < kOwn.size(); ++n)
							if (kOwn[n].row == FRONT_ROW && kOwn[n].lane == iNextLane && combatant(kOwn[n].unit))
								iScreenHP = kOwn[n].unit->currHitPoints();
						fScore *= 1 + std::max(0, iBlock - iScreenHP) / 100.0;
						if (iNextLane == kSource.lane) fScore *= 2;
					}
					if (fScore > fBest) { iBest = (int)j; fBest = fScore; }
				}
				if (iBlock <= 25 && aDistance[iNext] < iReach) aRoute.push_back(iNext);
			}
		}
		return iBest;
	}

	double meleeShare(const CvUnit& kUnit)
	{
		if (rowRole(kUnit) == 0) return 1.0;
		return rowRole(kUnit) == 2 || isMountedBow(kUnit) ? 0.25 : 0.5;
	}

	void planShock(const BattleSlots aSlots[2], const BattleMembers aMembers[2], const CvPlot& kPlot,
		int iWidth, const std::vector<bool> aFired[2], BattleStrikes& kStrikes, std::vector<int> aPrimary[2])
	{
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			const BattleSlots& kOwn = aSlots[iSide];
			const BattleSlots& kEnemy = aSlots[1 - iSide];
			aPrimary[iSide].assign(kOwn.size(), -1);
			for (size_t i = 0; i < kOwn.size(); ++i)
			{
				const BattleSlot& kSource = kOwn[i];
				if (kSource.row != FRONT_ROW || aFired[iSide][i] || !ready(kSource, aMembers[iSide])) continue;
				const int iTarget = meleeTarget(kSource, kOwn, kEnemy, aMembers[1 - iSide], kPlot, iWidth, iSide == ATTACK);
				if (iTarget < 0) continue;
				aPrimary[iSide][i] = iTarget;
				const int iRoll = 75 + GC.getGameINLINE().getSorenRandNum(51, "Land battle shock");
				kStrikes.push_back(BattleStrike(iSide, (int)i, iTarget, (int)(damage(*kSource.unit, *kEnemy[iTarget].unit,
					kPlot, iSide == ATTACK, false, 0, meleeShare(*kSource.unit), iRoll) + 0.5)));
			}
		}
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			const BattleSlots& kOwn = aSlots[iSide];
			const BattleSlots& kEnemy = aSlots[1 - iSide];
			for (size_t i = 0; i < kOwn.size(); ++i)
			{
				const BattleSlot& kSource = kOwn[i];
				const bool bRanged = rowRole(*kSource.unit) != 0;
				if (bRanged && aPrimary[iSide][i] >= 0) continue;
				int iBest = -1, iNearest = 0;
				double fThreat = -1;
				for (size_t j = 0; j < kEnemy.size(); ++j)
				{
					const int iDistance = abs(kSource.lane - kEnemy[j].lane);
					if (aPrimary[1 - iSide][j] != (int)i ||
						(!bRanged && (iDistance == 0 || aPrimary[iSide][i] == (int)j))) continue;
					const double fDamage = damage(*kEnemy[j].unit, *kSource.unit, kPlot, iSide == DEFENSE, false, 0);
					if (fDamage > fThreat || (fDamage == fThreat && iDistance < iNearest))
					{
						iBest = (int)j;
						iNearest = iDistance;
						fThreat = fDamage;
					}
				}
				if (iBest < 0) continue;
				const double fShare = meleeShare(*kSource.unit) * (!bRanged || aFired[iSide][i] ? 0.5 : 1.0);
				const int iRoll = 75 + GC.getGameINLINE().getSorenRandNum(51, "Land battle counter");
				kStrikes.push_back(BattleStrike(iSide, (int)i, iBest, (int)(damage(*kSource.unit, *kEnemy[iBest].unit,
					kPlot, iSide == ATTACK, false, 0, fShare, iRoll) + 0.5)));
			}
		}
	}

	void planPursuit(const BattleSlots aSlots[2], const BattleMembers aMembers[2], const CvPlot& kPlot,
		int iWinner, BattleStrikes& kStrikes)
	{
		const BattleSlots& kOwn = aSlots[iWinner];
		const BattleSlots& kEnemy = aSlots[1 - iWinner];
		std::vector<int> aExpected(kEnemy.size(), 0);
		const bool bAttacker = iWinner == ATTACK;
		for (size_t i = 0; i < kOwn.size(); ++i)
		{
			const BattleSlot& kSource = kOwn[i];
			const CvUnit& kUnit = *kSource.unit;
			if (!ready(kSource, aMembers[iWinner])) continue;
			const bool bRanged = rowRole(kUnit) == 1;
			if (!bRanged && (!isMeleeCavalry(kUnit) || (bAttacker && kPlot.isCity()))) continue;
			if (bRanged && aMembers[iWinner].find(unitKey(kUnit.getIDInfo()))->second->pinned) continue;

			const int iReach = flankingRating(kUnit, kPlot);
			int iTarget = -1, iBest = 0;
			for (size_t j = 0; j < kEnemy.size(); ++j)
			{
				const BattleSlot& kTarget = kEnemy[j];
				if (!combatant(kTarget.unit) || kTarget.unit->currHitPoints() <= aExpected[j]) continue;
				const int iLaneGap = abs(kSource.lane - kTarget.lane);
				if (bRanged ? !canReachByFire(kUnit, kPlot, iReach, kSource.row, kTarget.row, iLaneGap, 1) :
					1 + iLaneGap + kTarget.row > iReach) continue;
				const int iCover = bRanged ? shotCover(kTarget, bAttacker, kPlot, aMembers[1 - iWinner]) : 0;
				const int iHit = (int)(damage(kUnit, *kTarget.unit, kPlot, bAttacker, bRanged, iCover, 0.5) + 0.5);
				const int iEffective = std::min(iHit, kTarget.unit->currHitPoints() - aExpected[j]);
				if (iEffective > iBest)
				{
					iTarget = (int)j;
					iBest = iEffective;
				}
			}
			if (iTarget < 0) continue;
			aExpected[iTarget] += iBest;
			kStrikes.push_back(BattleStrike(iWinner, (int)i, iTarget, iBest));
		}
	}

	void applyBattlePhase(const BattleSlots aSlots[2], const BattleMembers aMembers[2], const BattleStrikes& kStrikes,
		CvPlot& kPlot, int aiLosses[2], std::vector<IDInfo>& kDead, bool bAnimateLater, std::vector<LandBattleDamage>& kDamage,
		bool bPursuit = false)
	{
		std::vector<std::vector<int> > aHits[2];
		std::vector<int> aTotals[2], aHP[2], aCredit[2], aMoraleAttackPercent[2];
		std::vector<double> aMorale[2], aRecovery[2];
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			const size_t n = aSlots[iSide].size(), m = aSlots[1 - iSide].size();
			aHits[iSide].assign(n, std::vector<int>(m, 0));
			aTotals[iSide].assign(n, 0);
			aCredit[iSide].assign(n, -1);
			aMorale[iSide].assign(n, 0);
			aRecovery[iSide].assign(n, 0);
			aiLosses[iSide] = 0;
			for (size_t i = 0; i < n; ++i)
			{
				const CvUnit& kUnit = *aSlots[iSide][i].unit;
				aHP[iSide].push_back(kUnit.currHitPoints());
				aMoraleAttackPercent[iSide].push_back(100 + 50 * hasTraining(kUnit, WARRIOR_TATTOOS) +
					25 * hasTraining(kUnit, WARRIOR_LEGENDARY));
			}
		}
		for (size_t i = 0; i < kStrikes.size(); ++i)
		{
			const BattleStrike& kStrike = kStrikes[i];
			aHits[kStrike.side][kStrike.source][kStrike.target] += kStrike.damage;
			aTotals[1 - kStrike.side][kStrike.target] += kStrike.damage;
		}
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			const int iEnemy = 1 - iSide;
			for (size_t i = 0; i < aSlots[iSide].size(); ++i)
			{
				const int iTotal = aTotals[iSide][i];
				if (iTotal <= 0) continue;
				double fStrongest = 0;
				for (size_t j = 0; j < aSlots[iEnemy].size(); ++j)
				{
					const double fHit = aHits[iEnemy][j][i] * std::min(1.0, (double)aHP[iSide][i] / iTotal);
					const double fReturn = aHits[iSide][i][j] * std::min(1.0,
						(double)aHP[iEnemy][j] / std::max(1, aTotals[iEnemy][j]));
					aMorale[iSide][i] += MORALE_DAMAGE_MULTIPLIER * std::max(0.0, fHit - 0.5 * fReturn) *
						aMoraleAttackPercent[iEnemy][j] / 100;
					if (fHit > fStrongest) { fStrongest = fHit; aCredit[iSide][i] = (int)j; }
				}
				if (iTotal >= aHP[iSide][i] && aCredit[iSide][i] >= 0)
					aRecovery[iEnemy][aCredit[iSide][i]] += 10;
			}
		}
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			for (size_t i = 0; i < aSlots[iSide].size(); ++i)
			{
				const BattleSlot& kSlot = aSlots[iSide][i];
				LandBattleUnit& kMember = *aMembers[iSide].find(unitKey(kSlot.unit->getIDInfo()))->second;
				if (aHP[iSide][i] <= 0 || (!bPursuit && kMember.morale <= 0)) continue;
				double fDelta = aRecovery[iSide][i] - aMorale[iSide][i];
				for (size_t j = 0; j < aSlots[iSide].size(); ++j)
					if (abs(kSlot.row - aSlots[iSide][j].row) + abs(kSlot.lane - aSlots[iSide][j].lane) == 1)
						fDelta += 0.15 * (aRecovery[iSide][j] - aMorale[iSide][j]);
				if (!bPursuit) kMember.morale = range((int)floor(kMember.morale + fDelta + 0.5), 0, MAX_MORALE);
				const int iDamage = std::min(aHP[iSide][i], aTotals[iSide][i]);
				if (!iDamage) continue;
				const int iCredit = aCredit[iSide][i];
				CvUnit* pSource = iCredit < 0 ? NULL : aSlots[1 - iSide][iCredit].unit;
				kSlot.unit->setDamage(kSlot.unit->getDamage() + iDamage, pSource == NULL ? NO_PLAYER : pSource->getOwnerINLINE(), !bAnimateLater);
				aiLosses[iSide] += iDamage;
				const LandBattleDamage kHit = {
					kSlot.unit->getIDInfo(), pSource == NULL ? IDInfo(NO_PLAYER, -1) : pSource->getIDInfo(), iDamage, 0
				};
				kDamage.push_back(kHit);
				if (iDamage == aHP[iSide][i]) kDead.push_back(kSlot.unit->getIDInfo());
			}
		}
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			for (size_t i = 0; i < aSlots[iSide].size(); ++i)
			{
				const int iCredit = aCredit[iSide][i];
				CvUnit* pTarget = aSlots[iSide][i].unit;
				if (iCredit < 0 || aHP[iSide][i] == 0 || pTarget->currHitPoints() > 0) continue;
				CvUnit* pSource = aSlots[1 - iSide][iCredit].unit;
				if (!combatant(pSource)) continue;
				const bool bAttackerKilled = iSide == ATTACK;
				if (pTarget->isBarbarian()) GET_PLAYER(pSource->getOwnerINLINE()).changeWinsVsBarbs(1);
				GET_TEAM(pTarget->getTeam()).changeWarWeariness(pSource->getTeam(), kPlot,
					GC.getDefineINT(bAttackerKilled ? "WW_UNIT_KILLED_ATTACKING" : "WW_UNIT_KILLED_DEFENDING"));
				GET_TEAM(pSource->getTeam()).changeWarWeariness(pTarget->getTeam(), kPlot,
					GC.getDefineINT(bAttackerKilled ? "WW_UNIT_KILLED_DEFENDING" : "WW_UNIT_KILLED_ATTACKING"));
				GET_TEAM(pSource->getTeam()).AI_changeWarSuccess(pTarget->getTeam(),
					GC.getDefineINT(bAttackerKilled ? "WAR_SUCCESS_DEFENDING" : "WAR_SUCCESS_ATTACKING"));
				if (!bAttackerKilled && !pSource->getDamage() && !pTarget->isAnimal() &&
					GET_PLAYER(pSource->getOwnerINLINE()).getCivics((CivicOptionTypes)GC.getInfoTypeForString("CIVICOPTION_LABOR")) ==
						(CivicTypes)GC.getInfoTypeForString("CIVIC_SLAVERY") &&
					combatProfile(*pSource).attack > combatProfile(*pTarget).attack &&
					GC.getGameINLINE().getSorenRandNum(100, "Land battle slavery capture") < 50)
					pSource->captureCombatSlave(*pTarget);
				GC.getGameINLINE().rewardCrusadeCombat(pSource, pTarget);
				CvEventReporter::getInstance().combatResult(pSource, pTarget);
			}
		}
	}

	enum { BATTLE_CONTINUES, BATTLE_WITHDRAWAL, BATTLE_ROUT, BATTLE_DESTROYED };
	enum { PLAY_INITIAL, PLAY_FIRE, PLAY_SHOCK, PLAY_ATTACK_WINS, PLAY_DEFENSE_WINS, PLAY_DISENGAGE, PLAY_REBALANCE, PLAY_APPROACH, PLAY_PURSUIT };

	bool checkBattleRetreat(const LandBattle& kBattle, bool bCity, bool bShock, int aiRetreat[2])
	{
		double afCasualties[2];
		bool abAdvantage[2];
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			int iLiving = 0, iBroken = 0;
			double fWounded = 0;
			const LandBattleSide& kSide = kBattle.sides[iSide];
			for (size_t i = 0; i < kSide.units.size(); ++i)
			{
				const LandBattleUnit& kMember = kSide.units[i];
				const CvUnit* pUnit = ::getUnit(kMember.unit);
				if (!combatant(pUnit)) continue;
				++iLiving;
				if (kMember.morale <= 0) ++iBroken;
				if (4 * pUnit->currHitPoints() <= pUnit->maxHitPoints()) fWounded += 1;
			}
			const int iRout = bCity && iSide == DEFENSE ? 75 : 60;
			aiRetreat[iSide] = iLiving == 0 ? BATTLE_DESTROYED :
				(100 * iBroken >= iRout * iLiving ? BATTLE_ROUT : BATTLE_CONTINUES);
			afCasualties[iSide] = (kSide.units.size() - iLiving + 0.35 * fWounded) / std::max((size_t)1, kSide.units.size());
			const int iTaken = kBattle.recentLosses[0][iSide] + kBattle.recentLosses[1][iSide];
			const int iDealt = kBattle.recentLosses[0][1 - iSide] + kBattle.recentLosses[1][1 - iSide];
			abAdvantage[iSide] = iDealt > iTaken && 5 * iDealt >= 6 * iTaken;
		}
		if (bShock && !aiRetreat[0] && !aiRetreat[1])
		{
			for (int iSide = 0; iSide < 2; ++iSide)
				if (!abAdvantage[iSide] && afCasualties[iSide] >= 0.45 && afCasualties[iSide] - afCasualties[1 - iSide] >= 0.10)
					aiRetreat[iSide] = BATTLE_WITHDRAWAL;
			if (!aiRetreat[0] && !aiRetreat[1] && !abAdvantage[0] && !abAdvantage[1] &&
				std::min(afCasualties[0], afCasualties[1]) >= 0.55)
				aiRetreat[0] = aiRetreat[1] = BATTLE_WITHDRAWAL;
		}
		return aiRetreat[0] != BATTLE_CONTINUES || aiRetreat[1] != BATTLE_CONTINUES;
	}

	bool safeRetreatTile(const Units& kUnits, const CvPlot& kPlot)
	{
		if (kPlot.isWater() || GC.getGameINLINE().isLandBattlePlot(kPlot)) return false;
		for (size_t i = 0; i < kUnits.size(); ++i)
		{
			const CvUnit& kUnit = *kUnits[i];
			if (kPlot.isEnemyCity(kUnit) || (kUnit.plot() != &kPlot && !kUnit.canMoveInto(&kPlot, false, false, true)))
				return false;
			for (CLLNode<IDInfo>* pNode = kPlot.headUnitNode(); pNode != NULL; pNode = kPlot.nextUnitNode(pNode))
			{
				const CvUnit* pOther = ::getUnit(pNode->m_data);
				if (pOther != NULL && !pOther->isDead() && pOther->isEnemy(kUnit.getTeam(), &kPlot))
					return false;
			}
		}
		return true;
	}

	struct SearchPlot { CvPlot* plot; int distance; };

	CvPlot* findRetreat(const Units& kUnits, CvPlot& kOrigin, const CvPlot& kBattlePlot)
	{
		std::vector<SearchPlot> aOpen;
		std::set<int> aSeen;
		SearchPlot kStart = { &kOrigin, 0 };
		aOpen.push_back(kStart);
		aSeen.insert(plotIndex(kOrigin));
		aSeen.insert(plotIndex(kBattlePlot));
		CvPlot* pFallback = NULL;
		for (size_t i = 0; i < aOpen.size(); ++i)
		{
			SearchPlot kCurrent = aOpen[i];
			if (kCurrent.plot != &kBattlePlot && safeRetreatTile(kUnits, *kCurrent.plot))
			{
				if (kCurrent.plot->getTeam() == kUnits.front()->getTeam()) return kCurrent.plot;
				if (pFallback == NULL) pFallback = kCurrent.plot;
			}
			if (kCurrent.distance == 3) continue;
			for (int j = 0; j < NUM_DIRECTION_TYPES; ++j)
			{
				CvPlot* pNext = plotDirection(kCurrent.plot->getX_INLINE(), kCurrent.plot->getY_INLINE(), (DirectionTypes)j);
				if (pNext != NULL && aSeen.insert(plotIndex(*pNext)).second && safeRetreatTile(kUnits, *pNext))
				{
					SearchPlot kNext = { pNext, kCurrent.distance + 1 };
					aOpen.push_back(kNext);
				}
			}
		}
		return pFallback;
	}

	void retreat(const Units& kLosers, const CvPlot& kPlot, PlayerTypes eWinner, bool bRout)
	{
		if (bRout)
		{
			for (size_t i = 0; i < kLosers.size(); ++i)
			{
				CvUnit& kUnit = *kLosers[i];
				std::vector<CvPlot*> aSafe;
				for (int n = 0; n < NUM_DIRECTION_TYPES; ++n)
				{
					CvPlot* pNext = plotDirection(kUnit.getX_INLINE(), kUnit.getY_INLINE(), (DirectionTypes)n);
					if (pNext != NULL && pNext != &kPlot && safeRetreatTile(Units(1, &kUnit), *pNext))
						aSafe.push_back(pNext);
				}
				CvPlot* pDestination = aSafe.empty() ? findRetreat(Units(1, &kUnit), *kUnit.plot(), kPlot) :
					aSafe[GC.getGameINLINE().getSorenRandNum((int)aSafe.size(), "Land battle rout direction")];
				if (pDestination == NULL) kUnit.kill(false, eWinner);
				else
				{
					kUnit.getGroup()->clearMissionQueue();
					kUnit.setImmobileTimer(std::max(2, kUnit.getImmobileTimer()));
					kUnit.finishMoves();
					if (kUnit.plot() != pDestination)
						kUnit.setXY(pDestination->getX_INLINE(), pDestination->getY_INLINE(), true, true);
				}
			}
			return;
		}
		std::map<int, Units> aByOrigin;
		for (size_t i = 0; i < kLosers.size(); ++i)
			aByOrigin[plotIndex(*kLosers[i]->plot())].push_back(kLosers[i]);
		for (std::map<int, Units>::iterator it = aByOrigin.begin(); it != aByOrigin.end(); ++it)
		{
			const Units& kUnits = it->second;
			CvPlot* pDestination = findRetreat(kUnits, *kUnits.front()->plot(), kPlot);
			std::vector<IDInfo> aUnits;
			for (size_t i = 0; i < kUnits.size(); ++i)
				aUnits.push_back(kUnits[i]->getIDInfo());
			for (size_t i = 0; i < aUnits.size(); ++i)
			{
				CvUnit* pUnit = ::getUnit(aUnits[i]);
				if (!combatant(pUnit)) continue;
				if (pDestination == NULL)
					pUnit->kill(false, eWinner);
				else
				{
					pUnit->getGroup()->clearMissionQueue();
					pUnit->setImmobileTimer(std::max(2, pUnit->getImmobileTimer()));
					pUnit->finishMoves();
					if (pUnit->plot() != pDestination)
						pUnit->setXY(pDestination->getX_INLINE(), pDestination->getY_INLINE(), true, true);
				}
			}
		}
	}

	void battleMessage(PlayerTypes ePlayer, const char* szKey, const CvPlot& kPlot)
	{
		if (!GET_PLAYER(ePlayer).isHuman()) return;
		gDLL->getInterfaceIFace()->addMessage(ePlayer, false, GC.getEVENT_MESSAGE_TIME(), gDLL->getText(szKey),
			NULL, MESSAGE_TYPE_INFO, NULL, NO_COLOR, kPlot.getX_INLINE(), kPlot.getY_INLINE(), true, true);
	}

	bool canSeeBattleArrival(const CvUnit& kUnit, const CvPlot& kOrigin, const CvPlot& kDestination, TeamTypes eViewer)
	{
		return eViewer != NO_TEAM && kOrigin.isVisible(eViewer, false) && kDestination.isVisible(eViewer, false) &&
			!kUnit.isInvisible(eViewer, false);
	}

	void stageLandBattleModel(CvUnit& kUnit, LandBattleModel& kModel, TeamTypes eViewer,
		bool bRefresh = false, bool bShow = true)
	{
		if (kModel.drawPlot < 0 || kUnit.getEntity() == NULL || kUnit.isFighting()) return;
		CvPlot* pOrigin = kUnit.plot();
		CvPlot* pDrawPlot = GC.getMapINLINE().plotByIndexINLINE(kModel.drawPlot);
		if (pOrigin == NULL || pDrawPlot == NULL) return;
		const bool bAtBattlePlot = canSeeBattleArrival(kUnit, *pOrigin, *pDrawPlot, eViewer);
		if (bRefresh || kModel.atBattlePlot != bAtBattlePlot)
		{
			CvPlot* pRequested = bAtBattlePlot ? pDrawPlot : pOrigin;
#if ARFC_ENABLE_REPORTING
			const bool bTrace = traceBattleFor(eViewer) && pDrawPlot->isVisible(eViewer, false);
			const unsigned int uiFormationReads = kModel.formationReads;
			const unsigned int uiFacingReads = kModel.facingReads;
			const CvUnitFormationInfo& kFormation = GC.getUnitFormationInfo(kModel.formation);
			const unsigned int uiEntryReads = kFormation.getFormationEntryReads();
#endif
			kUnit.placeLandBattleEntity(*pRequested, bShow && bAtBattlePlot && kModel.arrivalStart == 0);
#if ARFC_ENABLE_REPORTING
			if (bTrace)
			{
				const NiPoint3 kRequested = pRequested->getPoint();
				NiPoint3 kAnchor(0, 0, 0);
				const bool bHasAnchor = GC.getGameINLINE().getLandBattleUnitAnchor(kUnit, kModel.drawPlot, kAnchor);
				traceBattle("set_position unit=%d:%d entity=%p requested_plot=%d (%d,%d) tile_center=(%.2f,%.2f,%.2f) "
					"estimated_slot_ground=%d (%.2f,%.2f,%.2f) refresh=%d fog_origin=%d fog_battle=%d invisible=%d "
					"formation_reads_during_call=%u facing_reads_during_call=%u slot_entries_read=%u selected=%d",
					kUnit.getOwnerINLINE(), kUnit.getID(), (const void*)kUnit.getEntity(), plotIndex(*pRequested),
					pRequested->getX_INLINE(), pRequested->getY_INLINE(), kRequested.x, kRequested.y, kRequested.z,
					bHasAnchor, kAnchor.x, kAnchor.y, kAnchor.z, bRefresh, !pOrigin->isVisible(eViewer, false),
					!pDrawPlot->isVisible(eViewer, false), kUnit.isInvisible(eViewer, false),
					kModel.formationReads - uiFormationReads, kModel.facingReads - uiFacingReads,
					kFormation.getFormationEntryReads() - uiEntryReads, kUnit.IsSelected());
			}
#endif
		}
		kModel.atBattlePlot = bAtBattlePlot;
	}
	void appendBattleFormationModels(const Formation& kAttack, const Formation& kDefense, const CvPlot& kPlot, DirectionTypes eAttackFacing,
		std::map<UnitKey, LandBattleModel>& aModels)
	{
		const Formation* aFormations[] = { &kAttack, &kDefense };
		const int iBattlePlot = plotIndex(kPlot);
		const DirectionTypes eDefenseFacing = (DirectionTypes)((eAttackFacing + NUM_DIRECTION_TYPES / 2) % NUM_DIRECTION_TYPES);
		int aFirstLane[2][DISPLAY_ROWS];
		int aLastLane[2][DISPLAY_ROWS];
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			for (int iRow = 0; iRow < DISPLAY_ROWS; ++iRow)
			{
				aFirstLane[iSide][iRow] = aFormations[ATTACK]->width + 1;
				aLastLane[iSide][iRow] = 0;
			}
			for (int iLine = 0; iLine < BATTLE_ROWS; ++iLine)
			{
				const std::vector<int>& kLanes = (*aFormations[iSide]).lanes[iLine];
				if (kLanes.empty()) continue;
				const int iRow = iLine == EXPOSED_ROW ? RANGED_ROW : iLine;
				aFirstLane[iSide][iRow] = std::min(aFirstLane[iSide][iRow], kLanes.front());
				aLastLane[iSide][iRow] = std::max(aLastLane[iSide][iRow], kLanes.back());
			}
		}
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			const Formation& kFormation = (*aFormations[iSide]);
			const DirectionTypes eFacing = iSide == ATTACK ? eAttackFacing : eDefenseFacing;
			// Center each visible row without changing combat lanes or spacing.
			const int iMirror = iSide == ATTACK ? 1 : -1;
			for (int iLine = 0; iLine < BATTLE_ROWS; ++iLine)
			{
				const Units& kUnits = kFormation.rows[iLine];
				const std::vector<int>& kLanes = kFormation.lanes[iLine];
				const int iRow = iLine == EXPOSED_ROW ? RANGED_ROW : iLine;
				const int iCenterTwice = aFirstLane[iSide][iRow] + aLastLane[iSide][iRow];
				for (size_t i = 0; i < kUnits.size(); ++i)
				{
					const CvUnit& kUnit = *kUnits[i];
					const int iOffset = iMirror * (2 * kLanes[i] - iCenterTwice) * 13 * BATTLE_MODEL_SCALE_PERCENT / 100;
					const int iSlot = range(CENTER_SLOT + iOffset, 0, DISPLAY_SLOTS - 1);
					const LandBattleModel kModel = {
						firstBattleFormation + iRow * DISPLAY_SLOTS + iSlot, BATTLE_MODEL_SCALE_PERCENT, eFacing, iBattlePlot, 0, false, false, false
					};
					aModels[unitKey(kUnit.getIDInfo())] = kModel;
				}
			}
			for (size_t i = 0; i < kFormation.reserves.size(); ++i)
			{
				const LandBattleModel kReserve = { -1, 100, NO_DIRECTION, -1, 0, false, false, false };
				aModels[unitKey(kFormation.reserves[i]->getIDInfo())] = kReserve;
			}
		}
	}
}

bool canTrainPromotion(PromotionTypes ePromotion, UnitTypes eUnit)
{
    const int iEffect = trainingEffect(ePromotion);
    if (iEffect < 0 || eUnit == NO_UNIT) return false;
    if (trainingPromotions[iEffect].unit != NULL)
        return trainingRegistry().owners[iEffect] != NO_UNIT &&
            trainingRegistry().owners[iEffect] == trainingRegistry().trees[eUnit];
    if (usesUnitTrainingTree(eUnit)) return false;
    const CvUnitInfo& kUnit = GC.getUnitInfo(eUnit);
    if (iEffect == TRAINING_BASIC) return kUnit.getCombat() > 0 || kUnit.getAirCombat() > 0;

    const DomainTypes eDomain = (DomainTypes)kUnit.getDomainType();
    const LandCombatProfile* pProfile = findLandCombatProfile(eUnit);
    const BattleWeapon eWeapon = pProfile == NULL ? MELEE_WEAPON : pProfile->weapon;
    const bool bRanged = eWeapon != MELEE_WEAPON;
    static const int iMounted = GC.getInfoTypeForString("UNITCOMBAT_MOUNTED");
    static const int iRecon = GC.getInfoTypeForString("UNITCOMBAT_RECON");
    static const int iElephant = GC.getInfoTypeForString("UNITCLASS_WAR_ELEPHANT");
    static const int iKeshik = GC.getInfoTypeForString("UNIT_MONGOL_KESHIK");
    const bool bMounted = kUnit.getUnitCombatType() == iMounted;
    switch (iEffect)
    {
    case TRAINING_CHARGE: return eDomain == DOMAIN_LAND && !bRanged;
    case TRAINING_SHIELDS: return eDomain == DOMAIN_LAND &&
        (eWeapon == MELEE_WEAPON || eWeapon == GUN_WEAPON || eWeapon == VEHICLE_WEAPON);
    case TRAINING_FLANK: return eDomain == DOMAIN_LAND && !bRanged && bMounted &&
        kUnit.getUnitClassType() != iElephant;
    case TRAINING_RANGE: return eDomain == DOMAIN_LAND && bRanged && eWeapon != SIEGE_WEAPON;
    case TRAINING_MARKSMAN: return eDomain == DOMAIN_LAND && bRanged;
    case TRAINING_ENTRENCH: return eDomain == DOMAIN_LAND && !bMounted && eWeapon != SIEGE_WEAPON;
    case TRAINING_KESHIK: return eUnit == iKeshik;
    case TRAINING_BOMBARD: return kUnit.getBombardRate() > 0;
    case TRAINING_RECOVERY: return eDomain == DOMAIN_LAND || eDomain == DOMAIN_SEA;
    case TRAINING_GUNNERY:
    case TRAINING_NAVIGATION: return eDomain == DOMAIN_SEA;
    case TRAINING_LOOKOUT: return eDomain == DOMAIN_SEA ||
        kUnit.getUnitCombatType() == iRecon;
    case TRAINING_FLIGHT_RANGE:
    case TRAINING_EVASION: return eDomain == DOMAIN_AIR;
    }
    return false;
}

bool usesUnitTrainingTree(UnitTypes eUnit)
{
    return eUnit != NO_UNIT && trainingRegistry().trees[eUnit] != NO_UNIT;
}

bool isUnitTrainingPromotion(PromotionTypes ePromotion)
{
    const int iEffect = trainingEffect(ePromotion);
    return iEffect >= 0 && trainingPromotions[iEffect].unit != NULL;
}

bool meetsTrainingRequirements(const CvUnit& kUnit, PromotionTypes ePromotion)
{
    const int iEffect = trainingEffect(ePromotion);
    if (iEffect < 0 || trainingPromotions[iEffect].unit == NULL) return true;
    const TrainingRequirements& kRules = trainingRegistry().requirements[iEffect];
    for (size_t i = 0; i < kRules.exclusions.size(); ++i)
        if (hasTraining(kUnit, kRules.exclusions[i])) return false;
    int iOwned = 0;
    for (size_t i = 0; i < kRules.options.size(); ++i)
        iOwned += hasTraining(kUnit, kRules.options[i]);
    return iOwned >= kRules.minimum;
}

const TrainingModelVariant* trainingModelVariant(const CvUnit& kUnit)
{
    if (!usesUnitTrainingTree(kUnit.getUnitType())) return NULL;
    const std::map<UnitTypes, TrainingModelSet>& kSets = trainingRegistry().models;
    const std::map<UnitTypes, TrainingModelSet>::const_iterator it = kSets.find(kUnit.getUnitType());
    if (it == kSets.end()) return NULL;
    const TrainingModelSet& kModels = it->second;
    int iKey = 0;
    for (size_t i = 0; i < kModels.layers.size(); ++i)
    {
        const std::vector<TrainingEffect>& kLayer = kModels.layers[i];
        // Later choices in a layer take priority over their lower tiers.
        int iChoice = (int)kLayer.size();
        while (iChoice > 0 && !hasTraining(kUnit, kLayer[iChoice - 1])) --iChoice;
        iKey = iKey * ((int)kLayer.size() + 1) + iChoice;
    }
    const std::map<int, TrainingModelVariant>::const_iterator variant = kModels.variants.find(iKey);
    return variant == kModels.variants.end() ? NULL : &variant->second;
}

int trainingPromotionValue(PromotionTypes ePromotion)
{
    const int iEffect = trainingEffect(ePromotion);
    return iEffect < 0 ? 0 : std::max(1, trainingPromotions[iEffect].aiValue);
}

CvWString trainingPromotionHelp(PromotionTypes ePromotion, bool& bReplaceStockHelp)
{
    const int iEffect = trainingEffect(ePromotion);
    if (iEffect < 0 || trainingPromotions[iEffect].help == NULL) return CvWString();
    bReplaceStockHelp = !trainingPromotions[iEffect].appendStockHelp;
    return gDLL->getText(trainingPromotions[iEffect].help);
}

CvWString trainingPromotionCountedPrerequisites(PromotionTypes ePromotion)
{
    const int iEffect = trainingEffect(ePromotion);
    if (iEffect < 0) return CvWString();
    const TrainingRegistry& kTraining = trainingRegistry();
    const TrainingRequirements& kRules = kTraining.requirements[iEffect];
    if (!kRules.showCount) return CvWString();

    CvWString szOptions;
    for (size_t i = 0; i < kRules.options.size(); ++i)
    {
        const PromotionTypes eOption = kTraining.ids[kRules.options[i]];
        if (eOption == NO_PROMOTION) continue;
        if (!szOptions.empty()) szOptions += L", ";
        szOptions += GC.getPromotionInfo(eOption).getDescription();
    }
    return gDLL->getText("TXT_KEY_PROMOTION_TRAINING_REQUIRES_COUNT", kRules.minimum, szOptions.GetCString());
}

CvWString trainingPromotionExclusion(PromotionTypes ePromotion)
{
    const int iEffect = trainingEffect(ePromotion);
    if (iEffect < 0) return CvWString();
    const TrainingRegistry& kTraining = trainingRegistry();
    const std::vector<TrainingEffect>& aExcluded = kTraining.requirements[iEffect].exclusions;
    CvWString szExclusions;
    for (size_t i = 0; i < aExcluded.size(); ++i)
    {
        const PromotionTypes eExcluded = kTraining.ids[aExcluded[i]];
        if (eExcluded == NO_PROMOTION) continue;
        if (!szExclusions.empty()) szExclusions += L", ";
        szExclusions += GC.getPromotionInfo(eExcluded).getDescription();
    }
    return szExclusions.empty() ? szExclusions :
        gDLL->getText("TXT_KEY_PROMOTION_TRAINING_EXCLUDES", szExclusions.GetCString());
}

CvWString plotAttackPromotionHelp(PromotionTypes ePromotion)
{
    const char* szHelp = trainingRegistry().plotAttackHelp[ePromotion];
    return szHelp == NULL ? CvWString() : gDLL->getText(szHelp);
}

LandCombatProfile getLandCombatProfile(const CvUnit& kUnit)
{
    LandCombatProfile kProfile = combatProfile(kUnit);
    kProfile.reach = trainedReach(kUnit, kProfile.reach);
    return kProfile;
}

const LandCombatProfile* getLandCombatProfile(UnitTypes eUnit)
{
	const LandCombatProfile* pProfile = findLandCombatProfile(eUnit);
	if (pProfile == NULL) return NULL;
	const CvUnitInfo& kUnit = GC.getUnitInfo(eUnit);
	return kUnit.getDomainType() == DOMAIN_LAND && !kUnit.isHiddenNationality() && !kUnit.isSuicide() ? pProfile : NULL;
}

bool isLandBattleWidthTech(TechTypes eTech)
{
	if (eTech == NO_TECH) return false;
	for (size_t i = 0; i < sizeof(aWidthTechs) / sizeof(aWidthTechs[0]); ++i)
		if (eTech == GC.getInfoTypeForString(aWidthTechs[i])) return true;
	return false;
}

bool CvGame::isInLandBattle(const CvUnit& kUnit) const
{
	return !m_landBattlePlotsByUnit.empty() &&
		m_landBattlePlotsByUnit.find(unitKey(kUnit.getIDInfo())) != m_landBattlePlotsByUnit.end();
}

bool CvGame::isLandBattlePlot(const CvPlot& kPlot) const
{
	return m_landBattles.find(plotIndex(kPlot)) != m_landBattles.end();
}

void CvGame::registerLandBattleFormations()
{
	firstBattleFormation = GC.getNumUnitFormationInfos();
	std::vector<EntityEventTypes> aEvents;
	for (int iEvent = 0; iEvent < GC.getNumEntityEventInfos(); ++iEvent)
		aEvents.push_back((EntityEventTypes)iEvent);
	for (int iRow = 0; iRow < DISPLAY_ROWS; ++iRow)
		for (int iSlot = 0; iSlot < DISPLAY_SLOTS; ++iSlot)
			GC.getUnitFormationInfo().push_back(new BattleFormationInfo(iRow, iSlot, aEvents));
}

void CvGame::registerLandBattleAnimationMissions()
{
	std::vector<CvMissionInfo*>& aMissions = GC.getMissionInfo();
	FAssert(aMissions.size() == MISSION_LAND_BATTLE_MELEE);
	// Stock strike paths loop their fortified pose until stock combat ends.
	aMissions.push_back(new BattleAnimationMissionInfo("MISSION_LAND_BATTLE_MELEE", "ANIMCAT_MELEE_STRIKE"));
	aMissions.push_back(new BattleAnimationMissionInfo("MISSION_LAND_BATTLE_RANGED", "ANIMCAT_RANGED_STRIKE"));
	aMissions.push_back(new BattleAnimationMissionInfo("MISSION_LAND_BATTLE_FORTIFIED_MELEE", "ANIMCAT_MELEE_FORTIFIED", true));
	aMissions.push_back(new BattleAnimationMissionInfo("MISSION_LAND_BATTLE_FORTIFIED_RANGED", "ANIMCAT_RANGED_FORTIFIED", true));
	// Alternate path IDs so successive uses of the same clip are distinct renderer events.
	aMissions.push_back(new BattleAnimationMissionInfo("MISSION_LAND_BATTLE_MELEE_REPEAT", "ANIMCAT_MELEE_STRIKE"));
	aMissions.push_back(new BattleAnimationMissionInfo("MISSION_LAND_BATTLE_RANGED_REPEAT", "ANIMCAT_RANGED_STRIKE"));
}

const LandBattleModel* CvGame::getLandBattleModel(const CvUnit& kUnit) const
{
	if (m_landBattleModels.empty()) return NULL;
	const std::map<UnitKey, LandBattleModel>::const_iterator it = m_landBattleModels.find(unitKey(kUnit.getIDInfo()));
	return it == m_landBattleModels.end() ? NULL : &it->second;
}

bool CvGame::getLandBattleUnitAnchor(const CvUnit& kUnit, int iPlot, NiPoint3& kAnchor) const
{
	const LandBattleModel* pModel = getLandBattleModel(kUnit);
	if (pModel == NULL || pModel->drawPlot != iPlot || pModel->formation < firstBattleFormation) return false;
	const CvPlot* pPlot = GC.getMapINLINE().plotByIndexINLINE(iPlot);
	if (pPlot == NULL || !pPlot->isVisible(getActiveTeam(), false) || kUnit.isInvisible(getActiveTeam(), false)) return false;
	const int iFormation = pModel->formation - firstBattleFormation;
	const int iRow = iFormation / DISPLAY_SLOTS;
	if (iRow >= DISPLAY_ROWS) return false;
	kAnchor = pPlot->getPoint();
	if (pModel->facing != NO_DIRECTION)
	{
		const int dx = GC.getPlotDirectionX()[pModel->facing];
		const int dy = GC.getPlotDirectionY()[pModel->facing];
		const float fAcross = (iFormation % DISPLAY_SLOTS - CENTER_SLOT) * BATTLE_FORMATION_SLOT_SPACING;
		const float fDepth = afBattleRowDepth[iRow];
		// Formation entries are relative to the tile radius. Terrain sample spacing
		// measures the heightmap cells within the tile.
		const float fRadius = GC.getPLOT_SIZE() * 0.5f;
		const float fDirectionScale = dx != 0 && dy != 0 ? 0.70710678f : 1.0f;
		kAnchor.x += fRadius * fDirectionScale * (fAcross * dy - fDepth * dx);
		kAnchor.y -= fRadius * fDirectionScale * (fAcross * dx + fDepth * dy);
		kAnchor.z = gDLL->getEngineIFace()->GetHeightmapZ(kAnchor);
	}
	return true;
}

void CvGame::getLandBattleUnitBars(int iPlot, std::vector<LandBattleUnitBar>& aBars) const
{
	const std::map<int, LandBattle>::const_iterator itBattle = m_landBattles.find(iPlot);
	if (itBattle == m_landBattles.end()) return;

	const LandBattlePhase* pFrame = NULL;
	if (m_landBattlePendingResult.plot == iPlot)
	{
		if (m_landBattlePresentationFrame.plot == iPlot)
			pFrame = &m_landBattlePresentationFrame;
		else if (!m_landBattlePlayback.empty() && m_landBattlePlayback.front().plot == iPlot)
			pFrame = &m_landBattlePlayback.front();
	}
	for (int iSide = 0; iSide < 2; ++iSide)
	{
		const LandBattleSide& kSide = itBattle->second.sides[iSide];
		for (size_t i = 0; i < kSide.units.size(); ++i)
		{
			const IDInfo& kID = kSide.units[i].unit;
			const CvUnit* pUnit = ::getUnit(kID);
			if (pUnit == NULL || pUnit->getEntity() == NULL) continue;
			const LandBattleModel* pModel = getLandBattleModel(*pUnit);
			if (pModel == NULL || !pModel->atBattlePlot || pModel->arrivalStart != 0) continue;
			NiPoint3 kGround;
			if (!getLandBattleUnitAnchor(*pUnit, iPlot, kGround)) continue;
			int iHitPoints = pUnit->currHitPoints();
			if (pFrame != NULL)
			{
				const std::map<UnitKey, int>::const_iterator it = pFrame->hitPoints.find(unitKey(kID));
				if (it != pFrame->hitPoints.end()) iHitPoints = it->second;
			}
			const bool bTall = isCavalry(*pUnit) || combatProfile(*pUnit).weapon == SIEGE_WEAPON;
			const float fHeight = GC.getPLOT_SIZE() * (bTall ? 0.33f : 0.25f) * pModel->scalePercent / 100.0f;
			const LandBattleUnitBar kBar = { kID, kGround, fHeight, 100 * iHitPoints / std::max(1, pUnit->maxHitPoints()) };
			aBars.push_back(kBar);
		}
	}
}

void CvGame::updateLandBattleModels()
{
	if (!GC.IsGraphicsInitialized() || firstBattleFormation < 0) return;

	std::map<UnitKey, LandBattleModel> aModels;
	for (std::map<int, LandBattle>::const_iterator it = m_landBattles.begin(); it != m_landBattles.end(); ++it)
	{
		const int iBattlePlot = it->first;
		const LandBattle& kBattle = it->second;
		const CvPlot* pTarget = GC.getMapINLINE().plotByIndexINLINE(iBattlePlot);
		Units aUnits[2];
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			const LandBattleSide& kSide = kBattle.sides[iSide];
			for (size_t i = 0; i < kSide.units.size(); ++i)
			{
				const IDInfo& kID = kSide.units[i].unit;
				const UnitKey kKey = unitKey(kID);
				const std::map<UnitKey, int>::const_iterator itUnit = m_landBattlePlotsByUnit.find(kKey);
				if (itUnit == m_landBattlePlotsByUnit.end() || itUnit->second != iBattlePlot) continue;
				CvUnit* pUnit = ::getUnit(kID);
				if (combatant(pUnit) && kSide.units[i].morale > 0 && pUnit->getTeam() == kSide.team &&
					stepDistance(pUnit->getX_INLINE(), pUnit->getY_INLINE(), pTarget->getX_INLINE(), pTarget->getY_INLINE()) == (iSide == ATTACK ? 1 : 0))
					aUnits[iSide].push_back(pUnit);
			}
		}

		const BattleFrontage kWidth(*pTarget, kBattle.sides[ATTACK].team, kBattle.sides[DEFENSE].team);
		Formation aFormations[2] = {
			Formation(aUnits[ATTACK], kWidth.grid, kWidth.attack, *pTarget, &kBattle.sides[ATTACK]),
			Formation(aUnits[DEFENSE], kWidth.grid, kWidth.defense, *pTarget, &kBattle.sides[DEFENSE])
		};
		deployAgainst(aFormations[ATTACK], aFormations[DEFENSE]);
		appendBattleFormationModels(aFormations[ATTACK], aFormations[DEFENSE], *pTarget, kBattle.facing, aModels);
	}

	applyLandBattleModels(aModels);
}

void CvGame::applyLandBattleModels(std::map<UnitKey, LandBattleModel>& aModels, int iOpeningPlot)
{
	std::set<UnitKey> aChanged;
	for (std::map<UnitKey, LandBattleModel>::iterator it = aModels.begin(); it != aModels.end(); ++it)
	{
		const std::map<UnitKey, LandBattleModel>::const_iterator itOld = m_landBattleModels.find(it->first);
		if (itOld != m_landBattleModels.end() && itOld->second.drawPlot == it->second.drawPlot)
		{
			it->second.arrivalStart = itOld->second.arrivalStart;
			it->second.atBattlePlot = itOld->second.atBattlePlot;
			it->second.arrivalPlayed = itOld->second.arrivalPlayed;
			it->second.alternateStrike = itOld->second.alternateStrike;
#if ARFC_ENABLE_REPORTING
			it->second.formationReads = itOld->second.formationReads;
			it->second.facingReads = itOld->second.facingReads;
#endif
		}
		if (itOld == m_landBattleModels.end() || itOld->second.formation != it->second.formation ||
			itOld->second.scalePercent != it->second.scalePercent || itOld->second.facing != it->second.facing ||
			itOld->second.drawPlot != it->second.drawPlot || (iOpeningPlot >= 0 && it->second.drawPlot == iOpeningPlot))
			aChanged.insert(it->first);
	}
	for (std::map<UnitKey, LandBattleModel>::const_iterator it = m_landBattleModels.begin(); it != m_landBattleModels.end(); ++it)
		if (aModels.find(it->first) == aModels.end()) aChanged.insert(it->first);

	// Do not replace an entity while the stock combat animation owns it.
	for (std::set<UnitKey>::const_iterator it = aChanged.begin(); it != aChanged.end(); ++it)
	{
		const CvUnit* pUnit = GET_PLAYER((PlayerTypes)it->first).getUnit(it->second);
		if (pUnit != NULL && pUnit->isFighting())
		{
#if ARFC_ENABLE_REPORTING
			if (traceBattleFor(pUnit->getTeam()))
				traceBattle("apply_deferred opening_plot=%d fighting_unit=%d:%d", iOpeningPlot, it->first, it->second);
#endif
			return;
		}
	}
	m_landBattleModels.swap(aModels);
	m_bLandBattleModelsDirty = false;

	std::set<int> aAffectedPlots;
	const unsigned int uiNow = timeGetTime();
	for (std::set<UnitKey>::const_iterator it = aChanged.begin(); it != aChanged.end(); ++it)
	{
		CvUnit* pUnit = GET_PLAYER((PlayerTypes)it->first).getUnit(it->second);
		if (pUnit == NULL || (!combatant(pUnit) && !pUnit->isDelayedDeath()) || pUnit->plot() == NULL || pUnit->getEntity() == NULL || pUnit->getGroup() == NULL)
			continue;
		aAffectedPlots.insert(plotIndex(*pUnit->plot()));
		const std::map<UnitKey, LandBattleModel>::iterator itNew = m_landBattleModels.find(*it);
		LandBattleModel* pModel = itNew == m_landBattleModels.end() ? NULL : &itNew->second;
		const std::map<UnitKey, LandBattleModel>::const_iterator itOld = aModels.find(*it);
		CvPlot* pDrawPlot = pModel != NULL && pModel->drawPlot >= 0 ?
			GC.getMapINLINE().plotByIndexINLINE(pModel->drawPlot) : NULL;
		if ((pModel == NULL) != (itOld == aModels.end()))
			pUnit->plot()->setFlagDirty(true);
		if (pDrawPlot != NULL) pDrawPlot->setFlagDirty(true);
		const bool bVisibleBattle = pDrawPlot != NULL &&
			canSeeBattleArrival(*pUnit, *pUnit->plot(), *pDrawPlot, getActiveTeam());
		const bool bNewDeployment = pModel != NULL && (itOld == aModels.end() ||
			itOld->second.formation < 0 || itOld->second.drawPlot != pModel->drawPlot);
		if (pModel != NULL && bVisibleBattle && !isObserverAutoPlay() && pModel->formation >= 0 &&
			!pModel->arrivalPlayed && pModel->arrivalStart == 0 &&
			(pModel->drawPlot == iOpeningPlot || (bNewDeployment && m_landBattlePendingResult.plot < 0)))
		{
			// Schedule before entity setup so new reinforcements stay hidden while
			// the executable finishes rebuilding the stack's presentation.
			const int iFormation = pModel->formation - firstBattleFormation;
			const int iRow = iFormation / DISPLAY_SLOTS;
			const int iSlot = iFormation % DISPLAY_SLOTS;
			pModel->arrivalStart = uiNow + 100 + 205 * iRow + 3 * iSlot;
		}
#if ARFC_ENABLE_REPORTING
		const bool bTrace = traceBattleFor(getActiveTeam()) && pUnit->plot()->isVisible(getActiveTeam(), false);
		if (bTrace && pModel != NULL)
			traceBattleModel(pModel->formation < 0 ? "reserve" : "apply_slot_before_entity_update", *pUnit, *pModel);
#endif
		if (pModel != NULL && pModel->formation < 0)
			pUnit->setVisible(false);
		else if (pModel == NULL || itOld == aModels.end() || itOld->second.formation < 0 ||
			itOld->second.scalePercent != pModel->scalePercent)
			pUnit->reloadEntity(bVisibleBattle ? pDrawPlot : NULL);
		else if (pModel->drawPlot != iOpeningPlot || itOld->second.formation != pModel->formation ||
			itOld->second.facing != pModel->facing)
		{
			if (bVisibleBattle) pUnit->notifyLandBattleEntity(*pDrawPlot, NO_MISSION);
			else pUnit->NotifyEntity(NO_MISSION);
		}
		if (pModel != NULL && pModel->formation >= 0)
		{
			if (pModel->arrivalStart != 0)
				pUnit->setVisible(false);
			else if (pModel->drawPlot == iOpeningPlot || bNewDeployment || itOld->second.formation != pModel->formation ||
				itOld->second.facing != pModel->facing || itOld->second.scalePercent != pModel->scalePercent)
			{
				stageLandBattleModel(*pUnit, *pModel, getActiveTeam(), true);
				if (bVisibleBattle) pUnit->fortifyLandBattleEntity(*pDrawPlot);
			}
#if ARFC_ENABLE_REPORTING
			if (bTrace) traceBattleModel("apply_slot_complete", *pUnit, *pModel);
#endif
		}
		if ((pModel == NULL) != (itOld == aModels.end()))
			pUnit->setInfoBarDirty(true);
	}
	for (std::set<int>::const_iterator p = aAffectedPlots.begin(); p != aAffectedPlots.end(); ++p)
		GC.getMapINLINE().plotByIndexINLINE(*p)->updateCenterUnit();
}

void CvGame::updateLandBattleArrivals()
{
	if (m_landBattleModels.empty() || !GC.IsGraphicsInitialized()) return;
	const unsigned int uiNow = timeGetTime();
	const TeamTypes eViewer = getActiveTeam();
	std::set<int> aRevealedPlots;
	std::set<int> aPendingPlots;
	for (std::map<UnitKey, LandBattleModel>::iterator it = m_landBattleModels.begin(); it != m_landBattleModels.end(); ++it)
	{
		LandBattleModel& kModel = it->second;
		if (kModel.arrivalStart == 0) continue;
		if ((int)(uiNow - kModel.arrivalStart) < 0)
		{
			aPendingPlots.insert(kModel.drawPlot);
			continue;
		}
		CvUnit* pUnit = GET_PLAYER((PlayerTypes)it->first.first).getUnit(it->first.second);
		if (pUnit != NULL && pUnit->isFighting())
		{
			aPendingPlots.insert(kModel.drawPlot);
			continue;
		}
		kModel.arrivalStart = 0;
		aRevealedPlots.insert(kModel.drawPlot);
		if (pUnit == NULL || pUnit->getEntity() == NULL || pUnit->getGroup() == NULL) continue;
		stageLandBattleModel(*pUnit, kModel, eViewer, true);
		kModel.arrivalPlayed = kModel.atBattlePlot;
		if (kModel.atBattlePlot)
			pUnit->fortifyLandBattleEntity(*GC.getMapINLINE().plotByIndexINLINE(kModel.drawPlot));
#if ARFC_ENABLE_REPORTING
		if (traceBattleFor(eViewer))
			traceBattleModel(kModel.atBattlePlot ? "reveal" : "reveal_blocked", *pUnit, kModel);
#endif
	}
	if (aRevealedPlots.empty()) return;

	// Revealing a unit can make the executable reposition nearby members of
	// the stack. Apply every slot together once the entrance is complete.
	for (std::map<UnitKey, LandBattleModel>::iterator it = m_landBattleModels.begin(); it != m_landBattleModels.end(); ++it)
	{
		LandBattleModel& kModel = it->second;
		if (aRevealedPlots.count(kModel.drawPlot) == 0 || aPendingPlots.count(kModel.drawPlot) != 0) continue;
		CvUnit* pUnit = GET_PLAYER((PlayerTypes)it->first.first).getUnit(it->first.second);
		if (pUnit == NULL) continue;
		stageLandBattleModel(*pUnit, kModel, eViewer, true, false);
#if ARFC_ENABLE_REPORTING
		if (traceBattleFor(eViewer) && kModel.atBattlePlot)
			traceBattleModel("entrance_formation_final", *pUnit, kModel);
#endif
	}
}

void CvGame::updateLandBattleEffects()
{
	if (!GC.IsGraphicsInitialized() || isObserverAutoPlay() || m_landBattleModels.empty()) return;
	const unsigned int uiNow = timeGetTime();
	const unsigned int uiInterval = 800;
	if (uiNow - m_uiLastLandBattleEffect < uiInterval) return;
	m_uiLastLandBattleEffect = uiNow;

	CvDLLEngineIFaceBase& kEngine = *gDLL->getEngineIFace();
	const CvPlot* pCamera = gDLL->getInterfaceIFace()->getLookAtPlot();
	const TeamTypes eViewer = getActiveTeam();
	if (pCamera == NULL || eViewer == NO_TEAM || kEngine.isGlobeviewUp()) return;
	const int iEffect = GC.getInfoTypeForString("EFFECT_HORSEHOOFDUST");
	for (std::map<int, LandBattle>::const_iterator it = m_landBattles.begin(); it != m_landBattles.end(); ++it)
	{
		const CvPlot& kTarget = *GC.getMapINLINE().plotByIndexINLINE(it->first);
		if (stepDistance(pCamera->getX_INLINE(), pCamera->getY_INLINE(), kTarget.getX_INLINE(), kTarget.getY_INLINE()) > 6)
			continue;

		const LandBattle& kBattle = it->second;
		if (!GET_TEAM(kBattle.sides[ATTACK].team).isAtWar(kBattle.sides[DEFENSE].team)) continue;
		DirectionTypes eFacing = NO_DIRECTION;
		int iLeftSlot = DISPLAY_SLOTS;
		int iRightSlot = -1;
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			const LandBattleSide& kSide = kBattle.sides[iSide];
			const int iMirror = iSide == ATTACK ? 1 : -1;
			for (size_t i = 0; i < kSide.units.size(); ++i)
			{
				CvUnit* pUnit = ::getUnit(kSide.units[i].unit);
				if (!combatant(pUnit)) continue;
				const std::map<UnitKey, LandBattleModel>::iterator itModel = m_landBattleModels.find(unitKey(pUnit->getIDInfo()));
				if (itModel == m_landBattleModels.end() || itModel->second.drawPlot != it->first) continue;
				LandBattleModel* pModel = &itModel->second;
				if (pModel->arrivalStart == 0 && m_landBattlePendingResult.plot != it->first)
					stageLandBattleModel(*pUnit, *pModel, eViewer);
				const int iSlot = pModel->formation - firstBattleFormation;
				const CvPlot* pOrigin = pUnit->plot();
				if (iSlot < 0 || iSlot >= DISPLAY_SLOTS || pOrigin == NULL ||
					!pOrigin->isVisible(eViewer, false) || pUnit->isInvisible(eViewer, false))
					continue;
				if (iSide == ATTACK) eFacing = pModel->facing;
				const int iAlignedSlot = CENTER_SLOT + iMirror * (iSlot - CENTER_SLOT);
				iLeftSlot = std::min(iLeftSlot, iAlignedSlot);
				iRightSlot = std::max(iRightSlot, iAlignedSlot);
			}
		}

		if (eFacing == NO_DIRECTION || iEffect < 0 || !kTarget.isVisible(eViewer, false)) continue;
		const int iDX = GC.getPlotDirectionX()[eFacing];
		const int iDY = GC.getPlotDirectionY()[eFacing];
		const float fSlotSpacing = iDX != 0 && iDY != 0 ? 0.0085f : 0.012f;
		const int iSpan = iRightSlot - iLeftSlot;
		const int iPuffs = std::min(5, 1 + (iSpan + 11) / 12);
		for (int i = 0; i < iPuffs; ++i)
		{
			const float fSlot = iPuffs == 1 ? (iLeftSlot + iRightSlot) * 0.5f :
				iLeftSlot + (float)(i * iSpan) / (iPuffs - 1);
			const float fAlongLine = (fSlot - CENTER_SLOT) * fSlotSpacing;
			NiPoint3 kPoint(kTarget.getPointX() + kEngine.GetPointXSpacing() * fAlongLine * iDY,
				kTarget.getPointY() - kEngine.GetPointYSpacing() * fAlongLine * iDX, 0.0f);
			kPoint.z = kEngine.GetHeightmapZ(kPoint);
			kEngine.TriggerEffect(iEffect, kPoint);
		}
	}
}

bool CvGame::canEnterLandBattle(const CvPlot& kPlot, TeamTypes eTeam, bool bAttack) const
{
	if (m_landBattles.empty()) return true;
	std::map<int, LandBattle>::const_iterator it = m_landBattles.find(plotIndex(kPlot));
	return it == m_landBattles.end() || it->second.sides[DEFENSE].team == eTeam ||
		(bAttack && it->second.sides[ATTACK].team == eTeam);
}

void CvGame::removeLandBattleUnit(const CvUnit& kUnit)
{
	if (m_landBattlePlotsByUnit.empty()) return;
	std::map<UnitKey, int>::iterator it = m_landBattlePlotsByUnit.find(unitKey(kUnit.getIDInfo()));
	if (it == m_landBattlePlotsByUnit.end()) return;
	if (kUnit.plot() != NULL) kUnit.plot()->setFlagDirty(true);
	CvPlot* pBattle = GC.getMapINLINE().plotByIndexINLINE(it->second);
	if (pBattle != NULL) pBattle->setFlagDirty(true);
	m_landBattlePlotsByUnit.erase(it);
	m_bLandBattleModelsDirty = true;
}

void CvGame::addLandBattleUnit(LandBattleSide& kSide, const CvUnit& kUnit, int iPlot, bool bFortifiedArcher)
{
	const IDInfo kID = kUnit.getIDInfo();
	std::map<UnitKey, int>::iterator it = m_landBattlePlotsByUnit.find(unitKey(kID));
	if (it == m_landBattlePlotsByUnit.end() || it->second != iPlot)
	{
		m_landBattlePlotsByUnit[unitKey(kID)] = iPlot;
		m_bLandBattleModelsDirty = true;
		if (kUnit.plot() != NULL) kUnit.plot()->setFlagDirty(true);
		GC.getMapINLINE().plotByIndexINLINE(iPlot)->setFlagDirty(true);
	}
	for (size_t i = 0; i < kSide.units.size(); ++i)
		if (unitKey(kSide.units[i].unit) == unitKey(kID)) return;

	const int iMorale = entryMorale(kUnit);
	LandBattleUnit kMember = { kID, false, -1, bFortifiedArcher,
		kUnit.getFortifyTurns() >= 5 ? 2 : (kUnit.getFortifyTurns() >= 3 ? 1 : 0),
		iMorale, iMorale, false };
	kSide.units.push_back(kMember);
}

#if ARFC_ENABLE_REPORTING
namespace
{
	void reportBattleCommit(const CvPlot& kPlot, const LandBattle& kBattle, const Units& aUnits,
		PlayerTypes eOwner, bool bDefense, bool bOpening)
	{
		std::vector<int> aComposition;
		for (Units::const_iterator it = aUnits.begin(); it != aUnits.end(); ++it)
		{
			aComposition.push_back((*it)->getUnitType());
			aComposition.push_back(rowRole(**it));
		}
		CyArgsList kArgs;
		kArgs.add((int)eOwner);
		kArgs.add(kPlot.getX_INLINE());
		kArgs.add(kPlot.getY_INLINE());
		kArgs.add(kBattle.rounds);
		kArgs.add(bDefense);
		kArgs.add(bOpening);
		kArgs.add((int)kBattle.sides[ATTACK].team);
		kArgs.add((int)kBattle.sides[DEFENSE].team);
		kArgs.add((int)kBattle.sides[ATTACK].units.size());
		kArgs.add((int)kBattle.sides[DEFENSE].units.size());
		kArgs.add(&aComposition[0], (int)aComposition.size());
		gDLL->getPythonIFace()->callFunction("CvEventInterface", "recordBattleCommit", kArgs.makeFunctionArgs());
	}
}
#endif

bool CvGame::engageLandBattle(CvSelectionGroup& kGroup, CvPlot& kPlot, const CvUnit* pDefender)
{
	if (kGroup.getDomainType() != DOMAIN_LAND || kPlot.isWater() || kGroup.plot()->isWater()) return false;
	const int iPlot = plotIndex(kPlot);
	std::map<int, LandBattle>::iterator itBattle = m_landBattles.find(iPlot);
	const TeamTypes eTeam = GET_PLAYER(kGroup.getOwnerINLINE()).getTeam();
	if (itBattle != m_landBattles.end() && eTeam == itBattle->second.sides[DEFENSE].team)
		return false; // Defending reinforcements enter the tile normally.
	if (itBattle == m_landBattles.end() && (!combatant(pDefender) || !GET_TEAM(eTeam).isAtWar(pDefender->getTeam())))
		return false;
	if (itBattle != m_landBattles.end() && eTeam != itBattle->second.sides[ATTACK].team)
		return true;
	if (kPlot.isFighting() || kGroup.plot()->isFighting()) return itBattle != m_landBattles.end();

	Units aAttackers;
	for (CLLNode<IDInfo>* pNode = kGroup.headUnitNode(); pNode != NULL; pNode = kGroup.nextUnitNode(pNode))
	{
		CvUnit* pUnit = ::getUnit(pNode->m_data);
		if (combatant(pUnit) && pUnit->canMove() && pUnit->canAttackAgain() && pUnit->canMoveInto(&kPlot, true))
			aAttackers.push_back(pUnit);
	}
	if (aAttackers.empty()) return itBattle != m_landBattles.end();

#if ARFC_ENABLE_REPORTING
	const bool bOpening = itBattle == m_landBattles.end();
#endif
	if (itBattle == m_landBattles.end())
	{
		LandBattle kBattle;
		kBattle.width = BattleFrontage(kPlot, eTeam, pDefender->getTeam()).grid;
		kBattle.rounds = 0;
		kBattle.facing = estimateDirection(kGroup.plot(), &kPlot);
		if (kBattle.facing == NO_DIRECTION) kBattle.facing = DIRECTION_EAST;
		kBattle.sides[ATTACK].team = eTeam;
		kBattle.sides[DEFENSE].team = pDefender->getTeam();
		kBattle.quietRounds = 0;
		for (int i = 0; i < 2; ++i)
			for (int j = 0; j < 2; ++j)
				kBattle.recentLosses[i][j] = 0;
		itBattle = m_landBattles.insert(std::make_pair(iPlot, kBattle)).first;
		CvCity* pWorkingCity = kPlot.getWorkingCity();
		if (pWorkingCity != NULL)
		{
			const int iCityPlot = pWorkingCity->getCityPlotIndex(&kPlot);
			if (iCityPlot >= 0) pWorkingCity->verifyWorkingPlot(iCityPlot);
		}
		CvCity* pBattleCity = kPlot.getPlotCity();
		if (pBattleCity != NULL)
		{
			pBattleCity->updateCommerce();
			pBattleCity->setInfoDirty(true);
		}
		for (CLLNode<IDInfo>* pNode = kPlot.headUnitNode(); pNode != NULL; pNode = kPlot.nextUnitNode(pNode))
		{
			CvUnit* pUnit = ::getUnit(pNode->m_data);
			if (combatant(pUnit) && pUnit->getTeam() == pDefender->getTeam() && !pUnit->isInvisible(eTeam, false))
				addLandBattleUnit(itBattle->second.sides[DEFENSE], *pUnit, iPlot,
					isFootArcher(*pUnit) && pUnit->isFortifyable() && pUnit->getFortifyTurns() > 0);
		}
		battleMessage(kGroup.getOwnerINLINE(), "TXT_KEY_LAND_BATTLE_STARTED", kPlot);
		battleMessage(pDefender->getOwnerINLINE(), "TXT_KEY_LAND_BATTLE_STARTED", kPlot);
	}

	LandBattle& kBattle = itBattle->second;
	LandBattleSide& kSide = kBattle.sides[ATTACK];
	for (size_t i = 0; i < aAttackers.size(); ++i)
	{
		addLandBattleUnit(kSide, *aAttackers[i], iPlot);
		aAttackers[i]->finishMoves();
	}
#if ARFC_ENABLE_REPORTING
	if (isObserverAutoPlay() && !g_observerPerformance)
		reportBattleCommit(kPlot, kBattle, aAttackers, kGroup.getOwnerINLINE(), false, bOpening);
	if (traceBattleFor(kBattle.sides[ATTACK].team, kBattle.sides[DEFENSE].team))
		traceBattle("engage battle=%d (%d,%d) attacker_origin=(%d,%d) joined=%u roster=%u/%u round=%d",
			iPlot, kPlot.getX_INLINE(), kPlot.getY_INLINE(), kGroup.plot()->getX_INLINE(), kGroup.plot()->getY_INLINE(),
			(unsigned)aAttackers.size(), (unsigned)kBattle.sides[ATTACK].units.size(),
			(unsigned)kBattle.sides[DEFENSE].units.size(), kBattle.rounds);
#endif

	return true;
}

void CvGame::joinLandBattleDefense(CvUnit& kUnit)
{
	if (m_landBattles.empty() || !combatant(&kUnit)) return;
	const int iPlot = plotIndex(*kUnit.plot());
	std::map<int, LandBattle>::iterator it = m_landBattles.find(iPlot);
	if (it == m_landBattles.end()) return;
	LandBattle& kBattle = it->second;
	LandBattleSide& kSide = kBattle.sides[DEFENSE];
	if (kSide.team != kUnit.getTeam() || kUnit.isInvisible(kBattle.sides[ATTACK].team, false)) return;
#if ARFC_ENABLE_REPORTING
	const size_t iBefore = kSide.units.size();
#endif
	addLandBattleUnit(kSide, kUnit, iPlot);
#if ARFC_ENABLE_REPORTING
	if (isObserverAutoPlay() && !g_observerPerformance && kSide.units.size() > iBefore)
		reportBattleCommit(*kUnit.plot(), kBattle, Units(1, &kUnit), kUnit.getOwnerINLINE(), true, false);
#endif
}

int CvGame::landBattleEstimate(const CvSelectionGroup& kGroup, const CvPlot& kPlot, bool bPotentialEnemy, bool bCheckMoves) const
{
	if (kGroup.getDomainType() != DOMAIN_LAND || kGroup.plot() == NULL || kGroup.plot()->isWater() || kPlot.isWater())
		return -1;
	const PlayerTypes eOwner = kGroup.getOwnerINLINE() == NO_PLAYER ? kGroup.getHeadOwner() : kGroup.getOwnerINLINE();
	if (eOwner == NO_PLAYER) return -1;
	const TeamTypes eTeam = GET_PLAYER(eOwner).getTeam();
	if (!kPlot.isVisible(eTeam, false)) return -1;
	Units aAttackers, aDefenders;
	for (CLLNode<IDInfo>* pNode = kGroup.headUnitNode(); pNode != NULL; pNode = kGroup.nextUnitNode(pNode))
	{
		CvUnit* pUnit = ::getUnit(pNode->m_data);
		if (combatant(pUnit) && pUnit->canAttack() &&
			(!bCheckMoves || (pUnit->canMove() && pUnit->canMoveInto(&kPlot, true, bPotentialEnemy))))
			aAttackers.push_back(pUnit);
	}
	if (aAttackers.empty()) return -1;

	const int iPlot = plotIndex(kPlot);
	std::map<int, LandBattle>::const_iterator it = m_landBattles.find(iPlot);
	const LandBattle* pBattle = it == m_landBattles.end() ? NULL : &it->second;
	if (pBattle != NULL && pBattle->sides[ATTACK].team != eTeam) return -1;
	for (CLLNode<IDInfo>* pNode = kPlot.headUnitNode(); pNode != NULL; pNode = kPlot.nextUnitNode(pNode))
	{
		CvUnit* pUnit = ::getUnit(pNode->m_data);
		if (!combatant(pUnit) || pUnit->isInvisible(eTeam, false)) continue;
		if ((pBattle != NULL && pBattle->sides[DEFENSE].team == pUnit->getTeam()) ||
			(pBattle == NULL && (pUnit->isEnemy(eTeam, &kPlot) ||
			(bPotentialEnemy && ::isPotentialEnemy(eTeam, pUnit->getTeam())))))
			aDefenders.push_back(pUnit);
	}
	if (aDefenders.empty()) return -1;
	if (pBattle != NULL)
	{
		const LandBattleSide& kSide = pBattle->sides[ATTACK];
		for (size_t i = 0; i < kSide.units.size(); ++i)
		{
			const IDInfo& kID = kSide.units[i].unit;
			std::map<UnitKey, int>::const_iterator itUnit = m_landBattlePlotsByUnit.find(unitKey(kID));
			CvUnit* pUnit = ::getUnit(kID);
			if (itUnit != m_landBattlePlotsByUnit.end() && itUnit->second == iPlot && combatant(pUnit) &&
				std::find(aAttackers.begin(), aAttackers.end(), pUnit) == aAttackers.end())
				aAttackers.push_back(pUnit);
		}
	}

	const BattleFrontage kWidth(kPlot, eTeam, pBattle != NULL ? pBattle->sides[DEFENSE].team : aDefenders.front()->getTeam());
	LandBattleSide kInitialDefense;
	if (pBattle == NULL)
	{
		for (size_t i = 0; i < aDefenders.size(); ++i)
		{
			const CvUnit& kUnit = *aDefenders[i];
			if (isFootArcher(kUnit) && kUnit.isFortifyable() && kUnit.getFortifyTurns() > 0)
			{
				const int iMorale = entryMorale(kUnit);
				const LandBattleUnit kMember = { kUnit.getIDInfo(), false, -1, true,
					kUnit.getFortifyTurns() >= 5 ? 2 : (kUnit.getFortifyTurns() >= 3 ? 1 : 0), iMorale, iMorale, false };
				kInitialDefense.units.push_back(kMember);
			}
		}
	}
	Formation kAttack(aAttackers, kWidth.grid, kWidth.attack, kPlot, pBattle == NULL ? NULL : &pBattle->sides[ATTACK]);
	Formation kDefense(aDefenders, kWidth.grid, kWidth.defense, kPlot, pBattle == NULL ? &kInitialDefense : &pBattle->sides[DEFENSE]);
	deployAgainst(kAttack, kDefense);
	int iAttackPower, iDefensePower;
	battleStrengthSplit(battleSlots(kAttack), aAttackers, pBattle == NULL ? NULL : &pBattle->sides[ATTACK], iAttackPower);
	battleStrengthSplit(battleSlots(kDefense), aDefenders, pBattle == NULL ? NULL : &pBattle->sides[DEFENSE], iDefensePower);
	return (int)((__int64)100 * iAttackPower / std::max(1, iDefensePower));
}

const CvPlot* CvGame::getLandBattlePlot(const CvUnit& kUnit) const
{
	const std::map<UnitKey, int>::const_iterator it = m_landBattlePlotsByUnit.find(unitKey(kUnit.getIDInfo()));
	return it == m_landBattlePlotsByUnit.end() ? NULL : GC.getMapINLINE().plotByIndexINLINE(it->second);
}

void CvGame::getVisibleLandBattlePlots(std::vector<const CvPlot*>& kPlots) const
{
	const TeamTypes eViewer = getActiveTeam();
	if (eViewer == NO_TEAM) return;
	for (std::map<int, LandBattle>::const_iterator it = m_landBattles.begin(); it != m_landBattles.end(); ++it)
	{
		const CvPlot* pPlot = GC.getMapINLINE().plotByIndexINLINE(it->first);
		if (pPlot != NULL && pPlot->isVisible(eViewer, false)) kPlots.push_back(pPlot);
	}
}

bool CvGame::getLandBattleBanners(const CvPlot& kPlot, PlayerTypes aeOwners[2], NiPoint3 akAnchors[2]) const
{
	if (m_landBattles.empty()) return false;
	const int iPlot = plotIndex(kPlot);
	const std::map<int, LandBattle>::const_iterator itBattle = m_landBattles.find(iPlot);
	const TeamTypes eViewer = getActiveTeam();
	if (itBattle == m_landBattles.end() || eViewer == NO_TEAM || !kPlot.isVisible(eViewer, false)) return false;

	for (int iSide = 0; iSide < 2; ++iSide)
	{
		aeOwners[iSide] = NO_PLAYER;
		const LandBattleSide& kSide = itBattle->second.sides[iSide];
		for (size_t i = 0; i < kSide.units.size(); ++i)
		{
			const CvUnit* pUnit = ::getUnit(kSide.units[i].unit);
			if (pUnit == NULL || getLandBattlePlot(*pUnit) != &kPlot || pUnit->plot() == NULL ||
				!pUnit->plot()->isVisible(eViewer, false) || pUnit->isInvisible(eViewer, false)) continue;
			aeOwners[iSide] = pUnit->getVisualOwner();
			if (aeOwners[iSide] != NO_PLAYER) break;
		}
	}
	if (aeOwners[ATTACK] == NO_PLAYER && aeOwners[DEFENSE] == NO_PLAYER) return false;
	const DirectionTypes eFacing = itBattle->second.facing;
	const int dx = GC.getPlotDirectionX()[eFacing];
	const int dy = GC.getPlotDirectionY()[eFacing];
	const float fRadius = GC.getPLOT_SIZE() * (dx != 0 && dy != 0 ? 0.35355339f : 0.5f);
	const NiPoint3 kCenter = kPlot.getPoint();
	for (int iSide = 0; iSide < 2; ++iSide)
	{
		const float fDepth = iSide == ATTACK ? -0.38f : 0.38f;
		akAnchors[iSide] = kCenter;
		// Leave room at the end of the rank and keep each pole on its own side.
		akAnchors[iSide].x += fRadius * (fDepth * dx + 0.62f * dy);
		akAnchors[iSide].y += fRadius * (fDepth * dy - 0.62f * dx);
	}
	return true;
}

bool CvGame::getLandBattleStatus(const CvPlot& kPlot, LandBattlePhase& kStatus) const
{
	if (m_landBattles.empty() || getActiveTeam() == NO_TEAM || !kPlot.isVisible(getActiveTeam(), false)) return false;
	const int iPlot = plotIndex(kPlot);
	const std::map<int, LandBattle>::const_iterator it = m_landBattles.find(iPlot);
	if (it == m_landBattles.end()) return false;
	const LandBattle& kBattle = it->second;
	Units aCommitted[2], aReady[2];
	for (int iSide = 0; iSide < 2; ++iSide)
	{
		const LandBattleSide& kSide = kBattle.sides[iSide];
		kStatus.player[iSide] = NO_PLAYER;
		for (size_t i = 0; i < kSide.units.size(); ++i)
		{
			const LandBattleUnit& kMember = kSide.units[i];
			const IDInfo& kID = kMember.unit;
			const std::map<UnitKey, int>::const_iterator itUnit = m_landBattlePlotsByUnit.find(unitKey(kID));
			CvUnit* pUnit = ::getUnit(kID);
			if (itUnit == m_landBattlePlotsByUnit.end() || itUnit->second != iPlot || !combatant(pUnit) ||
				pUnit->isInvisible(getActiveTeam(), false)) continue;
			aCommitted[iSide].push_back(pUnit);
			if (kMember.morale > 0) aReady[iSide].push_back(pUnit);
			if (kStatus.player[iSide] == NO_PLAYER) kStatus.player[iSide] = pUnit->getOwnerINLINE();
		}
		if (kStatus.player[iSide] == NO_PLAYER) return false;
	}
	const BattleFrontage kWidth(kPlot, kBattle.sides[ATTACK].team, kBattle.sides[DEFENSE].team);
	Formation kAttack(aReady[ATTACK], kWidth.grid, kWidth.attack, kPlot, &kBattle.sides[ATTACK]);
	Formation kDefense(aReady[DEFENSE], kWidth.grid, kWidth.defense, kPlot, &kBattle.sides[DEFENSE]);
	deployAgainst(kAttack, kDefense);
	battleStrengthSplit(battleSlots(kAttack), aCommitted[ATTACK], &kBattle.sides[ATTACK], kStatus.strength[ATTACK]);
	battleStrengthSplit(battleSlots(kDefense), aCommitted[DEFENSE], &kBattle.sides[DEFENSE], kStatus.strength[DEFENSE]);
	kStatus.plot = iPlot;
	kStatus.round = kBattle.rounds + 1;
	return true;
}

bool CvGame::appendLandBattleHelp(CvWStringBuffer& szHelp, const CvPlot& kPlot) const
{
	LandBattlePhase kStatus;
	if (!getLandBattleStatus(kPlot, kStatus)) return false;
	const int iTotal = kStatus.strength[ATTACK] + kStatus.strength[DEFENSE];
	const int iAttackPercent = iTotal == 0 ? 50 : (int)((__int64)100 * kStatus.strength[ATTACK] / iTotal);
	szHelp.append(gDLL->getText("TXT_KEY_LAND_BATTLE_STRENGTH", iAttackPercent, 100 - iAttackPercent));
	return true;
}

void CvGame::stageLandBattlePhase(const LandBattlePhase& kPhase)
{
	if (kPhase.formation.empty() || m_landBattlePendingResult.plot != kPhase.plot) return;
	std::map<UnitKey, LandBattleModel> aModels = m_landBattleModels;
	for (std::map<UnitKey, LandBattleModel>::const_iterator it = kPhase.formation.begin();
		it != kPhase.formation.end(); ++it)
		aModels[it->first] = it->second;
	const int iOpeningPlot = !isGameMultiPlayer() && kPhase.phase == PLAY_INITIAL && kPhase.round == 0 ? kPhase.plot : -1;
	applyLandBattleModels(aModels, iOpeningPlot);
}

void CvGame::restoreLandBattlePoses(const LandBattlePhase& kPhase)
{
	if (kPhase.plot < 0 || kPhase.plot != m_landBattlePendingResult.plot || kPhase.attacks.empty()) return;
	CvPlot* pPlot = GC.getMapINLINE().plotByIndexINLINE(kPhase.plot);
	if (pPlot == NULL || getActiveTeam() == NO_TEAM || !pPlot->isVisible(getActiveTeam(), false)) return;
	for (size_t i = 0; i < kPhase.attacks.size(); ++i)
	{
		CvUnit* pUnit = ::getUnit(kPhase.attacks[i]);
		if (!combatant(pUnit) || pUnit->getEntity() == NULL || pUnit->isFighting()) continue;
		const LandBattleModel* pModel = getLandBattleModel(*pUnit);
		if (pModel != NULL && pModel->drawPlot == kPhase.plot && pModel->atBattlePlot && pModel->arrivalStart == 0)
			pUnit->fortifyLandBattleEntity(*pPlot);
	}
}

void CvGame::updateLandBattlePresentation()
{
	if (!GC.IsGraphicsInitialized()) return;
	updateLandBattleStrikeAnimations();
	if (isGameMultiPlayer() || m_landBattlePendingResult.plot < 0 ||
		m_uiLandBattlePlaybackDeadline == 0) return;
	const unsigned int uiNow = timeGetTime();
	if ((int)(uiNow - m_uiLandBattlePlaybackDeadline) < 0)
	{
		if (m_landBattlePresentationFrame.plot == m_landBattlePendingResult.plot &&
			!m_landBattlePresentationFrame.damage.empty() && uiNow - m_uiLastLandBattleHudTick >= 32)
		{
			// Regular screen updates can pause during end-turn processing.
			const unsigned int uiElapsed = 1000 - (m_uiLandBattlePlaybackDeadline - uiNow);
#if ARFC_ENABLE_REPORTING
			const unsigned int uiPreviousElapsed = uiElapsed - (uiNow - m_uiLastLandBattleHudTick);
#endif
			m_uiLastLandBattleHudTick = uiNow;
			CyArgsList args;
			args.add((int)uiElapsed);
#if ARFC_ENABLE_REPORTING
			long iLabels = 0;
			const bool bUpdated = gDLL->getPythonIFace()->callFunction(
				PYScreensModule, "onLandBattlePresentationUpdate", args.makeFunctionArgs(), &iLabels);
			if (traceBattleFor(getActiveTeam()) && uiElapsed >= 800 && uiPreviousElapsed < 800)
				traceBattle("damage_overlay phase=%d projected_labels=%d expected=%u ok=%d",
					m_landBattlePresentationFrame.phase, (int)iLabels,
					(unsigned)m_landBattlePresentationFrame.damage.size(), bUpdated);
#else
			gDLL->getPythonIFace()->callFunction(PYScreensModule, "onLandBattlePresentationUpdate", args.makeFunctionArgs());
#endif
		}
		return;
	}

	restoreLandBattlePoses(m_landBattlePresentationFrame);
	m_bLandBattlePresentationUnread = false;
	while (!m_landBattlePlayback.empty() && m_landBattlePlayback.front().phase == PLAY_REBALANCE)
	{
		stageLandBattlePhase(m_landBattlePlayback.front());
		m_landBattlePlayback.erase(m_landBattlePlayback.begin());
	}
	if (m_landBattlePlayback.empty())
	{
#if ARFC_ENABLE_REPORTING
		if (traceBattleFor(getActiveTeam()))
			traceBattle("playback_complete battle=%d", m_landBattlePendingResult.plot);
#endif
		m_uiLandBattlePlaybackDeadline = 0;
		m_landBattlePresentationFrame.plot = -1;
	}
	else
	{
		LandBattlePhase& kPhase = m_landBattlePresentationFrame;
		kPhase = m_landBattlePlayback.front();
		m_landBattlePlayback.erase(m_landBattlePlayback.begin());
		// Advance only on the real-time clock. A screen can never drain this queue.
		m_uiLandBattlePlaybackDeadline = uiNow + 1000;
		m_bLandBattlePresentationUnread = true;
#if ARFC_ENABLE_REPORTING
		if (traceBattleFor(getActiveTeam()))
			traceBattle("step battle=%d phase=%d round=%d slots=%u strikes=%u damage_labels=%u losses=%d/%d remaining=%u",
				kPhase.plot, kPhase.phase, kPhase.round, (unsigned)kPhase.formation.size(),
				(unsigned)kPhase.attacks.size(), (unsigned)kPhase.damage.size(), kPhase.losses[ATTACK],
				kPhase.losses[DEFENSE], (unsigned)m_landBattlePlayback.size());
#endif
		stageLandBattlePhase(kPhase);
		if (kPhase.phase == PLAY_FIRE || kPhase.phase == PLAY_SHOCK || kPhase.phase == PLAY_APPROACH || kPhase.phase == PLAY_PURSUIT)
			playLandBattleStrikes(kPhase.plot, kPhase.phase, kPhase.attacks);
	}
#if ARFC_ENABLE_REPORTING
	const bool bScreenCallback =
#endif
		gDLL->getPythonIFace()->callFunction(PYScreensModule, "onLandBattlePresentationStep");
#if ARFC_ENABLE_REPORTING
	if (traceBattleFor(getActiveTeam()))
		traceBattle("hud_callback battle=%d ok=%d frame_unread=%d", m_landBattlePendingResult.plot,
			bScreenCallback, m_bLandBattlePresentationUnread);
#endif
	if (m_uiLandBattlePlaybackDeadline != 0)
	{
		m_uiLastLandBattleHudTick = timeGetTime();
		m_uiLandBattlePlaybackDeadline = m_uiLastLandBattleHudTick + 1000;
	}
}

bool CvGame::takeLandBattlePhase(LandBattlePhase& kPhase, int iSkipPlot)
{
	if (!isGameMultiPlayer())
	{
		if (iSkipPlot >= 0 && iSkipPlot == m_landBattlePendingResult.plot)
		{
			m_landBattleStrikeActors.clear();
			restoreLandBattlePoses(m_landBattlePresentationFrame);
			m_landBattlePlayback.clear();
			m_bLandBattlePresentationUnread = false;
			m_uiLandBattlePlaybackDeadline = 0;
			m_landBattlePresentationFrame.plot = -1;
		}
		if (!m_bLandBattlePresentationUnread) return false;
		kPhase = m_landBattlePresentationFrame;
		m_bLandBattlePresentationUnread = false;
		return true;
	}
	if (iSkipPlot >= 0 && iSkipPlot == m_iLandBattleStrikePlot)
		m_landBattleStrikeActors.clear();
	restoreLandBattlePoses(m_landBattlePresentationFrame);
	while (!m_landBattlePlayback.empty())
	{
		kPhase = m_landBattlePlayback.front();
		m_landBattlePlayback.erase(m_landBattlePlayback.begin());
		if (kPhase.plot != iSkipPlot &&
			((kPhase.player[ATTACK] >= 0 && GET_PLAYER((PlayerTypes)kPhase.player[ATTACK]).getTeam() == getActiveTeam()) ||
			 (kPhase.player[DEFENSE] >= 0 && GET_PLAYER((PlayerTypes)kPhase.player[DEFENSE]).getTeam() == getActiveTeam())))
		{
			stageLandBattlePhase(kPhase);
			if (kPhase.phase == PLAY_REBALANCE) continue;
			m_landBattlePresentationFrame.plot = kPhase.plot;
			m_landBattlePresentationFrame.hitPoints.swap(kPhase.hitPoints);
			m_landBattlePresentationFrame.attacks = kPhase.attacks;
			m_landBattlePresentationFrame.meleeClips = kPhase.meleeClips;
			return true;
		}
	}
	m_landBattlePresentationFrame.plot = -1;
	return false;
}

void CvGame::lookAtLandBattle(int iPlot, bool bZoom, int iPhase)
{
	if (!GC.IsGraphicsInitialized() || iPlot < 0) return;
	const CvPlot* pPlot = GC.getMapINLINE().plotByIndexINLINE(iPlot);
	if (pPlot == NULL || (iPhase >= 0 && !pPlot->isVisible(getActiveTeam(), false))) return;
	if (iPhase == -1 || bZoom)
		gDLL->getInterfaceIFace()->lookAt(pPlot->getPoint(), iPhase == -1 ? CAMERALOOKAT_NORMAL :
			(gDLL->getGraphicOption(GRAPHICOPTION_NO_COMBAT_ZOOM) ? CAMERALOOKAT_BATTLE : CAMERALOOKAT_BATTLE_ZOOM_IN));
}

namespace
{
	void orderLandBattleStrikeActors(const std::vector<IDInfo>& kAttacks, int iPlot, unsigned long ulSeed,
		std::vector<IDInfo>& aOrdered)
	{
		if (kAttacks.empty()) return;
		const CvPlot* pPlot = GC.getMapINLINE().plotByIndexINLINE(iPlot);
		std::vector<IDInfo> aActors[2];
		for (size_t i = 0; i < kAttacks.size(); ++i)
		{
			const CvUnit* pUnit = ::getUnit(kAttacks[i]);
			aActors[pUnit != NULL && pUnit->plot() == pPlot ? DEFENSE : ATTACK].push_back(kAttacks[i]);
		}
		// Use a local RNG so rearranging the animation callbacks consumes no combat rolls.
		CvRandom kVisualOrder;
		kVisualOrder.init(ulSeed);
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			std::vector<IDInfo>& aSideActors = aActors[iSide];
			for (size_t i = aSideActors.size(); i > 1; --i)
				std::swap(aSideActors[i - 1], aSideActors[kVisualOrder.get((unsigned short)i)]);
		}
		const int iFirst = kVisualOrder.get(2);
		// Interleave both armies so their visual attacks overlap within the phase.
		aOrdered.reserve(kAttacks.size());
		for (size_t i = 0; i < std::max(aActors[ATTACK].size(), aActors[DEFENSE].size()); ++i)
		{
			if (i < aActors[iFirst].size()) aOrdered.push_back(aActors[iFirst][i]);
			if (i < aActors[1 - iFirst].size()) aOrdered.push_back(aActors[1 - iFirst][i]);
		}
	}

	unsigned int landBattleStrikeDelay(const std::vector<IDInfo>& kActors, size_t iIndex)
	{
		const unsigned int uiStride = std::min(50u, 260u / std::max(1u, (unsigned)kActors.size() - 1));
		const IDInfo& kActor = kActors[iIndex];
		const unsigned int uiJitter = ((unsigned)kActor.iID + 7 * (unsigned)kActor.eOwner) % std::max(1u, std::min(12u, uiStride));
		return 25 + (unsigned)iIndex * uiStride + uiJitter;
	}

	bool landBattleUsesMeleeClip(const CvUnit& kUnit, int iPhase, const std::vector<IDInfo>& kMeleeClips)
	{
		if (iPhase == PLAY_SHOCK)
			return !kUnit.isRanged() || std::find(kMeleeClips.begin(), kMeleeClips.end(), kUnit.getIDInfo()) != kMeleeClips.end();
		return combatProfile(kUnit).weapon == MELEE_WEAPON;
	}

	unsigned int landBattleImpactLead(const CvUnit* pAttacker, int iPhase, const std::vector<IDInfo>& kMeleeClips)
	{
		// Estimate wind-up and projectile travel. Unit art sets have different clip lengths.
		if (pAttacker == NULL) return iPhase == PLAY_SHOCK ? 300u : 430u;
		if (landBattleUsesMeleeClip(*pAttacker, iPhase, kMeleeClips)) return 300u;
		return combatProfile(*pAttacker).weapon == SIEGE_WEAPON ? 470u : 430u;
	}

	int battlePlaybackSlices(int iMilliseconds)
	{
		const int iNativeRate = gDLL->getTurnsPerMinute();
		const int iSlicesPerMinute = iNativeRate > 0 ? iNativeRate : 480;
		return (iMilliseconds * iSlicesPerMinute + 59999) / 60000;
	}
}

float CvGame::playLandBattleStrikes(int iPlot, int iPhase, const std::vector<IDInfo>& kAttacks)
{
	const float fHold = 1.0f;
	if (!GC.IsGraphicsInitialized() || iPlot < 0 || (iPhase != PLAY_APPROACH && iPhase != PLAY_FIRE && iPhase != PLAY_SHOCK && iPhase != PLAY_PURSUIT)) return fHold;
	CvPlot* pPlot = GC.getMapINLINE().plotByIndexINLINE(iPlot);
	const TeamTypes eViewer = getActiveTeam();
	if (pPlot == NULL || eViewer == NO_TEAM || !pPlot->isVisible(eViewer, false)) return fHold;

	m_landBattleStrikeActors = kAttacks;
	m_uiLandBattleStrikeStart = timeGetTime();
	m_iNextLandBattleStrike = 0;
	m_iLandBattleStrikePlot = iPlot;
	m_iLandBattleStrikePhase = iPhase;

	const char* szEffect = iPhase == PLAY_FIRE ? "EFFECT_SETTLERSMOKE" : "EFFECT_HORSEHOOFDUST";
	const int iEffect = GC.getInfoTypeForString(szEffect);
	if (iEffect >= 0 && (iPhase != PLAY_FIRE || !kAttacks.empty()))
		gDLL->getEngineIFace()->TriggerEffect(iEffect, pPlot->getPoint());
	return fHold;
}

void CvGame::updateLandBattleStrikeAnimations()
{
	if (m_landBattleStrikeActors.empty()) return;
	const int iPlot = m_iLandBattleStrikePlot;
	const int iPhase = m_iLandBattleStrikePhase;
	CvPlot* pPlot = GC.getMapINLINE().plotByIndexINLINE(iPlot);
	const TeamTypes eViewer = getActiveTeam();
	if (m_landBattlePendingResult.plot != iPlot || pPlot == NULL || eViewer == NO_TEAM ||
		!pPlot->isVisible(eViewer, false))
	{
		m_landBattleStrikeActors.clear();
		return;
	}

	const unsigned int uiElapsed = timeGetTime() - m_uiLandBattleStrikeStart;
#if ARFC_ENABLE_REPORTING
	const bool bTrace = traceBattleFor(eViewer);
#endif
	while (m_iNextLandBattleStrike < m_landBattleStrikeActors.size())
	{
		const IDInfo& kActor = m_landBattleStrikeActors[m_iNextLandBattleStrike];
		const unsigned int uiDelay = landBattleStrikeDelay(m_landBattleStrikeActors, m_iNextLandBattleStrike);
		if (uiElapsed < uiDelay) return;
		++m_iNextLandBattleStrike;

		CvUnit* pUnit = ::getUnit(kActor);
		const bool bHeldCasualty = pUnit != NULL && m_landBattlePendingResult.plot == iPlot && pUnit->isDelayedDeath();
		if ((!bHeldCasualty && !combatant(pUnit)) || pUnit->isFighting() || pUnit->getEntity() == NULL ||
			pUnit->plot() == NULL || !pUnit->plot()->isVisible(eViewer, false) || pUnit->isInvisible(eViewer, false))
		{
#if ARFC_ENABLE_REPORTING
			if (bTrace) traceBattle("strike_filtered phase=%d unit=%d:%d missing=%d casualty_held=%d fighting=%d "
				"entity=%d visible_tile=%d invisible=%d", iPhase, kActor.eOwner, kActor.iID,
				pUnit == NULL, bHeldCasualty, pUnit != NULL && pUnit->isFighting(),
				pUnit != NULL && pUnit->getEntity() != NULL,
				pUnit != NULL && pUnit->plot() != NULL && pUnit->plot()->isVisible(eViewer, false),
				pUnit != NULL && pUnit->isInvisible(eViewer, false));
#endif
			continue;
		}
		std::map<UnitKey, LandBattleModel>::iterator it = m_landBattleModels.find(unitKey(kActor));
		LandBattleModel* pModel = it == m_landBattleModels.end() ? NULL : &it->second;
		if ((pModel == NULL || pModel->drawPlot != iPlot) && pUnit->plot() != pPlot)
		{
#if ARFC_ENABLE_REPORTING
			if (bTrace) traceBattle("strike_no_slot phase=%d unit=%d:%d battle=%d", iPhase,
				kActor.eOwner, kActor.iID, iPlot);
#endif
			continue;
		}
		const bool bMeleeClip = landBattleUsesMeleeClip(*pUnit, iPhase, m_landBattlePresentationFrame.meleeClips);
		const bool bRepeat = pModel != NULL && pModel->alternateStrike;
		const MissionTypes eMission = bMeleeClip ?
			(bRepeat ? MISSION_LAND_BATTLE_MELEE_REPEAT : MISSION_LAND_BATTLE_MELEE) :
			(bRepeat ? MISSION_LAND_BATTLE_RANGED_REPEAT : MISSION_LAND_BATTLE_RANGED);
		pUnit->notifyLandBattleEntity(*pPlot, eMission, true);
		if (pModel != NULL) pModel->alternateStrike = !bRepeat;
#if ARFC_ENABLE_REPORTING
		if (bTrace) traceBattle("strike_dispatched battle=%d phase=%d unit=%d:%d mission=%d melee=%d scheduled_ms=%u elapsed_ms=%u",
			iPlot, iPhase, kActor.eOwner, kActor.iID, eMission, bMeleeClip, uiDelay, uiElapsed);
#endif
	}
#if ARFC_ENABLE_REPORTING
	if (bTrace) traceBattle("strikes_complete battle=%d phase=%d processed=%u",
		iPlot, iPhase, (unsigned)m_landBattleStrikeActors.size());
#endif
	m_landBattleStrikeActors.clear();
}

void CvGame::recordLandBattlePhase(const LandBattle& kBattle, int iPlot, int iPhase, const int aiBefore[2],
	const int aiStrength[2], const int aiLosses[2], const std::vector<IDInfo>& kAttacks,
	const std::vector<LandBattleDamage>& kDamage, int& iPlaybackSlice,
	const std::map<UnitKey, LandBattleModel>* pFormation, const std::vector<IDInfo>* pMeleeClips)
{
	// Formation changes are staged between visible steps without holding playback.
	if (iPlaybackSlice >= 0 && iPhase != PLAY_REBALANCE) iPlaybackSlice += battlePlaybackSlices(1000);
	if (!GC.IsGraphicsInitialized() || isObserverAutoPlay() || getActiveTeam() == NO_TEAM ||
		(getActiveTeam() != kBattle.sides[ATTACK].team && getActiveTeam() != kBattle.sides[DEFENSE].team)) return;
	LandBattlePhase kFrame;
	kFrame.plot = iPlot;
	kFrame.phase = iPhase;
	kFrame.round = iPhase == PLAY_FIRE || iPhase == PLAY_SHOCK || iPhase == PLAY_APPROACH ? kBattle.rounds + 1 : kBattle.rounds;
	if (iPhase == PLAY_PURSUIT) kFrame.round = std::max(1, kFrame.round);
	for (int iSide = 0; iSide < 2; ++iSide)
	{
		kFrame.player[iSide] = kBattle.sides[iSide].units.empty() ? NO_PLAYER : kBattle.sides[iSide].units.front().unit.eOwner;
		kFrame.before[iSide] = aiBefore[iSide];
		kFrame.strength[iSide] = aiStrength[iSide];
		kFrame.losses[iSide] = aiLosses[iSide];
		const LandBattleSide& kSide = kBattle.sides[iSide];
		for (size_t i = 0; i < kSide.units.size(); ++i)
		{
			const IDInfo& kID = kSide.units[i].unit;
			const CvUnit* pUnit = ::getUnit(kID);
			if (pUnit != NULL)
				kFrame.hitPoints[unitKey(kID)] = pUnit->currHitPoints();
		}
	}
	const unsigned long ulVisualSeed = ((unsigned long)getGameTurn() * 31 + iPlot) * 31 + (unsigned long)m_landBattlePlayback.size();
	orderLandBattleStrikeActors(kAttacks, iPlot, ulVisualSeed, kFrame.attacks);
	if (pMeleeClips != NULL) kFrame.meleeClips = *pMeleeClips;
	kFrame.damage = kDamage;
	for (size_t i = 0; i < kFrame.damage.size(); ++i)
	{
		LandBattleDamage& kHit = kFrame.damage[i];
		const CvUnit* pSource = kHit.source.eOwner == NO_PLAYER ? NULL : ::getUnit(kHit.source);
		kHit.impactDelay = landBattleImpactLead(pSource, iPhase, kFrame.meleeClips);
		for (size_t j = 0; j < kFrame.attacks.size(); ++j)
		{
			if (unitKey(kFrame.attacks[j]) != unitKey(kHit.source)) continue;
			kHit.impactDelay += landBattleStrikeDelay(kFrame.attacks, j);
			break;
		}
	}
	kFrame.endSlice = iPlaybackSlice;
	if (pFormation != NULL)
	{
		kFrame.formation = *pFormation;
		const LandBattleModel kHidden = { -1, 100, NO_DIRECTION, -1, 0, false, false, false };
		for (int iSide = 0; iSide < 2; ++iSide)
			for (size_t i = 0; i < kBattle.sides[iSide].units.size(); ++i)
			{
				const UnitKey kKey = unitKey(kBattle.sides[iSide].units[i].unit);
				const std::map<UnitKey, int>::const_iterator it = m_landBattlePlotsByUnit.find(kKey);
				if (it != m_landBattlePlotsByUnit.end() && it->second == iPlot)
					kFrame.formation.insert(std::make_pair(kKey, kHidden));
			}
	}
	m_landBattlePlayback.push_back(kFrame);
}

bool CvGame::advanceLandBattles()
{
	std::map<int, LandBattle>::iterator it = m_landBattles.begin();
	if (m_landBattlePendingResult.plot >= 0)
	{
		if (m_iLandBattlePlaybackEndSlice >= 0)
		{
			if (getTurnSlice() < m_iLandBattlePlaybackEndSlice) return false;
			m_landBattlePlayback.clear();
			m_iLandBattlePlaybackEndSlice = -1;
		}
		else
		{
			updateLandBattlePresentation();
			if (m_uiLandBattlePlaybackDeadline != 0) return false;
		}
		m_uiLandBattlePlaybackDeadline = 0;
		const int iPlot = m_landBattlePendingResult.plot;
		finishLandBattleTurn(m_landBattlePendingResult, true);
		m_landBattlePendingResult.plot = -1;
		m_landBattlePresentationFrame.plot = -1;
		updateLandBattleModels();
		it = m_landBattles.upper_bound(iPlot);
	}

	while (it != m_landBattles.end())
	{
		const int iPlot = it->first;
		CvPlot& kPlot = *GC.getMapINLINE().plotByIndexINLINE(iPlot);
		LandBattle& kBattle = it->second;
		Units aUnits[2];
		for (CLLNode<IDInfo>* pNode = kPlot.headUnitNode(); pNode != NULL; pNode = kPlot.nextUnitNode(pNode))
		{
			CvUnit* pUnit = ::getUnit(pNode->m_data);
			if (pUnit != NULL) joinLandBattleDefense(*pUnit);
		}
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			const LandBattleSide& kSide = kBattle.sides[iSide];
			for (size_t i = 0; i < kSide.units.size(); ++i)
			{
				const IDInfo& kID = kSide.units[i].unit;
				CvUnit* pUnit = ::getUnit(kID);
				std::map<UnitKey, int>::iterator itUnit = m_landBattlePlotsByUnit.find(unitKey(kID));
				if (itUnit == m_landBattlePlotsByUnit.end() || itUnit->second != iPlot) continue;
				if (combatant(pUnit) && pUnit->getTeam() == kSide.team &&
					stepDistance(pUnit->getX_INLINE(), pUnit->getY_INLINE(), kPlot.getX_INLINE(), kPlot.getY_INLINE()) == (iSide == ATTACK ? 1 : 0))
					aUnits[iSide].push_back(pUnit);
				else
					m_landBattlePlotsByUnit.erase(itUnit);
			}
		}

		const bool bWar = GET_TEAM(kBattle.sides[ATTACK].team).isAtWar(kBattle.sides[DEFENSE].team);
		int iWinner = -1;
		int aiRetreat[2] = { BATTLE_CONTINUES, BATTLE_CONTINUES };
		const TeamTypes eViewer = getActiveTeam();
		const bool bSharedPlayback = isGameMultiPlayer() &&
			(GET_TEAM(kBattle.sides[ATTACK].team).isHuman() || GET_TEAM(kBattle.sides[DEFENSE].team).isHuman());
		const bool bLocalPlayback = !isGameMultiPlayer() && GC.IsGraphicsInitialized() && !isObserverAutoPlay() &&
			eViewer != NO_TEAM &&
			(eViewer == kBattle.sides[ATTACK].team || eViewer == kBattle.sides[DEFENSE].team);
		const bool bAnimate = bSharedPlayback || bLocalPlayback;
		const int iFirstPlaybackSlice = bSharedPlayback ? getTurnSlice() : -1;
		int iPlaybackSlice = iFirstPlaybackSlice;
		bool bEnded = true;
		const size_t iPlaybackSize = m_landBattlePlayback.size();
		std::vector<IDInfo> aDead;
		const int aiNoLosses[2] = { 0, 0 };
		const std::vector<IDInfo> aNoAttacks;
		const std::vector<LandBattleDamage> aNoDamage;
		if (bWar && !aUnits[ATTACK].empty() && !aUnits[DEFENSE].empty())
		{
			BattleMembers aMembers[2];
			for (int iSide = 0; iSide < 2; ++iSide)
				for (size_t i = 0; i < kBattle.sides[iSide].units.size(); ++i)
				{
					LandBattleUnit& kMember = kBattle.sides[iSide].units[i];
					aMembers[iSide][unitKey(kMember.unit)] = &kMember;
				}
			int aiStrength[2] = { 0, 0 };
			const BattleFrontage kWidth(kPlot, kBattle.sides[ATTACK].team, kBattle.sides[DEFENSE].team);
			const int iWidth = kBattle.width = kWidth.grid;
			bEnded = false;
			bool bOpening = kBattle.rounds == 0;
			bool bInitial = true, bRebalance = false, bDeployOnFire = false;
			recordCrusadeActivity(kBattle.sides[ATTACK].team, kBattle.sides[DEFENSE].team, &kPlot);

			BattleSlots aSlots[2];
			bool bStalemate = false;
			for (int iRound = 0; iRound <= ROUNDS_PER_TURN && !bEnded; ++iRound)
			{
				Units aReady[2];
				for (int iSide = 0; iSide < 2; ++iSide)
					for (size_t i = 0; i < aUnits[iSide].size(); ++i)
						if (combatant(aUnits[iSide][i]) && aMembers[iSide][unitKey(aUnits[iSide][i]->getIDInfo())]->morale > 0)
							aReady[iSide].push_back(aUnits[iSide][i]);
				int aiFightingHP[2] = { 0, 0 };
				for (int iSide = 0; iSide < 2; ++iSide)
					for (size_t i = 0; i < aReady[iSide].size(); ++i)
						aiFightingHP[iSide] += aReady[iSide][i]->currHitPoints();
				Formation kAttack(aReady[ATTACK], iWidth, kWidth.attack, kPlot, &kBattle.sides[ATTACK]);
				Formation kDefense(aReady[DEFENSE], iWidth, kWidth.defense, kPlot, &kBattle.sides[DEFENSE]);
				deployAgainst(kAttack, kDefense);
				aSlots[ATTACK] = battleSlots(kAttack);
				aSlots[DEFENSE] = battleSlots(kDefense);
				for (int iSide = 0; iSide < 2; ++iSide)
					battleStrengthSplit(aSlots[iSide], aUnits[iSide], &kBattle.sides[iSide], aiStrength[iSide]);
				if (bInitial || bRebalance)
				{
					std::map<UnitKey, LandBattleModel> aModels;
					if (bAnimate && GC.IsGraphicsInitialized() &&
						(eViewer == kBattle.sides[ATTACK].team || eViewer == kBattle.sides[DEFENSE].team))
						appendBattleFormationModels(kAttack, kDefense, kPlot, kBattle.facing, aModels);
					recordLandBattlePhase(kBattle, iPlot, bInitial ? PLAY_INITIAL : PLAY_REBALANCE,
						aiStrength, aiStrength, aiNoLosses, aNoAttacks, aNoDamage, iPlaybackSlice, &aModels);
					bInitial = false;
					bRebalance = false;
				}
				if (iRound == ROUNDS_PER_TURN) break;
				for (int iSide = 0; iSide < 2; ++iSide)
				{
					for (size_t i = 0; i < kBattle.sides[iSide].units.size(); ++i)
						kBattle.sides[iSide].units[i].frontLane = -1;
					for (size_t i = 0; i < aSlots[iSide].size(); ++i)
					{
						const BattleSlot& kSlot = aSlots[iSide][i];
						LandBattleUnit& kMember = *aMembers[iSide][unitKey(kSlot.unit->getIDInfo())];
						if (kSlot.row == FRONT_ROW) kMember.frontLane = kSlot.lane;
						if (!kMember.fought && !aSlots[1 - iSide].empty())
						{
							kMember.fought = true;
							const CvUnit& kOpponent = *aSlots[1 - iSide].front().unit;
							kSlot.unit->changeExperience(1, kOpponent.maxXPValue(), true,
								kPlot.getTeam() == kSlot.unit->getTeam(), !kOpponent.isBarbarian());
						}
					}
				}

				if (bOpening)
				{
					bool bHold = kPlot.isCity();
					for (size_t i = 0; i < aReady[DEFENSE].size(); ++i)
						if (aReady[DEFENSE][i]->getFortifyTurns() > 0 ||
							aMembers[DEFENSE][unitKey(aReady[DEFENSE][i]->getIDInfo())]->fortifiedArcher) bHold = true;
					for (int iGap = 3; iGap > 0 && !bEnded; iGap -= bHold ? 1 : 2)
					{
						BattleStrikes kShots;
						std::vector<bool> aFired[2];
						int aiLosses[2];
						std::vector<LandBattleDamage> aDamage;
						const int aiBefore[2] = { aiStrength[ATTACK], aiStrength[DEFENSE] };
						planFire(aSlots, aMembers, kPlot, iGap, kShots, aFired);
						applyBattlePhase(aSlots, aMembers, kShots, kPlot, aiLosses, aDead, bAnimate, aDamage);
						for (int iSide = 0; iSide < 2; ++iSide)
							battleStrengthSplit(aSlots[iSide], aUnits[iSide], &kBattle.sides[iSide], aiStrength[iSide]);
						recordLandBattlePhase(kBattle, iPlot, PLAY_APPROACH, aiBefore, aiStrength, aiLosses, firingUnits(aSlots, aFired), aDamage, iPlaybackSlice);
						bEnded = checkBattleRetreat(kBattle, kPlot.isCity(), false, aiRetreat);
						for (int iSide = 0; iSide < (bHold ? 1 : 2); ++iSide)
							for (size_t i = 0; i < kBattle.sides[iSide].units.size(); ++i)
								kBattle.sides[iSide].units[i].fortifyCover = 0;
					}
					bOpening = false;
					if (bEnded) break;
					// Refresh both lines after the approach, even if neither side lost a unit.
					bDeployOnFire = true;
					--iRound;
					continue;
				}

				BattleStrikes kShots;
				std::vector<bool> aFired[2];
				int aiFireLosses[2], aiShockLosses[2];
				std::vector<LandBattleDamage> aFireDamage, aShockDamage;
				const int aiBeforeFire[2] = { aiStrength[ATTACK], aiStrength[DEFENSE] };
				planFire(aSlots, aMembers, kPlot, 0, kShots, aFired);
				applyBattlePhase(aSlots, aMembers, kShots, kPlot, aiFireLosses, aDead, bAnimate, aFireDamage);
				for (int iSide = 0; iSide < 2; ++iSide)
					battleStrengthSplit(aSlots[iSide], aUnits[iSide], &kBattle.sides[iSide], aiStrength[iSide]);
				std::map<UnitKey, LandBattleModel> aContactModels;
				if (bDeployOnFire && bAnimate && GC.IsGraphicsInitialized() &&
					(eViewer == kBattle.sides[ATTACK].team || eViewer == kBattle.sides[DEFENSE].team))
					appendBattleFormationModels(kAttack, kDefense, kPlot, kBattle.facing, aContactModels);
				recordLandBattlePhase(kBattle, iPlot, PLAY_FIRE, aiBeforeFire, aiStrength, aiFireLosses,
					firingUnits(aSlots, aFired), aFireDamage, iPlaybackSlice, bDeployOnFire ? &aContactModels : NULL);
				bDeployOnFire = false;
				bEnded = checkBattleRetreat(kBattle, kPlot.isCity(), false, aiRetreat);
				if (bEnded) break;

				const int aiBeforeShock[2] = { aiStrength[ATTACK], aiStrength[DEFENSE] };
				BattleStrikes kCharges;
				std::vector<int> aPrimary[2];
				planShock(aSlots, aMembers, kPlot, iWidth, aFired, kCharges, aPrimary);
				std::vector<IDInfo> aMeleeClips;
				if (bAnimate)
				{
					// Capture close contact before shock losses and next-round pins are applied.
					for (int iSide = 0; iSide < 2; ++iSide)
					{
						const std::vector<int>& kEnemyTargets = aPrimary[1 - iSide];
						for (size_t i = 0; i < aSlots[iSide].size(); ++i)
						{
							const CvUnit& kUnit = *aSlots[iSide][i].unit;
							if (rowRole(kUnit) == 0) continue;
							const IDInfo kID = kUnit.getIDInfo();
							if (aMembers[iSide].find(unitKey(kID))->second->pinned ||
								std::find(kEnemyTargets.begin(), kEnemyTargets.end(), (int)i) != kEnemyTargets.end())
								aMeleeClips.push_back(kID);
						}
					}
				}
				applyBattlePhase(aSlots, aMembers, kCharges, kPlot, aiShockLosses, aDead, bAnimate, aShockDamage);
				static const int iHorseArcher = GC.getInfoTypeForString("UNIT_HORSE_ARCHER");
				static const int iKeshik = GC.getInfoTypeForString("UNIT_MONGOL_KESHIK");
				for (int iSide = 0; iSide < 2; ++iSide)
				{
					for (size_t i = 0; i < kBattle.sides[iSide].units.size(); ++i)
						kBattle.sides[iSide].units[i].pinned = false;
					for (size_t i = 0; i < aSlots[iSide].size(); ++i)
					{
						const BattleSlot& kTarget = aSlots[iSide][i];
						const UnitTypes eUnit = kTarget.unit->getUnitType();
						if (eUnit == iHorseArcher || eUnit == iKeshik || rowRole(*kTarget.unit) == 0 ||
							!ready(kTarget, aMembers[iSide])) continue;
						for (size_t j = 0; j < aSlots[1 - iSide].size(); ++j)
							if (aPrimary[1 - iSide][j] == (int)i && ready(aSlots[1 - iSide][j], aMembers[1 - iSide]))
								aMembers[iSide][unitKey(kTarget.unit->getIDInfo())]->pinned = true;
					}
					kBattle.recentLosses[1][iSide] = kBattle.recentLosses[0][iSide];
					kBattle.recentLosses[0][iSide] = 10000 * (aiFireLosses[iSide] + aiShockLosses[iSide]) /
						std::max(1, aiFightingHP[iSide]);
					battleStrengthSplit(aSlots[iSide], aUnits[iSide], &kBattle.sides[iSide], aiStrength[iSide]);
				}
				recordLandBattlePhase(kBattle, iPlot, PLAY_SHOCK, aiBeforeShock, aiStrength, aiShockLosses,
					strikingUnits(aSlots, kCharges), aShockDamage, iPlaybackSlice, NULL, &aMeleeClips);
				++kBattle.rounds;
				bEnded = checkBattleRetreat(kBattle, kPlot.isCity(), true, aiRetreat);
				const int iDamage = aiFireLosses[ATTACK] + aiFireLosses[DEFENSE] + aiShockLosses[ATTACK] + aiShockLosses[DEFENSE];
				kBattle.quietRounds = iDamage == 0 ? kBattle.quietRounds + 1 : 0;
				if (kBattle.quietRounds >= 2 || kBattle.rounds >= 100)
				{
					bStalemate = !bEnded;
					if (bStalemate) aiRetreat[ATTACK] = BATTLE_WITHDRAWAL;
					bEnded = true;
				}
				bRebalance = !bEnded;
				if (!bEnded)
					for (int iSide = 0; iSide < 2; ++iSide)
						for (size_t i = 0; i < aUnits[iSide].size(); ++i)
						{
							LandBattleUnit& kMember = *aMembers[iSide][unitKey(aUnits[iSide][i]->getIDInfo())];
							if (combatant(aUnits[iSide][i]) && kMember.morale > 0)
								kMember.morale = std::min((int)MAX_MORALE, kMember.morale + 5);
						}
			}
			if (bEnded)
			{
				if (aiRetreat[ATTACK] && !aiRetreat[DEFENSE]) iWinner = DEFENSE;
				if (aiRetreat[DEFENSE] && !aiRetreat[ATTACK]) iWinner = ATTACK;
				if (iWinner >= 0 && !bStalemate &&
					(aiRetreat[1 - iWinner] == BATTLE_WITHDRAWAL || aiRetreat[1 - iWinner] == BATTLE_ROUT))
				{
					BattleStrikes kPursuit;
					planPursuit(aSlots, aMembers, kPlot, iWinner, kPursuit);
					if (!kPursuit.empty())
					{
						const int aiBefore[2] = { aiStrength[ATTACK], aiStrength[DEFENSE] };
						int aiLosses[2];
						std::vector<LandBattleDamage> aDamage;
						applyBattlePhase(aSlots, aMembers, kPursuit, kPlot, aiLosses, aDead, bAnimate, aDamage, true);
						for (int iSide = 0; iSide < 2; ++iSide)
							battleStrengthSplit(aSlots[iSide], aUnits[iSide], &kBattle.sides[iSide], aiStrength[iSide]);
						recordLandBattlePhase(kBattle, iPlot, PLAY_PURSUIT, aiBefore, aiStrength, aiLosses,
							strikingUnits(aSlots, kPursuit), aDamage, iPlaybackSlice);
					}
				}
			}
			m_bLandBattleModelsDirty = true;
			for (int iSide = 0; iSide < 2; ++iSide)
				for (Units::iterator unit = aUnits[iSide].begin(); unit != aUnits[iSide].end();)
					if (!combatant(*unit)) unit = aUnits[iSide].erase(unit);
					else ++unit;
			if (bEnded)
			{
				recordLandBattlePhase(kBattle, iPlot, iWinner == ATTACK ? PLAY_ATTACK_WINS :
					(iWinner == DEFENSE ? PLAY_DEFENSE_WINS : PLAY_DISENGAGE), aiStrength, aiStrength, aiNoLosses, aNoAttacks, aNoDamage, iPlaybackSlice);
			}
		}
		else if (bWar && !aUnits[ATTACK].empty())
			iWinner = ATTACK;
		else if (bWar && !aUnits[DEFENSE].empty())
			iWinner = DEFENSE;

		LandBattleTurnResult kResult;
		kResult.plot = iPlot;
		kResult.winner = iWinner;
		kResult.ended = bEnded;
		kResult.dead.swap(aDead);
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			kResult.retreat[iSide] = aiRetreat[iSide];
			for (size_t i = 0; i < aUnits[iSide].size(); ++i)
				kResult.survivors[iSide].push_back(aUnits[iSide][i]->getIDInfo());
		}
		const bool bWaitOnSharedClock = iPlaybackSlice > iFirstPlaybackSlice;
		if (bWaitOnSharedClock || (bLocalPlayback && m_landBattlePlayback.size() > iPlaybackSize))
		{
			m_landBattlePendingResult = kResult;
			if (bWaitOnSharedClock)
				m_iLandBattlePlaybackEndSlice = iPlaybackSlice + battlePlaybackSlices(400);
			else
				m_uiLandBattlePlaybackDeadline = timeGetTime() + 1;
			return false;
		}
		++it;
		finishLandBattleTurn(kResult);
	}
	return true;
}

void CvGame::finishLandBattleTurn(const LandBattleTurnResult& kResult, bool bAnimated)
{
	const int iPlot = kResult.plot;
	std::map<int, LandBattle>::iterator it = m_landBattles.find(iPlot);
	if (it == m_landBattles.end()) return;
	for (size_t i = 0; i < kResult.dead.size(); ++i)
	{
		CvUnit* pUnit = ::getUnit(kResult.dead[i]);
		if (pUnit != NULL) pUnit->doDelayedDeath();
	}
	if (bAnimated && GC.IsGraphicsInitialized())
	{
		for (int iSide = 0; iSide < 2; ++iSide)
			for (size_t i = 0; i < kResult.survivors[iSide].size(); ++i)
			{
				CvUnit* pUnit = ::getUnit(kResult.survivors[iSide][i]);
				if (combatant(pUnit) && pUnit->getEntity() != NULL && pUnit->isHurt()) pUnit->NotifyEntity(MISSION_DAMAGE);
			}
	}
	m_bLandBattleModelsDirty = true;
	if (!kResult.ended) return;

	CvPlot& kPlot = *GC.getMapINLINE().plotByIndexINLINE(iPlot);
	const LandBattle& kBattle = it->second;
	const int iWinner = kResult.winner;
	const int* aiRetreat = kResult.retreat;
	Units aUnits[2];
	for (int iSide = 0; iSide < 2; ++iSide)
		for (size_t i = 0; i < kResult.survivors[iSide].size(); ++i)
		{
			CvUnit* pUnit = ::getUnit(kResult.survivors[iSide][i]);
			if (combatant(pUnit)) aUnits[iSide].push_back(pUnit);
		}
	std::vector<IDInfo> aWinners;
	std::set<PlayerTypes> aPlayers[2];
	if (iWinner >= 0)
		for (size_t i = 0; i < aUnits[iWinner].size(); ++i)
			aWinners.push_back(aUnits[iWinner][i]->getIDInfo());
	for (int iSide = 0; iSide < 2; ++iSide)
	{
		const LandBattleSide& kSide = kBattle.sides[iSide];
		for (size_t i = 0; i < kSide.units.size(); ++i)
		{
			const IDInfo& kID = kSide.units[i].unit;
			std::map<UnitKey, int>::iterator itUnit = m_landBattlePlotsByUnit.find(unitKey(kID));
			if (itUnit != m_landBattlePlotsByUnit.end() && itUnit->second == iPlot)
			{
				const CvUnit* pUnit = ::getUnit(kID);
				if (pUnit != NULL && pUnit->plot() != NULL) pUnit->plot()->setFlagDirty(true);
				m_landBattlePlotsByUnit.erase(itUnit);
			}
			aPlayers[iSide].insert(kID.eOwner);
		}
	}
	m_landBattles.erase(it);
	m_bLandBattleModelsDirty = true;
	kPlot.setFlagDirty(true);
	CvCity* pWorkingCity = kPlot.getWorkingCity();
	if (pWorkingCity != NULL)
		pWorkingCity->AI_setAssignWorkDirty(true);
	CvCity* pBattleCity = kPlot.getPlotCity();
	if (pBattleCity != NULL)
	{
		pBattleCity->updateCommerce();
		pBattleCity->setInfoDirty(true);
	}

	if (iWinner < 0)
	{
		if (aiRetreat[ATTACK] || aiRetreat[DEFENSE])
		{
			retreat(aUnits[ATTACK], kPlot, NO_PLAYER, aiRetreat[ATTACK] == BATTLE_ROUT);
			retreat(aUnits[DEFENSE], kPlot, NO_PLAYER, aiRetreat[DEFENSE] == BATTLE_ROUT);
		}
		return;
	}
	retreat(aUnits[1 - iWinner], kPlot, aWinners.empty() ? NO_PLAYER : aWinners.front().eOwner,
		aiRetreat[1 - iWinner] == BATTLE_ROUT);
	if (iWinner == ATTACK)
	{
		// Let a unit that can capture take the city before the rest of the stack moves.
		if (kPlot.isCity())
		{
			for (size_t i = 0; i < aWinners.size(); ++i)
			{
				CvUnit* pUnit = ::getUnit(aWinners[i]);
				if (combatant(pUnit) && pUnit->canMoveInto(&kPlot, false, false, true, true))
				{
					pUnit->move(&kPlot, false, true);
					break;
				}
			}
		}
		for (size_t i = 0; i < aWinners.size(); ++i)
		{
			CvUnit* pUnit = ::getUnit(aWinners[i]);
			if (!combatant(pUnit) || pUnit->plot() == &kPlot || kPlot.isEnemyCity(*pUnit) ||
				!pUnit->canMoveInto(&kPlot, false, false, true))
				continue;
			pUnit->move(&kPlot, false);
		}
	}

	for (int iSide = 0; iSide < 2; ++iSide)
		for (std::set<PlayerTypes>::const_iterator p = aPlayers[iSide].begin(); p != aPlayers[iSide].end(); ++p)
			battleMessage(*p, iSide == iWinner ? "TXT_KEY_LAND_BATTLE_WON" : "TXT_KEY_LAND_BATTLE_LOST", kPlot);
}

namespace
{
	void readBattleUnitIds(FDataStreamBase* pStream, std::vector<IDInfo>& kUnits)
	{
		int iCount;
		pStream->Read(&iCount);
		kUnits.clear();
		for (int i = 0; i < iCount; ++i)
		{
			int iOwner, iID;
			pStream->Read(&iOwner);
			pStream->Read(&iID);
			kUnits.push_back(IDInfo((PlayerTypes)iOwner, iID));
		}
	}

	void writeBattleUnitIds(FDataStreamBase* pStream, const std::vector<IDInfo>& kUnits)
	{
		pStream->Write((int)kUnits.size());
		for (size_t i = 0; i < kUnits.size(); ++i)
		{
			pStream->Write((int)kUnits[i].eOwner);
			pStream->Write(kUnits[i].iID);
		}
	}
}

void CvGame::readLandBattles(FDataStreamBase* pStream, unsigned int uiVersion)
{
	int iCount;
	pStream->Read(&iCount);
	m_bLandBattleModelsDirty = iCount > 0;
	for (int i = 0; i < iCount; ++i)
	{
		int iPlot;
		pStream->Read(&iPlot);
		LandBattle& kBattle = m_landBattles[iPlot];
		pStream->Read(&kBattle.width);
		pStream->Read(&kBattle.rounds);
		int iFacing = DIRECTION_EAST;
		if (uiVersion >= 7) pStream->Read(&iFacing);
		kBattle.facing = iFacing >= 0 && iFacing < NUM_DIRECTION_TYPES ? (DirectionTypes)iFacing : DIRECTION_EAST;
		kBattle.quietRounds = 0;
		for (int j = 0; j < 2; ++j)
			for (int iSide = 0; iSide < 2; ++iSide)
			{
				kBattle.recentLosses[j][iSide] = 0;
				if (uiVersion >= 5) pStream->Read(&kBattle.recentLosses[j][iSide]);
			}
		if (uiVersion >= 5) pStream->Read(&kBattle.quietRounds);
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			LandBattleSide& kSide = kBattle.sides[iSide];
			int iTeam, iUnits;
			pStream->Read(&iTeam);
			kSide.team = (TeamTypes)iTeam;
			if (uiVersion < 5)
			{
				int iOldValue;
				pStream->Read(&iOldValue);
				pStream->Read(&iOldValue);
			}
			pStream->Read(&iUnits);
			for (int j = 0; j < iUnits; ++j)
			{
				bool bActive = true;
				if (uiVersion >= 5) pStream->Read(&bActive);
				LandBattleUnit kMember;
				int iOwner;
				pStream->Read(&iOwner);
				kMember.unit.eOwner = (PlayerTypes)iOwner;
				pStream->Read(&kMember.unit.iID);
				pStream->Read(&kMember.fought);
				kMember.frontLane = -1;
				kMember.fortifiedArcher = false;
				if (uiVersion >= 4)
				{
					pStream->Read(&kMember.frontLane);
					pStream->Read(&kMember.fortifiedArcher);
				}
				kMember.fortifyCover = 0;
				kMember.entryMorale = kMember.morale = MAX_MORALE;
				kMember.pinned = false;
				if (uiVersion >= 5)
				{
					pStream->Read(&kMember.fortifyCover);
					pStream->Read(&kMember.morale);
					pStream->Read(&kMember.entryMorale);
					pStream->Read(&kMember.pinned);
				}
				kSide.units.push_back(kMember);
				if (bActive) m_landBattlePlotsByUnit[unitKey(kMember.unit)] = iPlot;
			}
		}
	}
	if (uiVersion >= 6)
	{
		LandBattleTurnResult& kResult = m_landBattlePendingResult;
		pStream->Read(&kResult.plot);
		if (kResult.plot >= 0)
		{
			pStream->Read(&kResult.ended);
			pStream->Read(&kResult.winner);
			for (int iSide = 0; iSide < 2; ++iSide)
			{
				pStream->Read(&kResult.retreat[iSide]);
				readBattleUnitIds(pStream, kResult.survivors[iSide]);
			}
			readBattleUnitIds(pStream, kResult.dead);
		}
	}
}

void CvGame::writeLandBattles(FDataStreamBase* pStream) const
{
	pStream->Write((int)m_landBattles.size());
	for (std::map<int, LandBattle>::const_iterator it = m_landBattles.begin(); it != m_landBattles.end(); ++it)
	{
		const LandBattle& kBattle = it->second;
		pStream->Write(it->first);
		pStream->Write(kBattle.width);
		pStream->Write(kBattle.rounds);
		pStream->Write((int)kBattle.facing);
		for (int j = 0; j < 2; ++j)
			for (int iSide = 0; iSide < 2; ++iSide)
				pStream->Write(kBattle.recentLosses[j][iSide]);
		pStream->Write(kBattle.quietRounds);
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			const LandBattleSide& kSide = kBattle.sides[iSide];
			pStream->Write((int)kSide.team);
			pStream->Write((int)kSide.units.size());
			for (size_t i = 0; i < kSide.units.size(); ++i)
			{
				const LandBattleUnit& kMember = kSide.units[i];
				std::map<UnitKey, int>::const_iterator itUnit = m_landBattlePlotsByUnit.find(unitKey(kMember.unit));
				pStream->Write(itUnit != m_landBattlePlotsByUnit.end() && itUnit->second == it->first);
				pStream->Write((int)kMember.unit.eOwner);
				pStream->Write(kMember.unit.iID);
				pStream->Write(kMember.fought);
				pStream->Write(kMember.frontLane);
				pStream->Write(kMember.fortifiedArcher);
				pStream->Write(kMember.fortifyCover);
				pStream->Write(kMember.morale);
				pStream->Write(kMember.entryMorale);
				pStream->Write(kMember.pinned);
			}
		}
	}
	const LandBattleTurnResult& kResult = m_landBattlePendingResult;
	pStream->Write(kResult.plot);
	if (kResult.plot >= 0)
	{
		pStream->Write(kResult.ended);
		pStream->Write(kResult.winner);
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			pStream->Write(kResult.retreat[iSide]);
			writeBattleUnitIds(pStream, kResult.survivors[iSide]);
		}
		writeBattleUnitIds(pStream, kResult.dead);
	}
}

unsigned int CvGame::landBattleChecksum() const
{
	unsigned int iValue = 0;
	for (std::map<int, LandBattle>::const_iterator it = m_landBattles.begin(); it != m_landBattles.end(); ++it)
	{
		const LandBattle& kBattle = it->second;
		iValue = iValue * 31 + it->first * 17 + kBattle.width + kBattle.rounds * 13;
		for (int iSide = 0; iSide < 2; ++iSide)
		{
			const LandBattleSide& kSide = kBattle.sides[iSide];
			iValue = iValue * 31 + kSide.team * 101 + kBattle.quietRounds + 11 * kBattle.recentLosses[0][iSide] + kBattle.recentLosses[1][iSide];
			for (size_t i = 0; i < kSide.units.size(); ++i)
			{
				const LandBattleUnit& kMember = kSide.units[i];
				std::map<UnitKey, int>::const_iterator itUnit = m_landBattlePlotsByUnit.find(unitKey(kMember.unit));
				if (itUnit != m_landBattlePlotsByUnit.end() && itUnit->second == it->first)
					iValue = iValue * 31 + kMember.unit.eOwner * 101 + kMember.unit.iID * 11 +
						kMember.fought + (kMember.frontLane + 1) * 7 + kMember.fortifiedArcher * 17 + kMember.morale * 23 + kMember.entryMorale * 29 +
						kMember.fortifyCover * 37 + kMember.pinned * 41;
			}
		}
	}
	return iValue;
}
