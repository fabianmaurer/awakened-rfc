# Unit training and military mastery

Combat units with the generic tree first earn Basic Training at 2 XP. It grants +10% combat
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

Units with a role-specific tree choose from 2 XP. Close variants share a tree
and keep their innate bonuses. The reworked trees have either three two-tier
paths or two three-tier paths. An ultimate
promotion grants several small bonuses and requires two completed two-tier
paths or one completed three-tier path, depending on the tree.
When an upgrade takes a unit into a different tree, it can spend the choices
it earned for the old tree again.

Pikemen can specialize in stopping cavalry or keeping their formation mobile
and fit to fight. Crossbowmen choose between firing drills, protected city
positions and keeping their weapons serviceable. Longbowmen can trade one
point of attack for two points of firing reach with High Arc, or train for
stronger fire at closer range. Galley crews can practice evasive manoeuvres,
train to repel boarders, or improve spotting and stowage.

City and terrain fighting promotions add flat attack in land battles on
the matching plot. The bonus applies to both attackers and defenders.

Warriors choose their own promotions from 2 XP. Face Tattoos adds 50% morale
damage and leads to Tribal Camouflage for +1 cover. Herb Lore adds 5 HP per
turn while healing and leads to Tribal Healer, which adds another 5 HP per turn
for healing units on the tile, including the healer. Only the strongest healer
on the tile contributes this bonus. Bigger Club adds +1 melee attack outside
forests and jungles and leads to Spiked Club for +1 penetration. Simple Shield
adds +1 armour and leads to Arrow Deflection for another +1 armour against
ranged attacks. The club and shield branches are mutually exclusive. Two
second-tier promotions unlock Legendary Warrior for +1 melee attack, +1 cover
and +25% morale damage. Its morale bonus adds to Face Tattoos.

Face Tattoos adds indigo face markings. Tribal Camouflage keeps them and adds
earth-toned tattoos across the Warrior's body. Tattoos, equipment and a healer
bandana can appear together. Simple Shield uses a shield-bearing guard and
combat animation set. Bigger Club uses a smooth hardwood club with a leather
grip and the Axeman's animations. Spiked Club adds flint spikes to the same
weapon. Legendary Warrior adds a short red shoulder cape with a woven gold
border and a bronze clasp. The cape works with face markings, the healer
bandana and every weapon choice.

## Authoring unit promotion paths

Add the unit to `tools/unit_promotion_paths.json`. List closely related variants
in `units` to share a tree. Give each promotion a unique ID, a button, an AI
value, five translated titles and effects using stock XML modifiers, `battle`
modifiers, or both. The generator provides battle-effect text, and stock modifiers
use the game's existing localized tooltips. Use `requires` for a single prerequisite,
`required_count` with `from` for a choice of prerequisites and `exclusive` for
mutually exclusive pairs. The Warrior uses a separate text XML file for its
hand-authored effects.

Run `python tools/generate_unit_promotions.py` to update the generated promotion
XML, localized text and the DLL rule table. Keep existing promotion order and variant numbers
when revising a tree. `--check` verifies the generated files, localized keys,
prerequisites and reachable promotions. Use `--check --check-art` to verify
the required model and animation files as well.

For visual changes, list the model's art definitions and its ordered layers in
the same file. Later promotions in a layer take priority. A model family assigns
stable file numbers to each option in a varying layer, such as face markings,
while fixing the other layers, such as equipment. The DLL derives the model and
animation from those choices. Keep the donor's normal idle for standing units.
Fortified clips belong to the fortified and combat animation events. The art
check rejects promotion KFMs that map normal idle to a fortified clip.
Build the matching NIF and shader NIF files next
to their base paths with the generated suffix. Use a distinct suffix if another
unit shares the same base art. Keep shape construction in the unit's art builder.

The Warrior builder shows how to reuse one painted or skinned base across many
combinations. It bakes body camouflage into the original diffuse texture layout
and preserves its team-colour alpha so both shader paths show the markings.
Run `.venv-art/Scripts/python.exe tools/build_warrior_promotion_art.py`
with local Civ IV assets. Use `--art-tag ART_DEF_UNIT_WARRIOR` and `--variant 2`
to work on one combination. `--check` reads the existing NIFs and checks that
the expected attachments and skinning are present.

Mastery research teaches a civilization an engineering improvement or a
coordinated tactic it can adopt across its army. Promotions represent the
skills a crew or unit develops through its own practice and combat experience.
Mastery bonuses apply to all existing and future units of the listed type on
the team. Each track has as many advances as the design calls for,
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
