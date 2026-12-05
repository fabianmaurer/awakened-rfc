# Unit training and military mastery

Combat units first earn Basic Training at 2 XP. It grants +10% combat
strength, applied to attack before armour in land battles. Specializations use
the existing XP thresholds and player modifiers from level two onwards. With
no modifier, the next choices arrive at 5, 10, 17 and 26 XP.

Training belongs to the individual unit. Infantry can learn close assault,
defensive drill or field care. Mounted melee troops can improve their flanking
reach, while bow and gun units can train for accuracy or firing reach. Siege
crews can improve accuracy or city bombardment. Keshiks can learn Steppe
Horsemanship for extra firing accuracy on open ground. Ships and aircraft have
training suited to their domain. Scripted, innate and leader promotions still
use their existing grant paths.

Mastery research teaches a civilization a specific engineering improvement or
shared tactic. The bonus applies to all existing and future units of the listed
type on the team. Each track has as many advances as the design calls for,
from none for Keshiks to three for Catapults. The research tree shows the
current advance by name and lists its effects under the affected unit.

For example, Fire Arrows increases Archer damage against siege and gives it
a 20% chance to deal double firing damage in forest terrain. Catapults can
research better accuracy, faster city bombardment and then splash damage.
Cannons can research Standardized Bores followed by Fragmentation Munition,
which deals 50% splash damage to adjacent enemies at the impact. Siege weapons
without the applicable mastery damage only the impact lane. Scatter remains
possible, with each point of accuracy lowering the total scatter chance by 10
percentage points, down to zero. Splash alone cannot destroy a unit.

Mastery research unlocks with the unit's technology prerequisites. The
first advance uses the unit's era-based cost band, and subsequent advances
cost two and four times that base. Research retires once the civilization's
upgrade successor is technologically available. Completed advances stay
with surviving units of that type. Upgraded units use the advances for
their new type. Scripted starting advances remain available for the Huns,
England and the Ottomans.

Update the track definitions in tools/generate_unit_mastery.py and rerun the
generator when adding or changing a mastery. Rebuild with the legacy toolchain
whenever generated DLL reward data changes.
