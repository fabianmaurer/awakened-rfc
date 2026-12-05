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
};

class CvUnit;
const LandCombatProfile* getLandCombatProfile(UnitTypes eUnit);
LandCombatProfile getLandCombatProfile(const CvUnit& kUnit);
bool isLandBattleWidthTech(TechTypes eTech);

bool canTrainPromotion(PromotionTypes ePromotion, UnitTypes eUnit);
int trainingPromotionValue(PromotionTypes ePromotion);
CvWString trainingPromotionHelp(PromotionTypes ePromotion);
