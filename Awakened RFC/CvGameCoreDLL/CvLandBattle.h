#pragma once

#include "CvEnums.h"

enum BattleWeapon
{
	MELEE_WEAPON,
	BOW_WEAPON,
	MOUNTED_BOW_WEAPON,
	GUN_WEAPON,
	SIEGE_WEAPON,
	VEHICLE_WEAPON
};

struct LandCombatProfile
{
	int attack, armor, penetration, accuracy, cover, reach;
	BattleWeapon weapon;
	int cityCover, woodsAttack, openAccuracy, mountedAttack, cityAttack;
};

class CvUnit;
const LandCombatProfile* getLandCombatProfile(UnitTypes eUnit);
LandCombatProfile getLandCombatProfile(const CvUnit& kUnit);
bool isLandBattleWidthTech(TechTypes eTech);

bool canTrainPromotion(PromotionTypes ePromotion, UnitTypes eUnit);
bool usesUnitTrainingTree(UnitTypes eUnit);
bool isUnitTrainingPromotion(PromotionTypes ePromotion);
bool meetsTrainingRequirements(const CvUnit& kUnit, PromotionTypes ePromotion);

struct TrainingModelVariant
{
    int index;
    const char* suffix;
    const char* animation;
};

const TrainingModelVariant* trainingModelVariant(const CvUnit& kUnit);
int trainingPromotionValue(PromotionTypes ePromotion);
CvWString trainingPromotionHelp(PromotionTypes ePromotion, bool& bReplaceStockHelp);
CvWString trainingPromotionCountedPrerequisites(PromotionTypes ePromotion);
CvWString trainingPromotionExclusion(PromotionTypes ePromotion);
CvWString plotAttackPromotionHelp(PromotionTypes ePromotion);
