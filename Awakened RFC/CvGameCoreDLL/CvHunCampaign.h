#ifndef CvHunCampaign_h
#define CvHunCampaign_h

#include "CvUnit.h"
#include "CvRhyes.h"
#include <cstdio>

namespace HunCampaign
{
    inline bool getOrder(const CvUnit& unit, int& x, int& y)
    {
        if (unit.getOwnerINLINE() != XIONGNU) return false;
        const std::string data = unit.getScriptData();
        static const std::string prefix = "RFCMP_HUN_CAMPAIGN:";
        if (data.compare(0, prefix.size(), prefix) != 0) return false;
        if (std::sscanf(data.c_str() + prefix.size(), "%d:%d", &x, &y) != 2)
            x = y = -1;
        return true;
    }
}

#endif
