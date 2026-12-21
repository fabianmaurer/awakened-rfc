# Land Combat Concept

## Goal

Give weapons distinct roles through damage, armor, cover, and reach. A
weapon's attack determines the damage it can deal. A target's protection
determines how much of that damage it takes. These rules apply to both sides
of a battle.

This is the next combat design. See [Gameplay](Gameplay.en.md#land-battles)
for the installed rules. The numbers below are starting points for simulation.

## Battle formation

- Keep battles on one tile. Both armies deploy automatically and fight in the
  same round. Reserves fill vacancies, and stacks can reinforce by entering the
  battle tile. The formations keep their opening facing as reinforcements
  arrive. Retreat remains automatic.
  Figures appear in their assigned slots from the front rank back and use
  their fortified stance between attacks. Health bars and floating damage
  follow each deployed figure's formation slot. Small civilization banners
  mark the two sides of the battlefield.
- Each army starts with three standard lanes. Iron Working, Feudalism,
  Military Tradition, and Military Science each add one lane for
  the team that knows the technology, up to seven standard lanes. Rough
  terrain and promotion-specific lanes still apply. City battles use
  narrower frontage and have no extra wing slots.
  With city defenses at zero, the city still has a moderately narrower front
  and provides no city cover.
  Cavalry and fortified-archer wing rules still apply in eligible field battles.
- Use three rows. Keep melee infantry at the center of the front line.
  Ranged units prefer the screened second row and can use open front-line
  slots if they can reach a target. An all-ranged force fills the front
  row. Gunpowder infantry can hold the front or fire from the second row
  on either side. Each regular front-line unit screens one unit per
  support row. Siege has separate third-row slots, which long-reach
  archers can also use.
- Keep reserves out of the fighting and out of the formation display. Deploy
  units only where they can reach a target. Keep rows centered and use the same
  fixed model scale on both sides, sized for the widest formation.
- Battle tiles cannot be worked or entered by unrelated teams. A city pauses
  growth and production while its tile is contested.

For deployment priority, start with attack, armor, and penetration added
together and scale that rating by wounds. Apply it within each formation
role and keep the existing rules for holding a lane. This initial rating
is separate from the proposed matchup-aware strength bar.

### City frontage and cover

Use the remaining city defense percentage at the start of each round.
Width is a fraction of each side's field width, rounded down to at least two
lanes. City cover applies to defending ranged units.

| Remaining city defense | Fraction of field width | City cover |
|---|---:|---:|
| 0% | 75% | 0 |
| 1–39% | 60% | +1 |
| 40% or more | 50% | +2 |

For example, a six-lane field army can use three lanes against intact
defenses and four after the defenses fall. Update width and cover at the
next deployment, including when siege weapons bombard during a battle.

A rifle garrison four units strong can field two front-line and two
second-row rifle units across a two-lane city front.

## Damage and protection

Resolve each strike independently. Attack, armor, and penetration use whole
combat points. One combat point equals 4 HP of damage. Listed ranged attack
is the damage at zero net accuracy against an unarmored target. Subtract armor
directly from that listed value. Unit health and morale retain their scales.

```text
remaining armor = max(0, target armor - weapon penetration)
damage after armor = max(0, attack × damage roll - remaining armor)
melee damage in HP = damage after armor × 4
ranged damage in HP = damage after armor × 4 × 2 × effectiveness(accuracy - cover)
```

Roll 75–125% for melee and 65–135% for ranged fire before subtracting
armor. A strong roll can get through armor that would absorb an average hit.
Apply percentage damage reductions after armor. Cover, reduced output in
melee, and partial counters reduce the damage that gets through. For example,
an Archer with 4 attack loses three quarters of its damage against 3 armor.
The remaining point deals 4 HP at zero net accuracy. A hit fully absorbed
by armor stays at zero. Attack bonuses change the base attack before armor.
Keep fractional results through the calculation and round only final HP damage.

**Armor** absorbs damage from melee and projectiles. **Penetration** removes
a flat amount of armor for that attack. Early gunpowder should penetrate
most armor of its era. Modern armor can exceed the combined attack and
penetration of older weapons and take zero damage from them. Later weapons
can have their own higher penetration. Give siege enough penetration to
clear contemporary armor, starting with early siege engines.

**Cover** affects incoming ranged attacks, including gunpowder fire from the
front row. Start most units at zero innate cover. Forest gives +1 cover to
both armies. Remaining city defenses give cover to defending ranged units.
Fortification adds +1 cover after three turns and +2 after five.
These sources add together while the unit holds the prepared position.
Trenches and camouflage can give later infantry more protection. An early
Musketman can have about the same innate protection as an Archer. The Archer
is also screened by the formation when it fires from a support row.

Use terrain cover, frontage, and reach as the battlefield terrain effects.
Retire inherited terrain damage modifiers in these battles. Forest and
jungle reduce cavalry reach by one, and swamp by two, to a minimum of one.
Successful cavalry attacks still deal full damage in either terrain.

| Accuracy minus cover | −3 | −2 | −1 | 0 | +1 | +2 | +3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Multiplier relative to zero net accuracy | 40% | 50% | 67% | 100% | 133% | 150% | 160% |

For the underlying effectiveness at net accuracy `n ≥ 0`, use
`(n + 1) / (n + 2)`. Below zero, use `1 / (2 − n)`. Double that value
to get the multiplier in the table. A round represents many shots.

## Initial unit values

| Unit | Base attack | Armor | Penetration | Accuracy |
|---|---:|---:|---:|---:|
| Warrior | 2 | 0 | 0 | — |
| Light Spearman | 3 | 1 | 0 | — |
| Spearman | 3 | 2 | 0 | — |
| Pikeman | 4 | 2 | 0 | — |
| Axeman | 5 | 0 | 1 | — |
| Swordsman | 6 | 2 | 0 | — |
| Heavy Swordsman | 7 | 3 | 0 | — |
| Maceman | 7 | 0 | 2 | — |
| Chariot | 5 | 0 | 0 | — |
| Light Cavalry | 5 | 0 | 0 | — |
| Knight | 7 | 1 | 0 | — |
| Archer | 3 ranged | 0 | 0 | 0 |
| Longbowman | 4 ranged | 0 | 1 | 0 |
| Crossbowman | 4 ranged | 0 | 2 | 0 |
| Musketman | 5 ranged | 0 | 6 | +1 |
| Rifleman | 6 ranged | 0 | 8 | +1 |
| Catapult | 3 ranged | 0 | 6 | −1 |
| Trebuchet | 2 ranged | 0 | 6 | 0 |
| Horse Archer | 4 ranged | 0 | 0 | 0 |
| Keshik | 4 ranged | 0 | 1 | +1 |
| Tank | 7 ranged | 16 | 11 | 0 |
| Modern Armor | 10 ranged | 27 | 21 | +1 |
| Autonomous Tank | 13 ranged | 36 | 28 | +2 |

The DLL defines attack, armour, penetration, accuracy, cover, reach, and
weapon role for each land combat unit. Later infantry gains innate cover
and later vehicle guns gain the penetration needed to fight contemporary
armour. Vehicles retain gun penetration in close combat and deal half
damage there. Trebuchets have lower field attack than Catapults and retain
their city bombardment role.

Give melee units at most one of armor and penetration. The Axeman's 1
penetration replaces its +50% bonus against melee. An Axeman deals 16 HP to
a Spearman and takes 12 HP in return. Spearmen's armor gives them an edge
against Warriors in melee and halves ordinary bow damage.

A Heavy Swordsman deals 28 HP per base strike to a Maceman and
takes 24 HP in return. The Maceman costs less and takes more damage from
arrows and comparable flank attacks because it has 0 armor.

At zero net accuracy, Archers deal 16 HP to unarmored units, 8 to Spearmen
and Swordsmen, and 4 to Heavy Swordsmen. Against Heavy Swordsmen, Longbowmen
deal 8 HP and Crossbowmen deal 12. Bows and early muskets deal zero damage
to tanks with the draft armor.

Knights and Swordsmen each deal 20 base HP in a head-on exchange before
modifiers. Knights have less armor and rely on finding flanking routes and
attacking vulnerable targets. Double Spearman and Pikeman attack before
armor when striking cavalry. Spearmen and Knights trade 20 HP head-on.
Spearmen deal 24 HP to Chariots and take 12 HP in return. Pikemen deal
28 HP to Knights and take 20 HP in return.

Use the same base ranged attack for arrows and bolts, including mounted
archers. Longbowmen gain one reach and one penetration. Crossbowmen gain
two penetration. Start with
ordinary accuracy for Crossbowmen so their advantage comes from shooting
armored targets. Keep Swordsmen's city traits as +10% attack while assaulting
and +10% armor while defending a city. Use weapon penetration only for the
corresponding weapon. Archery units use their listed ranged attack as
their melee base. Gunpowder and siege use twice their listed ranged attack.
Melee responses use zero weapon penetration. Apply the half- or quarter-damage
modifier after armor. Siege crews forced into melee use quarter damage after
armor. Archery units use the shared rules for hills and cities.

Promotions can modify attack, armor, penetration, cover, accuracy, and reach.
Some can combine bonuses and penalties. Examples include +1 accuracy for
Marksman, +1 cover while fortified for Entrenchment, and extra armor at the
cost of one reach for cavalry. Crossbow promotions can increase
penetration.

Map existing general combat bonuses to base attack. Apply City Raider to
attack and City Garrison to armor on the appropriate side of a city battle.
Drill adds reach for eligible ranged units and cavalry. Terrain training
continues to affect deployment on its terrain. Cover and reach take over
from the old fortification and terrain strength bonuses.

## Reach and targets

A ranged unit can shoot straight ahead into the enemy front from the second
row at zero reach. Each extra row of depth costs 2 reach. Each lane sideways
costs 1. Use the same budget for both. Start Archers and Crossbowmen at zero
reach and Longbowmen at one. Drill can extend their reach.

| Shot | Reach required |
|---|---:|
| Second row to front, same lane | 0 |
| Second row to front, adjacent lane | 1 |
| Second row to second row, same lane | 2 |
| Third row to front, same lane | 2 |
| Second row to second row, adjacent lane | 3 |
| Third row to second row, same lane | 4 |

A unit can target an exposed support unit even when an armored unit stands
in front of it. Use the support unit's own armor and cover.

Horse Archers, Keshiks, Camel Archers, and Numidian Cavalry can take
available open-ground wings on either side. On open ground they can shoot
one additional lane sideways and gain one cover while unpinned. The lateral
bonus buys no extra row depth or approach distance. They fire from the first
two rows and deal one-quarter damage in melee, halved again if they already
fired in the round. Hills, woods, marshes, and cities prevent this wing
deployment and remove the mobile cover and lateral bonus.

Regular melee infantry have a fixed reach of 1. Prefer the enemy directly
ahead, then a legal opponent one lane inward on the front. With no valid
front-row target, infantry can strike directly ahead into the enemy second
row. The special second-row attacks of Samurai and infantry with Supporting Ranks remain separate abilities.

Melee cavalry reach is the maximum number of steps it can take through the
battle formation to reach a target. Each step moves one lane or one row and
includes the final step onto the target. The route can cross empty slots,
friendly units, and severely wounded enemies. A healthy enemy can be the
target and blocks passage beyond it. Start with 25% HP or less as the
threshold for a severely wounded enemy.

Reach 2 can get to the second row in the same lane if the front slot is
empty or its occupant is severely wounded. Going around an intact front
takes an open route within the available lanes and enough reach to use it.
Check routes against the post-volley formation when melee attacks are
committed. Opening a gap during melee makes it available in the next round.
The route determines attack eligibility and leaves the cavalry in its
formation slot. Cavalry chooses opportunistically among reachable enemies,
using expected useful damage and threats to the friendly line as the starting
criteria, as with ranged targeting. Double the score for the front-line
enemy directly ahead. Returning that unit's attack can reduce the cavalry's
own morale loss. A vulnerable enemy to the side or rear can still score higher.

Siege bombards city defenses and fires from the third row into the opposing
front. Gunpowder infantry and Mechanized Infantry can fill vacant front
slots to screen artillery. Each such unit opens one third-row slot for
siege. During approach, the remaining gap must be within the engine's reach.
Most siege engines have reach 1. Trebuchets have reach 3 and can fire from
the opening gap. Siege reach does not limit lateral targeting.
Shots can scatter one lane in either direction. At 0 accuracy, the chance is
20% per side, reduced by 5 percentage points per side for each point of accuracy.
Specific masteries unlock splash to neighboring lanes at the impact. Resolve it
separately against each adjacent target's armor and cover, then apply the
mastery's damage share. Combined splash can leave a unit at 1 HP. Direct hits
can kill.

Pick ranged targets at the start of each volley. Estimate HP damage for each reachable
target after armor and cover. Discount damage beyond the target's remaining
HP, accounting for fire already assigned to that target. For an enemy front
liner, use `1.5 + max(0, enemy HP − friendly HP) / 100` as the damage
weight. Treat an empty friendly lane as zero HP. This gives front-line
targets some priority whenever they can still take meaningful damage.
Exposed support remains a good target behind heavy armor or when a shot
would waste damage on a front-liner.

In the [targeting comparison](../testing/assess_land_battle.py), expected
damage won 63.5% against front-first targeting. Adding the weak-lane bonus
won 64.5% against front-first and 53.3% against expected damage alone.
Each comparison covered 11,000 battles across 11 scenarios with the policies
swapped between armies. When retested with flat armor and separate phases,
the original scoring rule made cover for archers backfire by drawing the
enemy's shots toward the front line. With the 1.5 base front weight, an
equal attacking army won 4 of 250 deep-fire duels against covered defenders,
down from 246 with the old weight. Keep target selection deterministic for now.
Occasional command errors can be considered after the base rule is settled.

## Round order

### Approach phase

Start a battle with three empty rows between the armies.
Each empty row adds one point to the ranged reach cost. At each gap, both
sides commit at most one shot per eligible ranged unit, then apply damage
and check morale together. Each advancing army closes by one row and
gives up any prepared cover. Defenders in cities or with fortified units
hold position by default and keep their cover.

Survivors keep their slots until contact. Losses and morale carry into
the first normal round, when reserves can fill gaps. Approach steps grant
no morale recovery.

The Agincourt scenario starts with the English holding position and their
Longbowmen at Drill II. They fired 16 approach shots on average, compared
with 8 at Drill I. With one penetration the English won 158 of 400 runs
against the full French lineup. At immediate contact they won none.
Run the comparison with
`python -B testing/simulate_historical_battles.py --agincourt-approach`.

### Combat phases at contact

1. **Volley.** Both armies commit their ranged attacks before either takes
   damage. Apply both volleys and check each unit's morale before melee.
   Survivors able to fight keep their slots. An empty front can expose the
   second row this melee phase. Reserves and reinforcements fill gaps at the
   start of the next round. Use ordinary deployment priority and leave
   proactive morale-based rotation out of the first version.
2. **Melee.** Surviving melee combatants each choose one primary target from
   the post-volley formation. A regular melee unit can also deal half damage
   to one different enemy that committed a flanking attack against it. An
   enemy's presence in flanking reach is insufficient to trigger a counter.
   If several enemies flank it, counter the one expected to deal the most
   damage, then the nearest, then break ties in stable unit order. A
   committed attack brings the flanker into contact and permits the counter
   from outside the defender's ordinary reach. Determine counters from
   the committed primary attacks. Commit all strikes before
   applying any melee damage. Combatants deliver their committed strikes even
   if killed in the same phase, and overkill stays on the original target.
3. **Ranged units in contact.** A ranged unit deals half damage in melee after
   armor. If it already fired this round and is attacked in melee, it can
   respond to one attacker at quarter damage after armor. That response is
   its only melee strike this round, including when extra enemies flank it.
   Any committed melee attack can pin a ranged unit even at zero damage.
   At least one melee attacker must finish the phase alive and unbroken.
   Killing or breaking the attacker clears its contact, including when
   another friendly unit does it. A pinned ranged unit that remains deployed
   skips its next volley and uses its melee attack if it has contact. A full
   round in reserve clears the pin. Horse Archers and Keshiks are immune to
   pinning and can fire in the next volley if their morale holds.

### Game-turn cadence and playback

At the game-turn boundary, resolve up to three combat rounds per battle.
The opening batch starts with the approach steps. End the batch as soon
as a side withdraws, routs, or is destroyed. Both sides can reinforce
between batches by moving onto the battle tile.

Record each phase, the attacking units, actual damage, and the placements
for each deployment as the synchronized game logic resolves the battle.
For participating players, zoom to the initial formation. On the opening
turn, show each approach step before the first fire phase. Then show fire,
shock, and the reformed ranks for each round. Each step lasts one second.
Units that attack start their clips in a shuffled, staggered order within each attack phase.
Each floating damage number appears near the estimated impact of the strongest hit on that unit.
Damage numbers float above units and the strength bar updates during the
attack phase. End a decisive battle on its outcome and return
the camera to its original tile. Keep the units at the battlefield through
the result, then remove casualties and move the armies. Multiplayer uses
shared turn slices for the phase timings and final movement. Skipping
playback on one client leaves that timing intact for the other players.

## Battle strength bar

Show one horizontal **Strength** bar split between the two sides. Use each
side's color and name. A yellow 40% segment for Egypt and a red 60% segment
for Britain means Egypt has 40% of the combined estimated fighting strength.
Calculate this from the troops and positions currently known at the tile.

Start with a rating based on each unit's combat stats and the enemy it
faces. Scale it by remaining HP and by morale relative to the morale the
unit entered with, capped at full readiness. A wounded unit starts with
less strength because of its HP. Using morale relative to its entry value counts the existing wound once.
Morale losses, rallying, and reserves recovering can then move the bar
during the fight.

Count units in action at full deployment weight and eligible reserves at
a lower weight. Frontage and reach limit who can contribute immediately.
Deaths and permanent morale breaks remove a unit's contribution.
Reinforcements count when they join. Tune the combat stat weights and
the reserve discount against the simulator lineups.

The prototype trace starts with attack + armor + penetration and counts
eligible reserves at 50% weight. Run
`python -B testing/assess_army_retreats.py --strength-demo --seed 33001`
for a sample of the split before contact and after each round.

Use the same estimate for the attack preview and the live battle. Refresh
it after the approach and combat phases, and when reinforcements arrive.
An example split is 40/60 → 30/70 → 45/55 → 20/80. When the battle ends,
show the result beside the last split. An orderly withdrawal can end at
20/80, and a rout can leave the losing side with almost no fighting power.
The battle's retreat rules determine the result.

## Morale and casualties

Defeated armies can retreat along a safe route. Reserves and wounded units
can survive a defeat. A surrounded army can be lost when no route is
available.

### Unit morale

Units enter with morale equal to their remaining HP. Barbarians start at
90% of that value, rounded down, with a minimum of 1. At 60 HP, a regular
unit starts with 60 morale and a barbarian starts with 54. Reinforcements
use the same rule when they join.

Multiply actual HP damage by 1.70 after subtracting half the damage the
unit dealt back to that same opponent in the same phase. Compare damage
per opposing pair and apply the result to the unit that took the hit.
Clamp morale loss to zero for each exchange. A flank that receives no
counter causes more pressure than an equally damaging strike in a two-way
exchange. Shots that barely get through armor or cover cause little pressure.
A fraction of each morale loss also applies to neighboring friendly units.
Neighbors are deployed friendly units one lane or one row away. Apply
spillover once from direct morale changes. Reserves have no formation slots.

Units regain morale each turn. Reserves can recover while other units fight,
and promotions can increase a unit's recovery rate. Morale recovery leaves
HP unchanged. Start with a cap of 100 morale and apply recovery once at
the end of each round for unbroken units. Destroying an enemy restores
morale to the unit that dealt the most actual HP damage to it that phase.
Break credit ties in stable unit order. A fraction of the gain goes to the
credited unit's neighbors. A morale break alone earns no reward.

Share a victim's actual HP loss among simultaneous damaging hits in
proportion to their damage. Calculate morale losses and kill gains from the
same phase and apply the net result before checking for breaks. A kill can
keep a surviving unit fighting if the gain keeps its morale above zero.
Previously broken units stay out of combat.

Check unit morale after each phase. A surviving unit at zero morale leaves
the formation for the rest of the battle. Ordinary reserves can recover
and return to the line. Broken units stay out even if their side has more
rounds to fight. If their army loses, they retreat with its other survivors. If it
wins, they remain on the battle tile.

### Army retreats

- **Orderly withdrawal.** High casualties force the army to give up the
  fight when its recent exchanges give it little reason to stay. Survivors
  withdraw together to one safe tile.
- **Rout.** Widespread morale collapse breaks the army's cohesion at any
  casualty level. Survivors scatter toward randomly chosen safe retreat
  destinations.

When exactly one side routs or withdraws under pressure, its opponent can
strike once before the retreat. Each unbroken, deployed melee cavalry unit
or unpinned ranged unit other than siege can make one half-strength attack
against a reachable retreating unit. Cavalry cannot pursue into a city.
These hits cause HP damage and leave the retreat decision and morale intact.

If both retreat conditions are met for one army, resolve a rout. Include
unbroken reserves when counting surviving units. If both armies meet a
retreat condition in the same phase, resolve each retreat separately. The
tile stays under its current owner's control. If both casualty scores
reach 55%, neither side qualifies for an individual retreat, and neither
has a clear damage advantage, both withdraw in good order. If two consecutive rounds pass with no HP damage
and no fresh reinforcements, end the assault. The attackers withdraw
together and the defenders hold the tile.

Search up to three map tiles for safe paths. Exclude impassable terrain,
illegal borders, and tiles with enemy units or an active battle. Use a
single destination for an orderly withdrawal whenever the survivors can
all reach one. Otherwise send the largest compatible group together and
repeat with the remaining units. Prefer friendly destinations and then
shorter routes when groups are the same size. In a rout, choose randomly
among safe destinations in the preferred territory class within one step
of the closest option. Units assigned to the same tile regroup there.
Survivors with no safe route are lost.

#### Starting retreat rules from the simulator

At the end of a round, test for orderly withdrawal at a 45% casualty score
and a disadvantage of at least 10 percentage points compared with the
opponent. Count each dead unit as one casualty and each living unit at
25% HP or less as 0.35 casualties. Divide by all units committed so far,
including reinforcements.

Defer orderly withdrawal when the opponent's recent HP loss share is at
least 20% higher. For each of the last two completed rounds, divide
actual HP lost by the fighting HP available at the start of that round,
including unbroken reserves. Compare the two sides' totals. Use the first
round alone until there are two. This safeguard does not block routs.

Test for a rout after each phase. Start at
60% of surviving units broken in field armies and 75% in city garrisons.

In 250 trials each across 13 matchups, crediting severe wounds reduced
one-sided stack wipes from 853 to 359 compared with counting deaths alone.
Orderly withdrawals still averaged 46% of the withdrawing army killed.
Reducing the rout threshold to 50% made an unfortified garrison rout without
a death in 118 of 250 trials, compared with none at 60%. The same threshold
change had little effect on evenly matched infantry.

The early simulator applied a 5% rout-loss chance to each cohesive survivor
and a 25% chance to each broken survivor. That projected roughly 21% losses among
survivors of one-sided routs. Scatter the remaining units among legal escape
routes. With one valid destination, send the survivors there. Local combat
simulations can estimate the losses. The map determines available routes.

Early trials used 1.35 morale loss per net HP. In a later comparison, the mutual withdrawal rule cut one-sided stack wipes from
104 to 73 across 2,100 trials. The tested morale-based rotation made only
15 swaps across the same trials. Synthetic escape checks covered common,
split, and blocked destinations. Map passability still needs validation.
Rerun the same matchups and seeds with the current profiles using
`python -B testing/assess_army_retreats.py --decisions --trials 150 --seed 15001`.
The recorded outcomes predate the integer profiles and direct ranged armor
subtraction.

### City garrisons

City battles should put the garrison and assault force at greater risk.
Under the current 18-point baseline morale drain, 71% of defeated garrisons
in the three-Spearman assault on three Warriors and three Archers lost no
units at zero city defense, compared with 40% in the field. Lowering the city
defenders' baseline to 16 barely changed casualties. Lowering it to 12
mostly made the garrison more likely to win.

Use the higher garrison rout threshold and resolve withdrawals at the end of
the usual round. At 40% city defense, raising the threshold from 60% to 75%
reduced defeats without a defender death from 105 to 73 in 150 runs. The
tested last stand delayed those routs and left the casualty count unchanged.
Forcing an extra round after an orderly withdrawal caused 20 one-sided
wipes in 150 even city fights, up from zero. Leave the last stand out.

In the Rorke's Drift lineup, increasing gunpowder melee effectiveness from
50% to 75% still gave the garrison zero wins out of 400. On even ground it
made Musketeers beat equal numbers of Spearmen in 3.44 rounds on average
instead of 5.05. Keep 50% as the general starting value.

A prepared-position experiment let fully fortified defenders keep their
volley while city defenses stood and cut incoming melee damage by 10%.
This gave the garrison 236 wins out of 400 against the mixed assault and
222 against an all-spear assault. Test this exception across other city
and field lineups before adopting it.

## Unit catalogue assessment

The current rules create meaningful choices around screening, terrain and
reach. Balance is uneven across replacements and breaks down at the upper
end of the armor scale.

Before siege gained approach fire, the standalone simulator screened 71 trainable land combat units over 48
side-swapped battles per matchup on each of three battlefields. Focused
matchups used 320 battles per battlefield. The scores below count a mutual
disengagement as half a win. City comparisons use 40% effective defense.

| Finding | Simulator evidence |
| --- | --- |
| Early counters create distinct roles | Three Spearmen beat three Chariots in every field trial. Three Axemen beat three Spearmen in every field trial. In otherwise identical mixed forces, the Chariot reinforcement scored 5.5% against the Spearman reinforcement in the open and 1.6% in forest. |
| Terrain changes the value of some units | In the catalogue screen, the Camel Archer scored 56% against Knights on open ground, 3% in forest and 64% in a city. Crossbowmen scored 25%, 53% and 60% against Longbowmen in the same three settings. |
| Several unique replacements are lopsided | In their mixed lineups, the Phalanx and Skirmisher scored 100% in the open and in forest against their respective class defaults at the same cost. The Impi scored 0% in those settings against Spearmen. In a separate five-unit field matchup, Oromo Warriors won every battle against Musketmen before shock and scored 96% even after the Musketmen received Drill II. Movement and campaign utility matter for interpreting these comparisons. |
| Trebuchets have a weak combat niche | At the same unit count, Catapults scored 61% against Trebuchets in the open and 42% in the city. At the same siege production cost, Catapults scored 100% and 88% respectively. Between-round bombardment was outside the comparison. |
| Modern and future armor leave too little room for counters | Three Modern Armor beat six AT Infantry at equal cost in every trial on all three battlefields. Three Autonomous Tanks beat four Autonomous Combat Vehicles (1,260 vs. 1,280 production) in every trial. Six AT Infantry beat four ordinary Tanks at equal cost in every open and forest trial, so the AT role works against the earlier armor class. |

Those runs preceded the gunpowder screening change. Infantry and
Mechanized Infantry can now fill vacant front slots to let accompanying
artillery fire. Reassess late combined arms with this formation rule.

The screen holds the map and production context fixed. Resource and tech
timing, the value of movement, air and naval support, bombardment, and the
ability to retreat on the actual map remain campaign questions. Reproduction
commands and scenario inputs are in [the simulator guide](../testing/README.md).

### Original prototype results for the new units

Each comparison used 320 battles per battlefield, split evenly between attack
directions. These comparisons used the draft costs, before the new research
branches and the reduction in Light Cavalry's production cost from 50 to 40.

| Unit | Simulator profile and role | Balance result |
| --- | --- | --- |
| Light Spearman | 25 production, Hunting and no metal requirement. Keeps the Spearman's doubled melee attack against mounted units and drops from 2 armor to 1. | Three Light Spearmen swept three Chariots and three Light Cavalry on all three battlefields. Seven Light Spearmen lost every battle to five regular Spearmen at equal cost. This gives metal-poor armies a cavalry counter and preserves the regular Spearman's value. |
| Light Cavalry | 50 production, Horseback Riding and horses. The Chariot's 5 attack and 0 armor, with base reach 3 instead of 2. This models agility through combat reach. The Horse Archer keeps its mounted bow role as the proposed steppe replacement. | Two Light Cavalry scored 51% against two Chariots in otherwise identical open-field armies despite costing 40 more. Both lost to the archer lineup, but Light Cavalry cut the open-ground surviving-HP deficit from 40 to 13 percentage points. At equal cost against Horse Archers, Light Cavalry scored 28% in the open and at most 1% in forest or a city. The added reach has a niche, while a price of 50 looks high for the tested battles. |
| Heavy Swordsman | 90 production, Feudalism and iron. Has 7 attack and 3 armor, and inherits the Swordsman's city modifiers. | Scored 80% in field duels against Macemen and 5% in the open against Musketmen. Macemen remain effective in numbers. With otherwise identical Crossbowman support, four Heavy Swordsmen scored 72% in the open and 48% in forest against five Macemen at nearly equal cost. |

Both Heavy Swordsmen and Knights have 7 attack. Heavy Swordsmen have 3
armor and the current Knight has 1. A shield-trained Knight supplies the
intended one-point armor gap and lowers the Heavy Swordsman's open-field
duel score from 99% to 88%. With Crossbowmen on both sides, Heavy Swordsmen
scored 100% against ordinary Knights in the open and forest at equal cost.

At equal production in the mounted comparison, three Light Cavalry
scored 0.2% against five Chariots in the open with the same Swordsman
screen. The higher price needs a larger battlefield benefit or a campaign
advantage that the simulator does not price.

At equal total production, adding two Catapults to the Maceman line lowered
the Heavy Swordsman's score to 69% in the open, 28% in forest, and 39% in the
city. Four Catapults lowered the open score to 22% at a higher army cost.
Crossbow reinforcements also worked well in forest in the tested lineup.
Catapults are a credible medieval counter when screened and fielded in
numbers. Musket support was more decisive, cutting the Heavy Swordsman's
score to 0% in the open and forest.

## Further simulator comparisons

- Tune attack, armor, and penetration across eras. Include unarmored infantry
  under arrow fire, Axemen against Spearmen, bows and crossbows against an
  armored front, and old weapons against tanks.
- Recheck city width and cover against the full unit roster and siege tools.
  Check forest cover and fortification alongside the mapped legacy bonuses.
- Compare reach and penetration on both full and thinning fronts. In
  particular, check how often a Longbowman can use the extra reach in a
  narrow city fight and how often crossbows get valuable armored targets.
- Test cavalry against intact lines, wounded front-liners, and open wings.
  Use these cases to tune the HP threshold for riding through a weak slot.
- Compare riflemen against a lightly armored charge, an armored force that
  survives the volley, and other riflemen. Track pre-contact routs and how
  long ranged units stay tied up in melee after contact.
- Recheck how wounded units rotate and how ranged units fight in close combat. Verify
  that attacks still deal zero damage when armor absorbs the full hit. Include
  exchanges with partial retaliation, uncountered flanks, and few or no
  damaging attacks when testing morale.
- Tune morale loss, reciprocal damage, recovery, and spillover across a
  wider range of stack sizes. Check that regular reserves can stabilize a
  line after units break and that reinforcing a narrow front cannot stall
  a battle indefinitely.
