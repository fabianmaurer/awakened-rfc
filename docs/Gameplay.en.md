# Awakened RFC — Gameplay guide

**English** | [Deutsch](../README.de.md)

A multiplayer-focused overhaul of **Rhye's and Fall Multiplayer** for
**Civilization IV: Beyond the Sword**. It adds a five-column civic system,
civic-combination stability, advance warnings of civilization spawns, and
country names that reflect the player's government and institutions.

This README describes the gameplay changes implemented in this fork. The
original RFC MP world maps, historical civilization spawns, unique powers,
victory goals, and other inherited systems form the underlying game.

Historical goals are currently disabled for all civilizations. They grant no
rewards or historical victory, and the scoreboard no longer shows goal progress.
Historical objectives described below are inactive.

## Independent city territories (experimental)

New XL games use the first Independent player for all ordinary Independent cities;
the second slot remains defined and reserved. Existing saves are not converted.
Each city can work only tiles inside its own cultural footprint. Overlap belongs
to the nearest city, with founding order breaking ties; cities cannot exchange
workable tiles through citizen allocation. Territory can change as cities grow,
are founded, captured or destroyed.

Hover over a visible Independent tile to see which city controls it. The map
shows the shared faction border. War, technology and resources belong to the
shared player.

## Automatic turn ending

Two toggles beside the end-turn button select mutually exclusive modes. **Auto**
uses the standard behavior: finish unit orders and automatic moves, then end the
turn, but wait for confirmation if no unit moved. **Force** also ends idle turns
without that confirmation or the usual short delay. It still waits for units
needing orders, pending popups and open city screens.

The circular arrow selects Auto; the arrow with an exclamation mark selects Force.
An active button glows green. Click it again for manual turn ending.
Modes apply only to your local player for the current session; loading a game
restores the behavior selected by the normal **Wait at End of Turn** option.
These controls are hidden in hotseat and play-by-email games, which retain manual
confirmation. Multiplayer turn completion uses the normal synchronized command.

## Administration and empire size

Administration replaces stability penalties for city count, foreign territory
and uncontrolled homeland cities. Base capacity is **32 on XL**. Writing and Civil
Service each add **10**, Code of Laws adds **18**, and Printing Press, Constitution,
Radio and Computers each add **20**. Known starting technologies count toward
these bonuses. Rome receives **+35 base capacity** from Imperium Romanum. Civic
and wonder percentages apply to the resulting base.

City effort is `population × (1 + 0.10 × travel time) × (1 + local modifiers)`.
City administration costs round up to one decimal place after all modifiers; national capacity rounds up to whole points. National effort is the sum of the rounded city costs.

Fractional travel times use **one land movement point**, rising to **two with
Horseback Riding**, and current road speeds. Engineering improves roads;
railroads retain their fixed movement cost regardless of courier speed.
Sea travel starts at **0.5 movement points**, rising to **1 with Sailing**, **1.5
with Compass**, **2 with Astronomy**, **3 with Steam Power** and **4 with
Combustion**. The best known technology applies. Each harbor at a sea leg's
coastal transitions doubles its speed, for a maximum multiplier of four.
These speeds affect both administration costs and connection range. Mixed
land/sea routes start from the capital. Open borders and vassal territory allow
passage; troops and blockades are ignored. Ocean travel requires Astronomy.

Connectivity and cost distance are separate. Continuous owned, passable land
has no range limit. Owned towns relay overland sections. Owned harbors relay
sea connections with each section below
**ten reference turns**. Foreign/unowned land consumes section travel time; open
borders do not create an unlimited owned land corridor. A new coastal city may
be an endpoint without a harbor, but only an owned harbor renews a sea connection.
Unconnected sites cannot be settled. Existing or conquered cities become
independent after **10 XL turns or 5 ordinary turns** without reconnection.
The full cost distance keeps increasing; it is no longer capped at ten turns.
If no physical route exists, direct capital travel uses a 100-turn fallback.

The **Governor's Residence** replaces the national Summer Palace. It is
repeatable, costs **200 production and 3 gold per turn**, and requires Code of
Laws, a local courthouse and **four population** to construct. It adds no
national capacity. A city uses the cheaper of direct capital travel or travel
to one residence plus **50% of that residence's direct capital travel**. A
residence city always uses its own residence, including its own discount. The
capital portion never uses another residence, so discounts cannot chain.
Residences do not extend connectivity. Versailles grants national capacity only.

A large **Abandon residence** button appears beneath the city building list.
Confirmation previews national effort and the gold balance after removal,
including upkeep and production-process changes at current settings. There is
no construction refund. Build a replacement before abandoning the old residence
if you want continuous regional coverage.

Overload is `max(0, effort / capacity − 1)`. At 100% overload, city upkeep rises
by 200%, current stability falls by 40 and production falls by 20%. Production
is reduced after bonuses and reaches zero at 500% overload. The stability
contribution disappears immediately when capacity is sufficient again.
City upkeep is **0.5 gold per point of administrative effort** plus the overload surcharge.
Distance, colonies and corporations add no separate upkeep. Buildings reduce
upkeep through their reductions to administrative effort.
City upkeep is suspended during revolution or religious anarchy.

Courthouses, Sacrificial Altars and Ziggurats reduce local effort by 20%; Rathaus
and Delhi's replacement by 30%; Ikhanda by 5%;
Digital Administration by 15%. Reductions add without a hard cap, with normal
building combinations limited to 50%. Pyramids and Great Library give +10%
national capacity each; Versailles gives +15%.

| Category | Capacity |
| --- | --- |
| Government | Tribal System −25%, Throne of Tintir −20%, Settlement Councils −25%; Monarchy, Republic, Dictatorship and Democracy 0%. |
| Legitimacy | Despotism −10%, Theocratic Legitimacy +10%, Plutocracy −10%, Nationalism 0%, Rule of Law +20%. |
| Economy | Self-sufficiency 0%, Slavery 0%, Serfdom +10%, Planned Economy −20%, Market Economy 0%. |
| Military | Warrior Society −10%, Naval Warfare 0%, Feudal Retinues +10%, Professional Army +10%, Conscription −10%. |
| Religion | All 0%; religion changes local effort instead. |

Civilization-specific variants replace the generic value: **Pharaonic Kingship −10%**,
**Divine Kingship 0%**, **Horde −10%**.

State religion reduces effort by 5%, each foreign religion adds 10%. Without a
state religion there is no religious adjustment. Tolerance removes both effects;
State Atheism treats every religion as foreign. God State doubles religion's
administrative effects, loses its production bonus and quarters foreign passive
spread and missionary success chances.

**F1** shows administration, overload effects, stability and a compact city list. Hover over the stability heading or a category name, stars, value or trend arrow to see its breakdown. Category tooltips list signed effects from the last stability calculation, accumulated events and era adjustments. Administration?s stability penalty is included in Expansion. The category ratings are not an additive national stability total.
Administration and its capacity breakdown occupy the left sidebar, with the city
list alongside them and stability below. The maximum-administration tile lists
base capacity, known technology bonuses and active civic and wonder modifiers.
Positive modifiers are green; negative
modifiers are red. The breakdown scrolls when needed.

Non-capital cities may be released as independents. Administrative releases
reset all stored city culture and cause no national city-loss stability shock.
Automatic secession from lost connectivity retains the ordinary city-loss rules.

### Tributary treaties

In diplomacy, a country can offer to become a tributary, including as a peace
term. Each country keeps its own diplomacy, research, treasury, and armies.
The treaty grants reciprocal military access and obliges the hegemon to defend
the tributary against new attacks. Existing wars continue, and the guarantee
does not apply when the tributary starts a war. The pair can go to war once any
active peace treaty expires. War between them ends the tribute treaty.

The country list shows other teams' military power relative to yours, rounded
to one decimal. Stronger teams appear in red and weaker teams in green. You
can always see your tributaries' ratios. Other countries follow demographics
visibility. The tooltip names known protectors.

The tribute type is fixed when signing. A tributary can offer to change it
through diplomacy. AI hegemons weigh their attitude and their need for the new
payment. In peacetime the AI generally requires a hegemon with at least 150% of
the tributary's military power. The tributary's leader can adjust this threshold
and demand better relations. Each reference turn beyond six adds ten percentage
points, with a maximum journey of fourteen turns. Travel uses the fastest route
from a hegemon city to the tributary's capital. Roads, harbors and transport
technologies can shorten it. In wartime, the AI requires at least 125% of its
power and a lead in war success worth a city capture. More independent leaders
can require a larger lead.

All levies are due on the same tenth turn. Two turns before payment, the
tributary sees the quota and how much it could currently deliver. Gold uses
average commerce before sliders. Military tribute accrues one unit per 40
population per collection, with fractional units carried forward.
Field units are selected before city garrisons. Food tribute is 25% of average
base food yield per turn, apportioned by city yield and paid from food stores.
The hegemon's fastest-growing cities receive it first. If the hegemon permits
slavery, the tributary can send one slave per 25 population, rounded up, in
place of that round's regular tribute. This costs local population.

The hegemon sees one total receipt per collection. Once a treaty is 20 turns
old, an AI tributary withholds an affordable payment if it has met the required
power ratio for two consecutive collections. The threshold is based on the
tributary's attitude toward the hegemon: 40% at Furious, 50% at Annoyed, 75% at
Cautious, 90% at Pleased and 100% at Friendly. Falling below the threshold
resets the count.

Refusals and shortfalls worsen relations in proportion to the unpaid share.
The hegemon can keep or cancel the treaty. Fully paid collections gradually
improve relations. Explicit repudiation ends the treaty and costs the
tributary 8 stability during its first 20 turns.

During an active jihad event, administration penalties are suspended: no overload upkeep surcharge, stability loss or
production penalty. The distance-based loss-of-control countdown pauses. The
AI suspends administration-based growth and conquest restrictions and does not
release cities for relief. Effort and capacity remain visible; ordinary rules
resume when the event ends. The connection requirements for settlement still apply. Crusades do not grant
this exemption.

The AI evaluates settlement sites at an early population of three and reserves
some capacity for existing cities' growth. Excessively burdensome sites are
rejected and costly conquest targets receive lower scores. Cities of population
three or more avoid growth when another citizen would exceed capacity. Civic
and state-religion choices account for their actual overload effects.

Road connections prioritize distant, populous cities, the capital and governor residences.
For harbors and governor residences, the AI shortlists geographically
promising locations, then evaluates the best candidate's actual travel-time
and effort savings using the existing route network. At sustained severe overload, the AI may release a suitable peripheral city as
independent, at most once per five reference turns. Capitals, holy cities and
cities with world wonders are protected.

State-religion missionaries can target foreign religions in owned cities.
Missionary demand accounts for these targets; removal weighs administrative
relief against the loss of religious buildings. The AI avoids purges under
Tolerance or State Atheism, in foreign holy cities, and during an advanced
culture-victory strategy. Human automated missionaries do not gain this action.
Religious-purge decisions also weigh happiness changes from religion, lost
building bonuses and religion-related war anger. Relieving existing angry
citizens matters more than adding spare happiness.

These are planning heuristics; their balance has not been validated in-game.

## Apostolic council

Papal State founding is temporarily paused in new games during the Roman
balance review. The rules below describe the mechanic when enabled.

The Apostolic Palace **cannot be constructed**. Once Christianity is present in
the city of Rome at (60,44), the Papal State founding event becomes eligible:

- A Christian owner may cede Rome to a new Papal State or refuse. Refusal gives
  **-2 relations with other Christian nations for 20 XL turns** (10 at Normal
  speed). Repeated refusals refresh this duration rather than stacking the penalty.
- Independent Rome accepts automatically. Barbarian ownership, non-Christian
  ownership, Tolerance and State Atheism prevent the initial Rome event.
- Accepting makes the surviving major owner **Protector of the Holy See**:
  **+2 relations with Christian nations and one extra council vote** while the
  ceded city remains the Papal seat. A non-Christian protector receives its one
  protector vote without ordinary Christian voting weight. Independent hosts
  receive no protector reward. The bonus applies to new ballots; existing ballots
  retain their recorded weights.

The Papal State is a minor state, excluded from normal major-power diplomacy and
victory competition. It cannot train settlers or receive neighboring Crusade
settlements, but retains its seat and chairmanship in the Apostolic council.
A major civilization cannot turn its whole empire into the Papal State.

A newly established Papal State receives the offered city, its own player slot, a capital and
two defensive units. It begins with Monarchy, Theocracy, Holy State and Christianity.
Papal identity is separate from the Independent Crusader States. The leader is
named Pope. Like other minor states, it has no scoreboard entry or ordinary
diplomacy and does not compete for historical victory goals.

Founding, refusal and dissolution are announced as events concerning the Council
of Rome to all living Christian-affiliated nations, including those using Tolerance.
Ancestor Worship receives casual wording, State Religion respectful wording,
Holy State reverent wording, and Tolerance or State Atheism sceptical wording.
Human recipients receive an informational popup and an event-log message.

While the Papal seat belongs to the Papal State, its passable adjacent non-city tiles remain
Papal territory regardless of foreign culture or fort garrisons. Papal culture
cannot claim tiles beyond this area, on land or at sea. The seat itself
cannot suffer cultural revolts or cultural unhappiness. These protections also
apply under Tolerance; the seat can still be lost through military conquest.

The Papal State cannot change its state religion or legitimation civic while it
is not using **Tolerance**. **State Atheism is always unavailable**. Adopting
Tolerance disables the Palace, council voting and all Palace effects, including
cached religious-building yields and the Palace's own commerce/Great Person effects.
Returning to Christian religious rule reactivates them; secularization is reversible.
If the Papal seat is conquered, the Papal State ends immediately and its active
Crusade stops, applying the ordinary Crusade-end peace rules. There is no
recapture grace period. Remaining Papal cities become Independent and its army
is disbanded. The Protector bonus ends and the Pope enters exile.

After **10 XL turns** (5 at Normal speed), a synchronized random Christian city
in Europe is selected for refuge. Europe uses the five European Crusade fronts.
The conqueror's cities and cities already approached in that exile are excluded.
Non-capitals are preferred; capitals are considered only when no eligible
non-capital remains. Any non-barbarian owner of a Christian city can receive an
offer. The owner is asked to cede that specific city; a last-city warning applies.
Independent owners accept automatically. AI major owners accept when Christian
and retaining another city; other AI owners refuse.

Acceptance establishes the new Papal State and Palace in the offered city, with
the same seat protections, Holy See power and Protector reward. Refusal gives the
20-XL-turn diplomatic penalty, and another city is approached after **10 XL turns**.
Several nations' penalties can overlap; accepting clears the accepting owner's
penalty without clearing other nations' penalties. Lost ownership or Christianity
invalidates an unanswered offer without a penalty, followed by the same wait.
If no eligible city remains, the Pope stays in exile and checks again after the
wait; previously approached sites stay excluded until a new exile begins.
Initial founding remains confined to Rome, and refuge never resumes an ended
Crusade. A new campaign requires a new council vote.

The delays scale with game speed through `AP_PAPAL_EXILE_WAIT_TURNS`,
`AP_PAPAL_RETRY_TURNS` and `AP_PAPAL_REFUSAL_TURNS` in `GlobalDefines.xml`.

Every founding or restoration starts the Papal AI with a strong preference for
**Theocracy and Holy State**, and against Tolerance and Ancestor Worship. Once the
world reaches the **Modern era**, this preference fades to zero over **30 turns
at Normal speed**, scaled to game speed. A modern-era restoration renews the full
preference and restarts the fade. This AI preference adds no civic restrictions
to human players beyond the existing Papal rules.

The Papal unique power, **The Power of the Holy See**, is active while the Papal
State controls an active Apostolic Palace. The seat gains **+2 base gold per foreign
city containing Christianity**, regardless of that city's owner's state religion;
the seat's gold modifiers amplify this income. Papal cities containing Christianity
receive **+50% city defense**, reduced normally by bombardment. These bonuses
stop when the Palace is inactive, including under Tolerance or after losing the seat,
and return when it reactivates. They apply to the Papal State,
at its current seat, including refuge cities.

Nations with Christianity as their state religion participate in council votes.
A non-Christian Protector also receives its single protector vote.
The Papal State chairs the council. The UN retains its existing rules.

The first council session opens at the later of three turns after founding or
restoration and ten turns after the scenario starts.
Later councils occur about every 30 turns, scaled to game speed, with no overlapping
ballots. Capital distance from the Palace gives a courier delay of 1 turn below
12 tiles, 2 below 24, and 3 beyond that. Ballots close 3 turns after the last
scheduled delivery. Christian-population vote weights are fixed at opening and used for both the
result totals and the rounded Yes/No/Abstain percentages shown in the result popup;
uncast ballots become abstentions. The main interface displays vote weights,
nation counts, cast/total votes and green/charcoal/red/light-gray segments for
Yes/Abstain/No/outstanding. All participating nations see the same live tally.

| Resolution | Binding effect | Threshold |
| --- | --- | --- |
| Crusade | All members join a regional campaign against all non-Christian nations with cities in the region, including Independents and required allies. Coalition peace, temporary military passage and a shared peace lock apply until the event ends. Regional combat victories earn 25 gold, up to 10 rewards per nation. | At least two-thirds of all vote weight |
| Holy League | Mutual defensive pacts, following normal cancellation/war rules; unavailable if a member cannot join. | At least two-thirds of all vote weight |
| Truce of God | Immediate peace between the named member and every other member; future wars remain possible. | More than half of all vote weight |
| Pilgrimage Charter | Mutual open borders and removal of bilateral trade embargoes; normal cancellation rules. | More Yes than No |
| Relief Tithe | All except the poorest member transfer 10% of their current treasury to that member. Requires a 100-gold treasury gap and at least one treasury of 100. Ties favor the lowest player number. | More than half of all vote weight |
| College of Christendom | Each member pays 50 gold; each team gains 20% of its current technology's cost as research if another member already knows it. Requires all to afford the levy and at least one potential learner. | More Yes than No |
| Reaffirm Christian Rule | All participating nations immediately adopt Theocracy and Holy State without anarchy. Future civic changes remain possible under normal rules. | At least two-thirds of all vote weight |

Crusades become available only after Islam has been founded.

Crusade regions use named geographic fronts on the RFC world map. An eligible
front must contain a land border between a Christian nation and a non-Christian
nation that owns a city in that region. Target lists include Independents and
necessary masters, vassals and defensive allies. The proposal names the region
and target nations; targets are re-evaluated when the vote passes and then fixed
for that campaign. War itself remains team-wide; only activity and plunder in
the target region count toward the Crusade's timer and rewards.

At Normal speed the initial travel window is **30 turns (X)**. Combat, effective
bombardment, pillaging or conquest between opposing Crusade sides in the target
region raises the remaining time to **8 turns (Y)** if it was lower. Activity never
shortens the remaining duration; movement alone does not count. Both values scale
with game speed and are configurable through `AP_CRUSADE_BASE_TURNS` and
`AP_CRUSADE_INACTIVITY_TURNS` in `GlobalDefines.xml`.

Passing a Crusade ends wars inside the coalition and prevents new wars between
its members. Combat units and ships gain temporary passage through coalition
territory without creating trade treaties. Separate peace, peace-brokering trades,
peace events, capitulation and new vassal/alliance deals that evade the obligation
are blocked. These protections also cover direct scripted war/peace changes.
When the event expires (or a side is eliminated), peace is restored between all
coalition members and all Crusade targets, including wars that predated the vote.
The coalition's internal war prohibition and special passage expire; normal
agreements remain in force and invalid foreign units are relocated normally.

AI participants give cities in the Crusade region triple normal targeting weight.
When fighting no unrelated non-barbarian war, quiet cities outside occupation
reduce their garrison demand to one defender, or two in the capital. The best
local defender stays; healthy surplus city-defense units can become assault
troops when their landmass's selected Crusade target is revealed and reachable.
Threatened cities retain normal defense demands. Reduced garrison demands end
with the Crusade; reassigned troops continue under ordinary assault AI.

Crusade conquests in the target region are mandatory settlements. The capturing
nation receives its ordinary conquest rewards and plunder; the city is then
assigned before any keep/raze/relocate choice, in this order:

1. A Christian or extinct historical nation whose birth/flip zone includes the
   city. Overlaps favor the closest historical capital, then the lowest player ID.
   The conqueror is excluded. Human-controlled extinct slots are not repurposed.
2. The nearest Christian nation sharing a land border with the defeated nation
   in this region, measured from its nearest city; ties favor the lowest player ID.
3. The dedicated Independent Crusader States player, separate from both ordinary
   Independent players and their cities elsewhere in the world.

An extinct claimant returns as a Christian kingdom using Monarchy, Theocratic
Legitimacy and Holy State. It receives the sponsor's known technologies, establishes
a capital and two defensive units, and joins the Crusade. Existing Christian
recipients and the independent fallback join the coalition too, with the same
military passage and war/peace obligations. A revived kingdom's normal historical
birth is suppressed so it cannot spawn a second time. These kingdoms and their
settlements survive the end of the Crusade.

The Mississippians use their own major player/team slot 31. The Crusader state
reserves slot 36, the Papal State reserves slot 37, and the barbarian identity
is 38. Existing major slots, including the Huns, stay fixed. All shipped scenarios and
scenario-slot maintenance use this layout. New games are required.

A persistent main-interface reminder shows the region, remaining turns, the
player's plunder and total coalition plunder. Plunder counts regional pillage gold,
city-capture gold and Crusade victory rewards. Coalition membership remains binding
for the campaign even if a participant changes religion.
Restored crusader kingdoms resume required wars without receiving a fresh
combat-reward allowance. Papal refuge ends the previous Crusade instead.
Only Yes, No and Abstain are available, and every member adheres to a passed result.

Treaties passed by the council bypass their ordinary technology requirement.
There is no defiance veto: No and Abstain voters are bound by passed resolutions.
Old papal elections, religious victory, embargo and city-assignment proposals are
disabled. The Palace owner selects from proposals with an actual available effect.
Theocratic Legitimacy, God State and Warrior Society push AI votes toward military
intervention; Tolerance, Rule of Law and Democracy favor moderate cooperation.
Military strength, existing wars, diplomatic attitudes, treasury and research also matter.

The military coalition draws on the [Holy League at Lepanto](https://www.um.edu.mt/library/oar/handle/123456789/47341).
The peace proposal is a gameplay adaptation of the [Peace and Truce of God](https://onlinelibrary.wiley.com/doi/abs/10.1002/9781444338232.wbeow475),
which sought to restrain violence rather than end all international wars.
The charter, coordinated relief fund and formal research college are alternate-history
extensions of pilgrimage, Christian charity and transnational scholarly cooperation.

Council schedules, electorate and crusade rewards are saved and synchronized;
popups remain player-addressed and choices use native network messages.
Requires a new game. Source review and the legacy build do not establish in-game
or multiplayer runtime validation.

Ancestor Worship allows a state religion, but applies -1 state-religion happiness,
canceling the normal +1 happiness in cities with that religion. Its monument
culture bonus remains active.

Italy's resurrection flips only northern Italy (x=57-62, y=46-47). City claims,
former-colony claims, local culture conversion and nearby unit flips stay within
these bounds, excluding Rome (60,44) and its adjacent tiles. Ancient Rome's birth
area and stability regions are unchanged.

## Regional religion founding

Religions arise in eligible regional cities belonging to any owner; the city owner receives founding credit. The game checks every turn after the earliest date and waives the technology requirement at the fallback date.

| Religion | Region | Earliest date and technology | Fallback |
|---|---|---|---|
| Hinduism | Northern India | 1500 BC, Meditation | 1000 BC |
| Buddhism | Northern India | 500 BC, Priesthood | 200 BC |
| Confucianism | China | 500 BC, Mathematics | 200 BC |
| Daoism | China | 400 BC, Calendar | 200 BC |
| Judaism | Levant | 1500 BC, Monotheism | 1000 BC |
| Christianity | Levant | 33 AD, Theology | 200 AD |
| Islam | Arabia | 622 AD, Divine Right | 650 AD |

Jerusalem is preferred for Judaism and Christianity, and Mecca for Islam. Before its fallback, Christianity requires either Jerusalem or a city containing Judaism; afterwards it may arise in any eligible Levantine city, still preferring Jewish cities after Jerusalem. The other religions prefer their historical heartlands, then population; Buddhism and Daoism prefer a different holy city from Hinduism and Confucianism respectively. If no eligible city exists, founding waits. These religions are excluded from the ordinary technology race and Choose Religions selection. India's historical victory requires it to found Hinduism and Buddhism and to have five distinct religions across its cities by 1200 AD.

## Cultural border expansion

Cultural reach is capped at radius 4 (Civ4 plot distance): up to 61 tiles
including the city, extending four tiles along the cardinal directions and
three diagonally. Cities begin with their center and eight neighboring tiles. Further culture
expands coverage **one tile per individual culture threshold**, rather than a
whole ring at each culture level. Nearby tiles come first; water, hills, peaks
and features cost more, while rivers and resources revealed when the city is
founded cost less. The order and cumulative costs are fixed at founding and
preserved in saves. Large culture grants can cross several tile thresholds at
once. Rival ownership still depends on competing plot culture.

Expansion follows a connected path from the city through passable tiles within
its maximum cultural reach. Mountains and other impassable tiles can be claimed
at the edge, including in the starting nine tiles, but cannot carry culture
across a barrier. Tiles beyond a barrier require a passable route around it;
unreachable tiles are excluded from the acquisition order. Coastal expansion
remains possible. The next-tile marker follows this reachable order.

The culture bar and tooltip show the next threshold for a tile outside your
current territory. A purple circle in your city screen marks that tile, skipping
tiles already owned through other cities. Each city still develops its own
overlapping coverage at the original thresholds. The marker disappears during
occupation or when no further tile outside your territory remains. Culture levels still
control cultural defense and victory requirements. Occupation suspends coverage;
recovery restores the coverage earned by the city's current culture. The maximum
reach and the workable city radius are unchanged.

## India and the Huna invasion

Around **AD 500**, one barbarian Huna army enters Punjab east of the mountains:
**seven horse archers, three swordsmen and two light spearmen** (12 units). India receives a warning
three turns earlier (around AD 450). Three horse archers are assigned to pillage;
the other cavalry and the swordsmen are assigned to attack cities, supported by
light spearmen. The assault troops continue selecting reachable Indian cities after
conquest, advancing in groups of at least three while retaining a city defender
and their normal healing and attack-odds checks. This behavior applies only to
the Huna invasion. All seven horse archers receive **Flanking I and II**, raising their
withdrawal chance from 20% to **50%**.

The force enters together on an empty, passable land tile between `(87, 39)` and
`(89, 41)`. Unclaimed or barbarian land is preferred, followed by Indian territory
(including interior tiles), then another state's territory in the same corridor.
The army may spawn next to cities, but never on a city or a tile with existing
units. If no eligible entry tile exists, the
invasion is skipped. It only occurs while India
is alive with cities, has no recurring reinforcements, and does not force city
transfers or collapse. The earlier Indian barbarian elephant waves end before
the warning. India retains its no-anarchy unique power. The Hunas are separate
from China's Xiongnu faction. In-game balance and multiplayer behavior remain
unverified.

## Historical wonder requirements

These additional requirements apply equally to human players and AI. Regions refer to the RFC Earth map and do not depend on civilization or ownership. Existing technology, resource and building requirements still apply. Religion must be present in the city; it need not be the state religion. Civic requirements also apply to queued construction; completed wonders retain their effects after civic changes.

| Wonder | Additional requirement |
| --- | --- |
| Great Lighthouse, Colossus | Mediterranean coast |
| Parthenon, Temple of Artemis, Statue of Zeus, Mausoleum of Maussollos | Mediterranean region |
| Temple of Kukulkan (Chichen Itza) | Mesoamerica (Mexico / Central America) |
| Great Wall | East Asia |
| Moai Statues | Pacific coast or Pacific island |
| Pyramids | At least one desert tile in the city radius, including the city tile |
| Hanging Gardens | City on a river |
| Shwedagon Paya | Buddhism in the city |
| Angkor Wat | Hinduism in the city |
| Hagia Sophia, Sistine Chapel, Notre Dame, Cristo Redentor | Christianity in the city |
| Spiral Minaret, University of Sankore, Taj Mahal | Islam in the city |
| Versailles | Monarchy during construction |
| Statue of Liberty | Coastal city; Republic or Democracy during construction |
| Kremlin | Capital |
| Great Library | Library in the city |
| Pentagon | Barracks in the city |
| Wembley | Colosseum in the city |
| Graceland, Hollywood | Theatre in the city |

## Gameplay overview

- **25 civics in five columns:** Government, Legitimacy, Labor, Military, and
  Religion replace the original six-column arrangement. The civic screen fills
  the available width and includes new civic artwork.
- **Democratic elections:** every five turns (ten on XL), there is a 10% chance
  to change one other civic column to an available alternative. Manual changes remain possible.
- **Starting civics:** every civilization receives a starting profile suited to
  its period, using civics available with its scenario or spawn technologies.
- **Civic-combination stability:** compatible institutions receive small bonuses;
  Theocracy with Tolerance incurs a small penalty. The total is bounded.
- **Spawn warnings:** tile tooltips identify pending civilizations whose core
  flip areas or additional exception tiles include that tile. Cities receive
  unrest from the civilization's appearance until the flip.
- **Dynamic country names:** English and German names respond to civic choices,
  religion, empire size, and existing vassal/colonial relationships.
- **Production consistency:** major civilizations no longer have their original
  civilization-specific unit and building production-cost multipliers.
- **Research consistency:** the additional per-civilization research-cost tuning
  was removed. Inherited scenario, timeline, and human/AI research pacing remains.
- **No inflation:** the inflation rate is fixed at zero rather than increasing
  automatically with time.
- **Cultural uprisings:** foreign cultural pressure causes population loss and
  barbarian rebels instead of directly transferring a non-barbarian city.

### Scope of civilization consistency

Major civilizations use shared base calculations for **city growth, Great Person
and Great General thresholds, culture accumulation, unit upkeep, city maintenance,
civic upkeep, and health**. Mali's individual economic-stability adjustment and
Turkey's individual revolt-probability discount are removed.

Shared civilization-group modifiers remain, including early-civilization scenario
adjustments, China/Japan's research discount, and regional and economic stability
rules. Unique units, buildings, powers, and historical spawn dates also continue
to distinguish civilizations. Minor-faction tuning remains separate.

Named unique powers apply independently of the shared cost baseline. China's
melee and gunpowder units train at **1.5x speed**; Maya have **40% lower research
costs through the Medieval era**; Persia gains **+2 stability per conquered city**.

## Land battles

Attacking commits the selected stack to the defenders' tile. Both armies
deploy automatically. Infantry holds the front, ranged units can fire from
the front or a support row, and siege engines can fire from the third row.
Reserves replace units that fall or break. Move another stack onto the
battle tile to reinforce between turns. A contested tile cannot be worked
or entered by unrelated teams. A contested city pauses growth and production.

Field frontage grows with the world era. Hills take away one regular lane,
and forests, jungles, and marshes take away two. Guerrilla and Woodsman ranks
let trained front-line units use extra lanes on the relevant terrain.
City frontage depends on its remaining defenses. Bombarding them opens more
lanes and removes cover from ranged defenders.

Weapons deal damage from their attack, reduced by armour after penetration
and then by cover for ranged fire. Melee rolls 75–125% and ranged fire rolls
65–135% before armour. Ordinary infantry prefers the enemy opposite and
can strike one lane inward. Cavalry can use wider flanks in open terrain
and reach support units through gaps or severely wounded opponents.
Forests, jungles, and marshes limit cavalry reach. Extra ranged reach opens
neighbouring lanes and deeper rows. Siege fire can scatter into empty lanes
and splash nearby units.

Mounted archers and skirmishers can take open-ground wings, shoot one lane
farther sideways, and gain cover until pinned. They deal quarter damage
in melee.

At the game-turn boundary, a new battle starts with approach fire. Then it
resolves up to three rounds, each with fire followed by shock. Formations
rebalance between rounds without pausing playback.
Fire can break units before melee. Unanswered damage hurts morale more
than a blow returned to the same enemy. Nearby units share some of the loss.
Barbarians enter battle with 10% less starting morale. Eligible units recover
some morale each round. A unit that breaks leaves the fighting for the rest
of the battle.

A side can withdraw together after heavy casualties or scatter in a rout.
When one army retreats, eligible cavalry and ranged units in the opposing
formation can each land one half-strength strike before the survivors move.
The attacking winner advances onto the tile and can capture its city.

The strength bar shows the army split from unit stats, deployment, health,
and morale. Each visible active battle has its own bar above the tile.
Battle playback zooms to the tile for participating players and
updates that split as each phase plays. Skip advances past the current
battle's playback.

## Persia's opening war

In both XL starts, Persia begins at war with Babylon if the two teams can go
to war. Its field army has ten Immortals and four Chariots.

## Independent city development

Workers, including automated workers and work boats, interrupt orders, retreat or reject dangerous routes when threatened by nearby Barbarians or major civilizations. They ignore Independent borders and units in these danger checks. Independent civilizations are recognized in any player slot, including the 900 AD Andalusian minors. Border-entry restrictions and enemy occupation still apply, and workers can still be captured.

The option to leave existing improvements allows workers to clear harmful jungle
from plantations and other improved tiles, and to add routes, while preserving
the existing improvement.

Mines and quarries can be built in jungle with Mining and Masonry, respectively,
without clearing the jungle, just as plantations preserve it. Jungle penalties
remain until workers clear it with Iron Working.

The 3000 BC start includes Independent Uruk at `(77, 38)`, population 4, with a Granary, Barracks, Walls, Monument and two defending Archers. Babylon keeps its start at `(76, 40)`; the mod's one-tile minimum city exclusion allows both cities to coexist. Uruk's Independent faction starts at peace with Babylon, overriding random initial wars; later wars remain possible, and Uruk must be acquired through normal gameplay. Shushan to the east is founded as a Barbarian city.

Both XL starts have a 12-turn grace period for Barbarian frontier spawns.
Afterward the per-turn chance rises from 5% to 25% by the turn for roughly
1800 BC. The 800 BC start ramps up over 20 turns after its grace period.
The chance stays at 25% until the turn for roughly AD 500, then falls to 10%
by roughly AD 1200 and stays there.
Each attempt has an equal chance to roll a town or a warband. The game checks
settlements in random order for a site for the chosen result. No Barbarians
disables both results.

Towns need fertile, unclaimed land within eight tiles on the same landmass.
A town must be at least four tiles from any city and six tiles from the nearest
Barbarian town. Capital sites and Bilsk's spawn site have a one-tile buffer.
Towns get the usual starting garrison and take names from nearby peoples.

Warbands appear on empty, unclaimed land four to six tiles from a settlement
at war with the Barbarians, with a land route to it. They roll one to six
units with equal odds. Smaller bands pillage. A six-unit band sends five units
against cities and one to pillage. Warbands use light spearmen and archers for
support. Their main infantry advances from warriors to axemen with Bronze
Working, then to macemen with Civil Service and Machinery. Barbarian cities
train light spearmen and macemen. Their roster excludes heavy spearmen,
pikemen, heavy swordsmen and siege engines.
After a conquest, the new owner uses its usual renaming rules, then its
map name or city-name list. Shushan and Bilsk retain their historical names
at founding.

Heroic Gesture and Great Mediator cannot make peace with Natives, Celts,
Independents or Barbarians, including through their apply/click callbacks.

The 3000 BC start schedules Independent Knossos. Both starts schedule Native La Venta and Chavín de Huántar and Independent Panormos between 790 and 700 BC, followed by Independent Ujjaini in central India. Independent Jinsha in Sichuan can appear around 1200 BC or in the opening turns of the 800 BC start. Existing borders, nearby cities and units can prevent these cities from forming.

The two Independent factions use normal unit and building production costs, replacing the former 2x unit and 1.5x building penalties. Barbarian cities likewise use normal unit costs (removing the 40% surcharge) and retain full culture output even above four culture per turn (removing the 30% accumulation rule); their building costs already use the normal baseline. Their cities retain their full culture output, including above four culture per turn; the former 15% accumulation rule is removed.

Independent cities establish a local improvement economy before expanding their garrison: with at least one defender and no immediate danger, a needed local worker takes priority over additional defenders and culture buildings. A worker already in production is not interrupted by a distant defensive war. The normal garrison target is two viable land defenders, one more under immediate threat and one more at population six. Defenders below two-thirds of the best trainable city defender's base strength do not satisfy it. Walls take priority over further culture buildings once the basic garrison is ready. All units and buildings still require ordinary production and prerequisites; the AI grants no free improvements or permanent border protection. The 800 BC scenario now provides both Independent factions with basic ancient technologies, including Agriculture and Masonry, so these priorities can actually build farms and Walls. Gameplay balance and multiplayer behavior remain unverified.

## Religious shrines

All seven religious shrines grant **two free Priests**, replacing their three assignable Priest slots. Their former per-city gold income and shrine cap are replaced by **one raw commerce per five followers worldwide**. A city's contribution to each religion it contains is `population / number of religions present`; contributions retain their fractional shares and are summed worldwide before dividing by five and rounding down. Thus a population-12 city with three religions contributes four followers to each. This is commerce allocated by the owner's sliders, not direct gold. Existing culture, Great Person points and religious functions remain. Expulsion and State Atheism still suppress shrine effects.

Jerusalem automatically receives the Jewish shrine, Solomon's Temple, on the first turn at or after **957 BC**, if the city exists and contains Judaism. The date follows the traditional completion chronology in [Getty's First Temple record](https://www.getty.edu/cona/CONAFullSubject.aspx?subid=700009039). Later scenarios apply the grant at setup. If Jerusalem is absent or lacks Judaism, the grant waits; it is never duplicated if the shrine has already been created elsewhere, nor automatically rebuilt after destruction. The grant is synchronized game state and saved. In-game and multiplayer validation remain pending.

## Fixed research pacing

Research no longer reprices all technologies at turns 75, 181 or 401. Each
technology's fixed XML cost reflects the former pacing for its own era:

| Technology era | Factor applied to the original XML base cost |
| --- | ---: |
| Ancient | 105% |
| Classical and Medieval | 150% |
| Renaissance and Industrial | 92% |
| Modern and Future | 73.6% (92% multiplied by 80%) |

Costs round upward to whole research points. The old 8% discount is included
in later-era prices for every civilization instead of changing with the turn.
These bands reproduce the old era-associated factors. Actual research dates and
integer rounding can differ from the old calendar-based prices. Other research
modifiers and Maya's unique power still apply.

Unit mastery has its own [cost bands](UnitMastery.md) based on comparable units
and the broad research scale of their era. Spearmen and Archers both start at 125
base research. Levels II and III cost 2x and 4x the first level, and each unit's
technology requirements determine when its mastery unlocks.

## Knowledge from conquest

All research costs receive an additional global **1.1× multiplier**
(`RFCMP_GLOBAL_RESEARCH_COST_PERCENT = 110` in `GlobalDefines.xml`).
Keeping a militarily conquered city grants knowledge toward one uniformly random
technology known by its previous owner, unknown to the conquering team, and
currently researchable by the conqueror. Independent, minor and Barbarian cities
grant no knowledge; minor and Barbarian conquerors receive none either.

Relative to the previous owner's era, a technology from the **current era grants
5% + 2 percentage points per population**, one from the **previous era grants
10% + 4 percentage points per population**, and an **older technology is completed
in full**. Use population before conquest losses. Percentages use the conqueror's
total research cost; rewards stop at completion and excess progress is discarded.

Each city location can reward each team only once, including after razing and
resettlement. Razing, relocation, gifts, trades and peaceful transfers grant no
knowledge. Humans and AI follow the same rules. Pending rewards and location
history are saved; in-game multiplayer behavior remains unverified.

## Research and unit progression

Research uses a common 99% cost factor on both game speeds. Each technology
keeps its base price, so the cost still reflects its position and prerequisites.
The added branches can increase the total cost of researching an era.

| Technology | Prerequisites | Unlocks |
| --- | --- | --- |
| Hunting | None | Light Spearman, an inexpensive counter to cavalry that requires no metal |
| Bronze Working | Mining | Armored Spearman |
| Mounted Warfare | Horseback Riding | Light Cavalry, or Horse Archers for the Mongols and Xiongnu. Carthage keeps Numidian Cavalry. |
| Armorsmithing | Feudalism, Iron Working, and Metal Casting | Heavy Swordsman, a strong infantry line unit that requires iron |
| Siegecraft | Engineering | Trebuchets and Castles, including Spain's Citadel |
| Chivalry | Guilds and Horseback Riding | Knights and the mounted replacements previously unlocked by Guilds |
| Jurisprudence | Code of Laws | Courthouses and their civilization replacements except the Ziggurat |
| Priesthood | Meditation or Polytheism | Ziggurat |
| Hydraulics | Mathematics | Aqueducts, their civilization replacements, and the Hanging Gardens. Required for Engineering. |
| Maritime Trade | Sailing | Harbors, their civilization replacements, and the Great Lighthouse. Required for Compass. |

Historical starting technology grants carry the mounted, siege, and courthouse
splits forward for civilizations that already received the older prerequisite.
Scripted starts that grant Engineering or Compass also grant Hydraulics or
Maritime Trade, respectively.

## Urban infrastructure

A city supports three population without infrastructure. Each infrastructure
tier adds three supported population. Cities can grow past that level by
consuming two extra food each turn per population above it. Upgrades are built
in order and cost `20 + 10 × tier²` base production each.

Masonry, Hydraulics, Engineering, Chemistry, Medicine and Refrigeration
unlock tiers I through VI. The capital can build one tier ahead, including
tier VII after Refrigeration. Built tiers stay with the city through conquest or
capital relocation. The ground paving shows the highest completed upgrade.

Starting XL cities have enough infrastructure for their opening population.
Harappa starts with Masonry, tier I in its Indus cities and tier II in its capital.

## Technology-based growth

All civilizations have a **30% penalty to positive food surplus used for growth**,
reduced by **0.5 percentage points per distinct known technology**. It reaches
zero at 60 technologies and never becomes a bonus. Starting, acquired and traded
technologies count; repeatable technologies count only once. Knowledge is shared
at team level, as in the normal technology system.

| Known technologies | Growth penalty |
| --- | --- |
| 0 | 30% |
| 2 | 29% |
| 20 | 20% |
| 40 | 10% |
| 60+ | None |

For example, a surplus of four food with two known technologies adds **2.84 food**
toward growth each turn. Fractional progress is retained internally and saved;
the growth countdown and food bars use the adjusted rate. Hover the population
bar to see the current penalty and growth rate.

Food production, consumption, trade transfers, starvation and food used for
settlers/workers are unaffected. The penalty applies after trade and consumption,
so positive surplus from imported food is reduced too. Existing shared growth
threshold rules and granary retention remain in effect.

The settings Producing settlers, workers or other food-production units does not prevent
starvation: food deficits consume stored food and can reduce population when
stores run out. Only a positive surplus is converted into production.

`RFCMP_GROWTH_BASE_PENALTY_TIMES100` (3000) and
`RFCMP_GROWTH_TECH_REDUCTION_TIMES100` (50) in `Assets/XML/GlobalDefines.xml`
use hundredths of a percentage point. Existing saves begin with zero fractional
growth remainder and use the new rate immediately.

## Precious metals and inflation

Worked gold and silver deposits each give **+1 gold**, replacing their base commerce.
A mine adds **+6 gold on gold** or **+4 gold on silver**, for totals of **7 or 5 gold**.
These mines add no production, including from railroads or mine modifiers; natural
terrain production remains. Copper mines retain their normal production.
All metal income is added after city gold modifiers, independently of the sliders.
Unworked deposits and trade connections alone provide no income.

The **Coin Mint** costs 80 production and requires Currency plus an owned copper,
silver or gold mine in the city's workable radius. Each worked copper/silver/gold
mine gains **+1/+2/+3 gold**, respectively: totals of **1/7/10 direct gold**.
An imported resource does not qualify. The building can remain after losing its
mines, but generates income only from mines actually worked by that city.
The Malian Mint remains a separate forge replacement with its existing effects.
Tile icons, tile help, build previews and the city gold breakdown show the income.
Automation values it alongside commerce, without multiplying it by city gold bonuses.

Precious-metal inflation starts at zero and is saved per player. Each normal turn,
its change in percentage points is
**50 × (0.5 × worked metal income / total commerce - 0.05 × (1 + current inflation / 12.5))**,
using the percentage number (20 for 20%). Recovery strengthens as inflation rises,
balancing sustained metal income at an equilibrium. The change multiplier controls
how quickly inflation approaches that equilibrium without changing it.
Income includes the base gold from deposits, gold/silver mine income, and all
Mint bonuses, including copper. Resource trades do not generate this income;
only productive cities count.
Commerce is the empire's city commerce yield, including trade routes, before sliders.
A zero-commerce economy uses one commerce for this calculation.

- Ratios of 10% or less lead toward zero inflation. A sustained 20% ratio settles
  at 12.5% inflation; 25% settles at 18.75%, and 50% at 50%.
- With no metal income, inflation falls by 4.5 points at 10% inflation,
  6.5 points at 20%, and 12.5 points at 50% per normal turn, stopping at zero.
- There is no per-turn rise cap or overall ceiling; inflation cannot fall below zero.
- XL halves the per-turn changes. Other speeds scale with their growth percentage.
- Inflation increases unit costs, supply, maintenance and civic upkeep, as well as
  one-time prices such as upgrades, hurrying production and slave-market purchases.
  Recurring costs use fractional inflation; one-time prices use whole percentages.
  Inflation is not calendar-driven.

For example, 7 metal income and 28 commerce increase inflation by about 3.75 points
at zero inflation, or 1.75 points at 10%, per normal turn; the equilibrium is 18.75%.
The finance advisor's inflation tooltip shows the current level,
projected change, metal income, commerce and added upkeep.

## Land reclamation

- **Burn forest** lets workers and Fast Workers remove forest from the start without gaining production. It takes the same time as chopping (300 base work). **Bronze Working** replaces it with normal chopping that grants production.
- **Oases** yield **2 food and 2 commerce** and allow only **farms**, available
  with Agriculture. Farming preserves the oasis and its fresh water, normally
  yielding **3 food and 2 commerce**, or **4 food and 2 commerce** with Biology.
- **Flood-plain farms** require only Agriculture and the usual farm conditions.
  Farming preserves the flood plains; there is no additional technology or
  construction-time requirement for the feature.
- **Drain marsh** is available to workers and Indian Fast Workers from
  **Engineering**, within their team's territory. It converts marsh terrain
  into grassland, removes the mud feature and decorative swamp resource, and
  grants **no production**. Normal improvements can then be built separately.
- Drainage costs **1200 base work**, normally twelve turns for one standard
  worker before game-speed, scenario-era and worker-speed modifiers. AI and
  automated workers consider the reclaimed land's yields when choosing actions.

## Production conversions

| Conversion | Required technology | Efficiency |
| --- | --- | --- |
| Sale of goods | None; available from the beginning | 25% production into gold |
| Wealth | Currency | 50% production into gold |
| Research | Alphabet | 25% production into research |
| Culture | Music | 50% production into culture |

Currency replaces Sale of goods with Wealth. Cities already using or queuing
Sale of goods automatically switch to the stronger version, preserving other
queued orders. Rates are shared by all civilizations and players.

## Trade routes, military access and embargoes

Cities may select undiscovered cities as trade partners. When a route is
selected, the partner city's tile becomes revealed to the route owner's team.

- **Harbors require an owned, workable ocean tile in the city radius**, including
  unique replacements such as the Cothon. Coast and ocean water qualify; lakes
  do not. The tile must be available for this city to work, but does not need an
  assigned citizen. Their existing food bonus applies to worked water tiles.
  This permits qualifying inland cities without enabling inland ship construction.
- Known cities can trade without roads or a Military access treaty. Normal
  route limits, war, city disorder, blockades and foreign-trade civic restrictions
  still apply. Infrastructure-free routes use **50% efficiency through distance 5**,
  declining linearly by five percentage points per additional tile to **0% at 15**.
  Routes at distance 15 or farther are unavailable without infrastructure. Distance
  uses Civ4's `plotDistance` metric, also used by the original trade-profit formula.
  Eligible routes retain a minimum of one commerce point. A continuous road,
  connection gives **100% efficiency without a range limit**. Water-assisted
  connections (sea or river, including mixed road/water paths) require **Sailing**
  and give 100% within distance **12**, or **20** when the originating city has a harbor, until **Astronomy** removes the range limit. The existing terrain-navigation restrictions still apply.
  On XL maps, these distances scale with the enlarged geography: caravan
  efficiency stays at 50% through **8**, then declines linearly to zero at **24**;
  the pre-Astronomy water limits are **19**, or **32** with an originating harbor.
  Cities on different landmasses require an actual navigable connection;
  infrastructure-free caravan routes cannot bypass these sea-trade restrictions.
  Water-assisted trade runs at **50% instead of 100%** unless both cities have
  a harbor (civilization-specific replacements count). This applies to river
  and mixed road/water connections too, but not to a continuous road-only path.
  Cities rank candidates by the exact route value before rounding, so an
  infrastructure-efficient route wins even when several routes would each round
  up to one displayed commerce point.
- **Military access** replaces the name Open Borders. It governs unit entry,
  including civilian units, independently of trade. The agreement remains
  reciprocal; one-sided agreements are not implemented yet.
  The AI proposes it only when access opens a known route or saves at least
  three tiles: a land connection from its capital to another friendly city or
  a current/planned enemy city, or a route to an existing unit-group mission
  near the partner's border (including civilian and naval missions). This is
  a geographic estimate, not a full unit movement simulation. Trade income
  gives the treaty no value; normal diplomatic refusal rules still apply.
- Every route exchanges **culture and religions in both directions**, including
  domestic routes. Each receiving city's population weakens the influence.
  Culture per route and direction is `floor(5 × route commerce / receiving population) / 10`:
  half the unrounded former rate, rounded down to one decimal place.
  religion spread is `floor(5 × route commerce at full infrastructure efficiency / receiving population)` percent
  per religion present in the partner city, capped at **12%** per route before penalties and bonuses.
  The receiving city's owner-culture share adds a linear penalty: zero at
  **75%**, rising to the full **12 percentage points at 100%**, which reduces
  the base trade spread chance to zero before additive bonuses. The share uses stored city culture before that route's
  cultural exchange. A holy city subtracts another **3 percentage points** for
  religions for which it is not holy; multiple holy religions do not stack this
  penalty. Final chances are rounded down and cannot fall below zero. These
  penalties affect trade spread only, not missionaries.
  Culture below **0.1** per route/direction is discarded; tenths accumulate in
  city culture. City-tile culture gains whole points as city culture crosses
  whole-point thresholds. Religion chances still discard fractions below one
  percentage point. Culture is
  credited to the partner city's owner in the receiving city and its city tile.
  State Atheism blocks religious exchange; other religious-spread restrictions
  remain respected. Separately allocated reciprocal routes each contribute.
  This replaces the old passive religion-spread mechanic. Missionaries and
  historical founding rules remain; State Atheism continues to block missionary
  spread and prevents both sending and receiving religions through trade.
- Example before cultural and holy-city resistance: a six-commerce route into a size-two city produces **1.5 culture per
  turn** and a **12% spread chance** for each eligible partner religion. The same
  route into a size-ten city gives 0.3 culture and a 3% religion chance.
- From **Currency**, select a civilization on the Foreign Advisor's Relations
  page to **impose or lift a trade embargo**. It immediately blocks routes
  between both civilizations, remains saved, and leaves military access intact.
  Each side controls its own embargo: both must lift theirs to restore trade.
  The existing diplomatic request to stop trading also imposes a route embargo;
  that request retains its inherited cancellation of other agreements.

Route tooltips show infrastructure efficiency and cultural contributions.
Tuning values are in `Assets/XML/GlobalDefines.xml` (`RFCMP_*TRADE*`). Embargo
actions use synchronized network messages; religious spread uses game RNG.

### Food transfers

Food flows along actual trade routes toward the city with the stronger combined attraction. The comparison uses local commerce per population point after modifiers, excluding trade-route commerce, plus wellbeing per population point. Wellbeing is happiness minus unhappiness plus half the net health (good health minus bad health). Gold from specialists or the tax slider does not determine direction.

- Wealth inequality contributes up to **100 pressure points**. Wellbeing inequality remains capped at **50 pressure points**: happiness differences can supply the full 50, while health differences supply at most 25. The signed pressures are added before the food-flow direction and amount are chosen. A healthy, happy new city can therefore attract food despite a modest wealth disadvantage; wellbeing cannot overcome a large wealth gap by itself.
- Base food demand is `ceil(absolute combined pressure / 10) + max(0, route commerce - 1)`, multiplied by infrastructure efficiency. Routes at 0% efficiency cannot be established or transfer food. For reciprocal routes, use the stronger request once rather than counting the city pair twice.
- Route selection values the expected food import or export as one commerce per food, alongside the route's ordinary commerce. The estimate does not reserve a supplier's food: the shared export cap is still applied after all routes have been selected.
- A supplier's combined exports are capped at **one food per population point**. Exports need not come from surplus: supplying cities can grow more slowly or lose population through peaceful emigration. Size-one cities may export only their local surplus after consumption and health costs.
- When requests exceed capacity, destinations receive proportional shares. Total food is rounded down to whole points, with the remaining whole points assigned to the largest fractional shares; ties use deterministic city/route order. Small requests may yield no food.
- All allocations are computed together once per game turn before player turns, then saved. Before either endpoint processes growth, the shipment is checked against current routes, disruption and export capacity. Its final amount is then locked identically at both ends: a later population/cap change or disruption cannot erase only the debit or only the credit. Already booked shipments finish their matching accounting, even if a city enters disorder; later allocations reflect the disruption. Freed capacity is redistributed at the next allocation, not mid-turn.
- Food is deducted from the supplier and added to the recipient **after yield modifiers**. Imports are not multiplied by food bonuses and cannot be exported again. They affect ordinary growth, starvation, and food-based unit production. Routes inherit the existing infrastructure, Sailing, Astronomy and harbor rules.
- Hover the population bar for total imports/exports, or a trade route for the signed food exchange with that partner. Positive means import, negative export. Existing saves start receiving allocations at the next game turn.

Example: a size-four city can export at most four food. If destinations request four, two and two, they receive two, one and one. Routes lost before booking cancel both sides. Routes lost after booking stop future shipments once the current shipment has been accounted for at both ends.

Infrastructure connectivity is evaluated when shipments are allocated. A road
destroyed later in the turn affects the next allocation; an existing shipment
can still be booked if its selected trade route remains present. Diplomacy,
embargoes, city disruption and the supplier's export cap are still checked
before booking.

The `RFCMP_FOOD_EXPORT_PER_POPULATION` and `RFCMP_TRADE_FOOD_PRESSURE_PER_FOOD` settings in `Assets/XML/GlobalDefines.xml` control the population cap and base transfer amount. The technology-based growth penalty affects positive surplus after these transfers; it does not reduce food production or transferred amounts.

## New civics

Stationed military units provide **+1 happiness per two units**, rounded down, up to **+3 happiness at six units**. This applies under every civic and appears in the city's military presence happiness breakdown.

City tiles retain their natural terrain, hill, river, feature and revealed resource yields, then gain **+1 food, +1 production and +1 commerce**. A bare desert city tile produces one food; working an ordinary coast tile supplies the second food needed by one citizen before unhealthiness or other penalties. Founding a city preserves flood plains and their natural yields. This applies to all city tiles; previously removed flood plains are not restored in existing saves.

Each column allows one active civic. Bonuses from different columns combine;
for example, Dictatorship and Nationalism together provide +40% production.

**Commerce** means the economic yield allocated through the sliders to gold,
research, culture, and espionage. It is distinct from gold income and from
trade-route income. Percentage bonuses are modifiers, not percentage-point
changes to slider settings. Flat building and improvement bonuses apply to
each qualifying building or worked improvement.

### Government

For Egypt, Tribal System is called **Pharaonic Kingship** and Despotism is
called **Divine Kingship**, in every era. Pharaonic Kingship grants +1 production
from farms and per slave specialist, with medium civic upkeep and −10%
administrative capacity. It replaces Tribal System's unit production bonus,
research penalty and capacity modifier. Under Divine Kingship, each assigned priest in a city with an Egyptian
Obelisk grants +1 happiness, capped at +2 per city. This replaces the happiness
from palaces and monuments. Obelisks do not become obsolete while the civic is
active: all effects and construction remain available after Calendar.
If Calendar obsoletes the Pyramids while Divine Kingship is active, their
existing free Obelisks become permanent city buildings. The obsolete Pyramids
do not grant Obelisks to newly founded cities.
No state religion is required. Independent
Egypt under Pharaonic Kingship is **Pharaonic Egypt**, with the leader titled
**Pharaoh**. Theocracy or God State instead produces a **Temple State of Egypt**:
political rule is subordinate to religion, whereas Divine Kingship presents the
ruler as embodying divine authority.

| Civic | Required technology | Upkeep | Effects |
| --- | --- | --- | --- |
| **Tribal System** | None | None | +20% production for all units; -20% research; -25% administration capacity. |
| **Monarchy** | Monarchy | Medium | Capital buildings give +1 culture and +1 commerce each. Capital world wonders give +1 happiness in all cities, capped at +3, including obsolete wonders. Enables inheritance events. Special espionage towards other monarchies. |
| **Republic** | Code of Laws | Medium | Assigned non-slave specialists consume 1 less food. Free specialists and settled Great People are excluded. |
| **Throne of Tintir** | Babylonia, XL 3000 BC | Low | Converts 20% of the capital's commerce into production before slider allocation. Fractional production carries forward. −20% administrative capacity. |
| **Settlement Councils** | Harappa, XL 3000 BC | None | +10% commerce in each city connected to the capital, including the capital itself. −25% administrative capacity. |
| **Dictatorship** | Fascism | High | +20% production; no war weariness; -2 happiness in every city. |
| **Democracy** | Democracy | High | +2 happiness in every city; +1 commerce per assigned or free specialist. Civics remain manually selectable. Every five turns (ten on XL), a 10% election roll may change one non-government column. Leaving adds two turns to normal revolution anarchy. |

### Legitimacy

| Civic | Required technology | Upkeep | Effects |
| --- | --- | --- | --- |
| **Despotism** | None | None | +1 happiness from palaces and monuments, including their civilization-specific replacements. |
| **Theocracy** | Divine Right | High | +1 happiness per building of the state religion; -2 happiness per building of another religion. With a state religion, land units receive +15% combat strength against barbarians and countries with a different or no state religion, on attack and defense. |
| **Plutocracy** | Banking | Medium | +25% gold income; +50% commerce from trade routes. |
| **Nationalism** | Nationalism | Medium | +5 culture in every city; +20% production; -5 happiness in cities where another player's culture exceeds the owner's culture on the city tile. |
| **Rule of Law** | Constitution | High | +1 happiness in every city; +10% commerce yield. |

### Labor

| Civic | Required technology | Upkeep | Effects |
| --- | --- | --- | --- |
| **Self-sufficiency** | None | None | +2 health in every city; cottage improvements do not grow; assigned specialists are blocked and existing assignments removed; free specialists remain. |
| **Slavery** | Bronze Working | Low | Captured population becomes slave units. Slave units have 25% upkeep, are targeted first in combat, can upgrade along a dedicated line, and can work in cities for 20 turns as a +3 production, -1 food specialist. Revolt risk falls with total garrison strength and disappears once it matches the available armed-slave force. Large conquests create regional slave-market or refugee events. Slave units created from captured populations retain a small origin-based promotion. |
| **Serfdom** | Civil Service | Low | +1 food from farms; workers build improvements 25% faster. Population can rush units only, not buildings or projects. |
| **Planned Economy** | Communism | High | +1 production from workshops, watermills, and windmills; +1 food from farms. No trade routes with Capitalists. |
| **Market Economy** | Economics | Medium | +1 free specialist in every city; cottage improvements grow twice as fast. No trade routes with Communists. |

Improvement growth includes every upgrade stage: **Cottage → Hamlet → Village →
Town**. Self-sufficiency stops upgrades; Market Economy doubles their rate.
Normal idle citizens remain available under Self-sufficiency as a population fallback.

### Conquest aftermath

Conquering a large city while using **Slavery** creates a regional slave market. Other Slavery states can buy a slave unit, while other states can buy a captive's freedom: the freed person adds population, former-owner culture, and 20 turns of happiness. A large city conquered without Slavery instead sends refugees: non-Slavery states can accept them for free, while Slavery states can force them into 20 turns of labour for one temporary slave specialist and one temporary unhappiness. The former owner always receives refugees instead of a slave-market offer and cannot reject them; the same Slavery-dependent refugee effects apply. Only major civilizations with a destination city within 12 tiles of the conquered city (Civ4 map distance) receive an offer. Water and continent boundaries do not restrict eligibility. The usual largest/smallest destination preference applies only among cities within this radius.

Under Slavery, conquest removes **two population** instead of one and creates one slave unit per population lost. Cities remain at least size one; recaptures are exempt.

Under Slavery, captured **workers, missionaries and settlers** become one slave
unit each, including civilization-specific variants. The slave appears on the
captive's tile with no movement left and receives its former owner's origin
promotion where available.

All armed-slave tiers can settle as a slave specialist for **20 turns** in a
city on their team while Slavery is active. Abolishing Slavery gives each armed
slave a **50% chance** to become its corresponding regular unit, including
civilization-specific replacements: for example, an Axeman, Swordsman or
Maceman; modern slave infantry becomes a Marine. The remaining armed slaves
disband. Converted units keep experience, promotions, damage and spent
movement, but lose Cannon Fodder and the slave upkeep discount.

AI captives normally seek a safe city for employment under Slavery, preferring
short travel and low revolt risk (at most 10% after settlement). When nearby
threats or a local land war require troops, they buy the latest unlocked slave
weapons if affordable, retaining 20 gold unless immediately threatened. Otherwise
they retreat to safety. Armed slaves needed for combat remain in military service.

A land attacker under Slavery also has a **50% chance to capture one slave** after killing a weaker non-animal land defender. Strength is compared at the start of combat, including defensive bonuses. The attacker must start at full health and take no damage except from defender first strikes. Withdrawals and collateral kills do not qualify. The slave appears on the attacker's tile and receives the defeated civilization's origin promotion where available.

### Military

| Civic | Required technology | Upkeep | Effects |
| --- | --- | --- | --- |
| **Warrior Society** | None | None | Melee units start with +2 experience; siege units have -20% combat strength. |
| **Horde** (replaces Warrior Society for the Huns and Mongolia) | Horseback Riding | Medium | +50% mounted-unit production; newly trained mounted units start with +3 experience; +100% gold from pillaging improvements; -50% war weariness; **-25% research output**. |
| **Naval Warfare** | Sailing | Low | +50% production and +2 experience for newly trained military ships, including transports. Workboats receive neither bonus. |
| **Feudal Retinues** | Feudalism | Medium | +4% land military unit production per Farm worked by the city, including siege units. Six worked Farms give +24%. |
| **Professional Army** | Military Tradition | High | Units start with +5 experience. |
| **Conscription** | Military Science | Medium | +35% production for all units. Food surplus also produces military land units, stopping growth while they are trained. Ships do not use this food conversion. |

Horde uses Warrior Society's existing slot, keeping five military choices for
each civilization. The Huns and Mongolia start with Horde when its technology
is available. It replaces the melee experience bonus and siege combat penalty;
unique powers remain separate. The research penalty multiplies research output
by 75%, after normal research modifiers, with integer rounding.

The Huns start with two workers instead of one. Their homeland's sheep tile
`(98, 51)` becomes grassland, `(99, 50)` becomes a plains hill and `(100, 51)`
receives sheep. These permanent terrain changes apply to all five scenarios
and also benefit later Mongolia. Modu's unit-building preference rises from
35 to 50, his main war random threshold falls from 50 to 35 and his nearby
enemy power threshold rises from 120% to 140%. Their starting army consists of
**eight Horse Archers, four Light Spearmen and two Archers**. Six Horse
Archers are assigned to city attacks and two to pillaging. The Huns also
start with one Settler and two Workers.

The Mongol birth army includes six Keshiks, two Horse Archers, two Crossbowmen,
one Longbowman, two Pikemen and two Catapults. The Pikemen provide a front line
for the Catapults. The same army arrives if the Xiongnu inherit the Mongol birth.

On both XL starts, the AI Huns send a European army into the Pontic steppe
in AD 380 with ten city-attack Horse Archers and four pillagers. In AD 440,
holding a city acquired during the campaign in the Pontic or Danubian region
brings eight more city-attack Horse Archers, four pillagers and four Catapults.
The army prioritizes the Danube and Balkans from that point, then Italy and Gaul
as openings appear. Pillagers raid near the current objective and retain the
Huns' recovery on pillage. Campaign orders expire in AD 530.

The campaign AI chooses objectives without considering administrative capacity
and keeps captured objectives. The cities add their usual administration costs,
so overextension can weaken production and stability and lead to collapse.

Tribal System and Conscription's production bonuses include workers, settlers,
and missionaries. Conscription's food conversion is limited to military land units;
it does not grant an additional drafting ability.

### Indigenous American starts

The 800 BC start includes a small Preclassic Maya settlement at Nakbe. In
600 AD and 900 AD, Maya control Yax Mutal and Chich'en Itza, including the
existing local units, rather than leaving these towns under the generic Native
faction. These authored Maya starts do not trigger a second historical birth.

**Mississippian Chiefdoms** represent the related eastern North American
chiefdoms collectively. They use the existing Native American civilization's
art and units, with a generic **Paramount Chief** title. They have a dedicated
major slot and a **900 AD birth** in the 3000 BC and 600 AD games, where they are
not selectable; the Huns can still spawn
independently. The 900 AD map starts with a small Cahokia settlement. The
1453 AD map uses Etowah and Natchez, with Etowah as capital, rather than
repopulating abandoned Cahokia. Their homeland, expansion priorities and city
names cover the Mississippi basin and southeast. They use standard victories.
See the [Etowah site](https://gastateparks.org/EtowahIndianMounds) for its
continued occupation through this later period.

**Adena Tribes** are playable in the **800 BC** scenario, using that regional
slot with a distinct civilization identity. A settler, worker, two Woodland
Warriors, scout and 40 gold begin in the Ohio Valley at (26,45). Starting
technologies are Agriculture, The Wheel, Pottery, Hunting and Mysticism; The
Wheel is retained as Pottery's game-tree prerequisite. Institutions are Tribal
System, Despotism, Self-sufficiency, Warrior Society and Ancestor Cult.
**Earthwork Builders** grants +1 production from river farms. The **Woodland
Warrior** replaces the Warrior at the same cost and strength, adding +50%
forest defense. The **Burial Mound** replaces the Monument and adds +1
happiness, retaining its cost, culture and Calendar obsolescence. Existing
Native American art is reused. Geographic river names represent settlements
whose ancient names are unknown. Adena represents Early Woodland communities,
not a documented unified state. It remains Adena, uses standard victories and
does not receive a second birth in 900 AD. It does not coexist with the
Mississippians in this scenario. Its country name changes from Adena Tribes to
Adena Confederation under Republic or Democracy, Adena Kingdom under Monarchy,
and Adena State under Dictatorship. See the [NPS overview](https://www.nps.gov/articles/000/ohio-s-prehistoric-past.htm).

These changes require a new game because the player-slot layout has expanded.

### Medieval ships

Triremes have **3 strength** and no longer receive a special bonus against
Galleys. They upgrade to the **War Galley**, which requires Machinery, Compass and
Sailing and has **4 strength, 3 movement, no cargo**, and a base cost of 60.
War Galleys upgrade to Frigates, keeping the Caravel's exploration role separate.

Galleys upgrade to the **Cog**, available with Guilds and Sailing, with
**3 strength, 3 movement, 3 cargo**, and a base cost of 60. Cogs upgrade to
Galleons. Both medieval ships retain the Galley's ocean restriction.
Caravels, Galleons and later ships retain their existing technologies and stats.
The new ships have distinct [Dromon and Hanseatic Cog models](NavalUnitArt.md).
Start a new game after installing these units: the additional unit and unit-class
entries change Civ4's saved array sizes, making earlier saves incompatible.

### Islamic expansion event

Arabia's birth flips are confined to the Arabian Peninsula (x=73-82, y=30-37, intersected with the normal birth area). Egypt, Sinai, the Levant and Iraq must be conquered. This applies to city, culture and unit flips, warnings and map hints without changing the stability core. AI Arabia retains its extra 60 war-target points per Egyptian-region city.

Arabia starts with **two Settlers, two defending Longbowmen, and one field army of three Swordsmen, two Camel Archers, two Catapults and one Spearman**, in normal births including the 600 AD scenario. Existing later-scenario positions are unchanged.

When Islam is first founded in **any Arabian city**, Arabia automatically joins the Islamic cause. Mecca is not required. If another country founds Islam, it chooses between **joining** and **suppression**. Joining adopts **Islam, Monarchy, Theocracy (Legitimacy), and Holy State** without additional anarchy, converts all owned cities, and expels their other religions using the normal expulsion rules. Economy and Military civics are unchanged. The full expansion event below applies to the joining country, regardless of civilization. This replaces Arabia's former permanent conquest-conversion power.

AI founders join with an **85%** chance when unaffiliated, **25%** when following another religion, and **100%** when already Islamic. Human founders outside Arabia receive an owner-addressed decision; its effects are synchronized.

Suppression expels Islam from the founder's cities and raises a barbarian army of **10 units** near its holy city: **2 Longbowmen, 3 Axemen, 3 Camel Archers and 2 Light Spearmen**. The army cannot move that turn. Arabia instead adopts the Islamic cause and converts its cities, receiving **population-scaled recruitment packages (see below) for each newly converted city**, including its subsequent birth flips during the rally. If Arabia has not established a city, this rally waits until it does. Arabia has **20 turns from the rally** to conquer Islam's holy city militarily. It receives no full-event benefits before that capture; a timely capture starts the full event with its normal duration. Failure retains the converted cities, adopted civics and troops but grants no full event. During the rally, Arabia automatically declares total war on the holy city's current non-Islamic owner, overriding temporary peace treaties while respecting permanent peace and vassal relationships. Ownership is checked every turn, including changes before Arabia appears. If another country holding the holy city is Islamic, that country receives the full event instead and Arabia's rally ends. AI targeting prioritizes the holy city while its owner is at war with Arabia. This does not grant the full event's wars against met civilizations or peace-lock rules.

The event lasts **300 calendar years plus 10 turns**. The calendar duration is converted once into an expiry turn, then the extra turns are added (normally AD 620 to AD 1020, 40 turns). During the event:

- During the event, the participating country's AI prioritizes military production, targets garrisons of two defenders in its capital and one in other quiet cities, advances with smaller assault groups, and accepts riskier attacks. City targeting also values the population-scaled recruitment reward: each expected recruit adds four target-value points, favoring developed first conquests. Previously rewarded city locations receive no recruitment weighting; normal distance and attack considerations still apply. These AI preferences end immediately with the event.
- Every military conquest by the participating country, and Arabian birth flips during its own event, is converted to Islam. All other religions are expelled and banned using the normal expulsion rules; ordinary religious buildings are destroyed and holy cities retain dormant shrines. Holy State's normal conversion-pacification benefit still applies when eligible.
- Each military conquest during the event also establishes immediate control of the city tile and its eight neighboring tiles. Their foreign plot culture is reset and transferred to the conqueror, with **20 extra culture per tile**. Other city centers are excluded; stored city culture is unchanged. This also applies to recaptures, but not peaceful transfers or suppression-rally conversions.
- Each city's first acquisition through the participating country's military conquest, or an Arabian birth flip grants **one recruitment package plus another per four population**: `1 + floor(population / 4)` packages, each containing **2 Swordsmen, 1 Camel Archer, and 1 Catapult**, even without their normal training prerequisites. Population is measured before conquest losses and Holy State's population reward. Sizes 1–3 grant 4 units, 4–7 grant 8, and 8–11 grant 12. The same scaling applies to newly converted cities during Arabia's suppression rally, using their population before conversion. Reinforcements have no movement remaining that turn. Recaptures grant no further troops; the saved history uses city locations, including conquests before the event. Other gifts, trades and peaceful transfers grant no event rewards.


The **full jihad event, for any recipient civilization**, provides three named campaign armies. The suppression rally alone grants none:

| Unlock | General | AI campaign priority |
| --- | --- | --- |
| Full event begins | Khalid ibn al-Walid | Levant, then Iraq |
| First distinct military conquest during the event | Amr ibn al-As | Egypt, then North Africa |
| Third distinct military conquest during the event | Sa'd ibn Abi Waqqas | Iraq, then Persia |

Khalid's minimum army is **3 Swordsmen, 2 Camel Archers, 2 Catapults and 1 Spearman**. Amr receives **one additional Swordsman and one additional Catapult**, giving a minimum of **10 units**; Sa'd receives one fewer Catapult, giving a minimum of **7 units** (3 Swordsmen, 2 Camel Archers, 1 Catapult and 1 Spearman). These fixed adjustments apply after population scaling; restoring one Swordsman to Sa'd adds one unit to the previous three-army allocation. The initial army reuses eligible starting troops at the capital and fills shortages. Later armies incorporate the unlocking capture's normal population-scaled recruitment, topping up each unit type to the minimum instead of also awarding a separate capture army. They assemble in an owned city nearest their regional front. Each general immediately attaches to a Swordsman, granting the normal Warlord promotion and standard shared Great General XP to eligible friendly units on that tile. Campaign troops cannot move on arrival.

Only first military captures of previously unacquired city locations during the active event count. Birth flips, gifts, trades, recaptures and pre-event conquests do not advance the unlocks. Each general arrives once. AI armies pursue reachable, revealed enemy cities in their assigned regions, then help elsewhere when no regional target is reachable. Campaigns do not declare additional wars. Routine garrison selection never detaches an attached jihad general. Campaign armies supply at most one dedicated local guard, or two under immediate local threat, and retain at least four troops in the field group. Detached guards leave their campaign and become city-defense units, so later armies count them toward the same local limit. A smaller army may hold together to defend an otherwise undefended city in a local emergency; it is not split into further guards. Different campaign armies do not automatically merge; nearby unassigned reinforcements can join, and conquest recruits inherit the nearest surviving campaign on their landmass. Orders persist after a general dies, without a replacement reward, and end when the event expires. Amr prioritizes Thebes and Kem Kasir, then other northern Egyptian cities, then the Mediterranean coast westward into Libya and Tunisia. These reachable, revealed enemy targets take precedence over generic staging and opportunistic movement; Nubia and inland Africa are secondary once no such target is reachable. Local defense, healing and assaults at the ordered target remain available. Egyptian conquest recruits prefer his surviving field campaign on the same landmass, falling back to the nearest campaign if none remains. Amr and Sa'd each receive one separate Longbowman and one separate Spearman as city-defense escorts, beyond their field-army allocations. AI escorts follow their assigned general's campaign and settle in Egyptian cities for Amr, or Iraqi/Persian cities for Sa'd, when a garrison is needed; they have no campaign assignment and do not merge into the field army. Human recipients control the same extra units freely. Escorts revert to ordinary city-defense behavior when the campaign is gone or the event ends. Unlocks and assignments are saved. Human recipients receive the same armies, attached generals and XP with free movement control. In-game balance and multiplayer validation remain pending.

These are compressed early-conquest campaigns, not exact dated reenactments. The peninsula-first approach follows the broad expansion from Arabia into Byzantine and Sasanian lands described by [the Metropolitan Museum of Art](https://www.metmuseum.org/essays/the-birth-of-islam).

- Arabia receives **one Settler** when it militarily captures Cairo during the event. The bonus is granted once, regardless of the city's current name; peaceful transfers and repeated captures grant no additional Settler. It cannot move on its arrival turn.
- The participating country immediately declares total war on all met non-Islamic countries, and checks for new contacts each turn. A team with any living Islamic member is exempt. The event overrides ordinary peace treaties, while scenario-level permanent peace and the participating country's own master/vassal relationships remain respected. Event wars, including newly involved defensive-pact/master/vassal belligerents, cannot be ended through peace, third-party mediation, capitulation or scripted peace until expiry.

Start and end announcements name the participating country and are addressed to nearby players: its team, event enemies, and countries with a city within 16 map-distance units of Islam's holy city or a participating city. Expiry stops forced conversion, recruitment and war declarations, and removes the event peace locks. Existing units, city religions/bans, adopted civics and state religion remain; ongoing wars become negotiable rather than ending automatically. Duration, troop counts and message radius use `RFCMP_ARABIAN_JIHAD_*`; suppression armies and the conquest deadline use `RFCMP_ISLAM_*` in `GlobalDefines.xml`. Pending founding decisions, the rally deadline, event timing, war locks and conquest history are saved and shared by multiplayer peers; runtime multiplayer validation remains separate.

When **Arabia's own jihad expires**, its caliphate divides into new successor civilizations: **Abbasids** in Iraq, Persia and Arabia; **Fatimids** in Egypt, the Levant and eastern North Africa; and **Umayyads** in western North Africa and Iberia. Cities outside these regions join the geographically nearest realm region, including across the world's wraparound boundary. These are approximate geographic realms, not a recreation of their exact historical borders or dates. Only Arabian cities are divided, and a realm appears only if it receives at least one city. With only one represented region, Arabia becomes that single successor realm. Each successor realm receives at most **4 cities if one realm appears, 6 each if two appear, and 8 each if three appear** at partition. Surplus cities become independent. Cities near the historical realm centers are retained preferentially, and each appearing realm keeps at least one city. This limit applies only to the partition.

Human Arabia chooses which eligible realm to continue governing. AI Arabia keeps the Abbasids when represented, otherwise the more populous remaining realm. The chosen realm retains the player's connection and diplomatic identity. Each other realm becomes an independent civilization in a reserved new slot, inherits known technologies, civics, state religion and existing foreign wars, and starts at peace with its siblings. Gold and each unit class are divided approximately by regional population; transports retain their cargo, and forces redeploy to their realm's cities or ports with no movement remaining. The partition grants no new army or conquest rewards. Each realm chooses an existing capital near its historical center. Regional stability data is updated and stability starts at +5. Successors use standard victories rather than Arabia's historical goals. A human decision remains pending across saves and is resolved once on every multiplayer peer; multiplayer runtime behavior remains unverified.

The canonical partition causes neither city-loss stability penalties nor conquest stability rewards. Foreign-land and missing-homeland-city counters are cleared until the next regular recount.

### Religion

| Civic | Required technology | Upkeep | Effects |
| --- | --- | --- | --- |
| **Ancestor Cult** | None | None | +1 culture from monuments, including civilization-specific replacements. Allows a state religion; -1 state-religion happiness cancels its normal +1 bonus. |
| **State Religion** | Monotheism | Low | +1 happiness in cities with the state religion; +100% production for its missionaries and +25% production for its religious buildings. |
| **Holy State** | Theology | High | Doubles religious administrative effects and strongly resists foreign religious spread; an additional -1 happiness per non-state religion. Conquered cities are pacified by conversion. |
| **Tolerance** | Liberalism | Low | Removes unhappiness caused by foreign religions and different-religion diplomatic penalties involving your country. Countries with a different state religion have +2 relations toward you, except under State Atheism. The bonus requires both countries to have state religions. +5 percentage points to incoming religion spread chances through trade routes. Allows training missionaries of all religions. |
| **State Atheism** | Scientific Method | High | +10% research and +10% production; -1 happiness in all cities. Religious buildings have no effects; religions cannot spread in your cities. |


Tolerance adds **5 percentage points** to incoming trade spread for each missing religion and route after all culture and holy-city penalties (before rivalry and infrastructure efficiency). A chance otherwise reduced to zero becomes 5% before these factors; domestic routes also qualify. State Atheism and other spread restrictions still apply.

Missionaries can only be trained for your state religion, unless you adopt **Tolerance**. Without either a state religion or Tolerance, no missionaries can be trained. This also applies to production already in progress.

When **Christianity is founded**, the **two closest eligible Mediterranean coastal cities** also immediately receive it. The founding city is excluded. Selection uses actual adjacent Mediterranean water, excluding the Black Sea and Red Sea, and respects State Atheism, city bans and non-state-religion spread restrictions. Fewer than two cities are converted if insufficient eligible cities exist. These conversions use the normal Christian/Jewish replacement rule.

**Christianity and Islam** multiply the base trade-spread chance remaining after cultural and holy-city penalties by **1.5**. They then receive **+10 percentage points only in cities without religion**; Christianity also receives this flat bonus in cities containing only Judaism. The flat bonus can raise a zero chance, while the multiplier cannot. Tolerance adds its separate +5 percentage points after multiplication. If the receiving city contains the other religion, Christian-Islamic rivalry reduces the resulting trade chance to **25%** and missionary success to **50%** of its normal value. Trade chances are then multiplied by infrastructure efficiency and rounded down; a valid route is required. These rules apply worldwide, without civilization or region restrictions.

Successful Christian spread through trade or a missionary into a previously exclusively Jewish city has a **50%** chance to remove Judaism. The Jewish holy city is exempt. This replacement does not ban Judaism.

**Expel Religion:** A missionary in an owned city containing its religion can be consumed to remove all other religions and destroy their ordinary religious buildings. A holy city retains its holy status and unique shrine, with a grey holy-city symbol. The religion counts as absent and the shrine has no effects, including income, specialists and Great Person points. Spreading the religion there again restores full holy-city status and shrine effects; destroyed ordinary buildings must be rebuilt.

Expelled religions, including holy religions, are banned from trade, missionaries, events and scripted spread until the city changes owner. Adopting a new state religion immediately lifts all bans for that religion in all owned cities, without automatically spreading it. Bans and dormant holy-city status survive saving and loading; changing owner alone does not reactivate the religion. An action with no removable religions is unavailable.

Holy State pacification: If your state religion was absent at conquest, spreading it once ends occupation, adds +1 population and restores one building destroyed in that conquest if it can currently be built. Holy State must be active at conquest and conversion, with the same state religion. Each recapture checks eligibility anew; pending rewards survive saving.

Each **non-state religion present in a city causes -1 happiness by default**.
Without a state religion, this applies to every religion present. Tolerance
removes this religious unhappiness without granting extra happiness. Other
non-state-religion happiness bonuses offset the baseline penalty. Holy State
adds another -1, for a total of **-2 happiness per non-state religion**.

State Atheism disables a state religion; the other four Religion civics allow one.

Under State Atheism, religious buildings remain owned and retain their place in
wonder limits, but their effects are disabled, including happiness, production,
commerce, obsolete-safe culture, shrine income, free specialists, and great
person generation. Their effects are restored when leaving the civic. Religious
buildings are identified by their religion or religion prerequisite.

Atheism blocks natural, missionary, event, and scripted religion spread. Existing
religions remain, including after city ownership changes. Founding or relocating
a holy city is preserved as a separate action.

## Starting civics

Every playable civilization, including Byzantium in the 600 AD scenario, has a
profile for all five civic columns. Profiles apply to human and AI players at
scenario initialization or their initial spawn, after starting technologies and
before scripted starting units. Unavailable civics use explicit fallbacks;
no extra technologies or anarchy are introduced.

Profiles cover all five scenarios and do not override subsequent player choices.
Existing civilizations in saved games keep their current civics. See
[StartingCivics.md](StartingCivics.md) for all profiles and fallback rules.

## Democratic elections

While Democracy is active, **global turn multiples of five** (ten on XL) have a
**10% chance** of an election changing one eligible non-government civic column.
The government remains Democracy. Manual civic changes use the normal revolution
rules, and adoption preserves the player's selected civics. Leaving Democracy
still adds **two turns to normal revolution anarchy**, respecting anarchy immunity.
On a successful election roll, one other column with an available alternative is
selected, then a different civic the player can currently adopt. If no column has
an alternative, there is no change. Human players receive an addressed notification.

Each election also opens a civic-specific announcement with a single **Adopt** button. Its tooltip says only **Adopt [civic]**. The result applies immediately; acknowledging the popup does not change synchronized game state. English and German announcements include a little satire about the winning policy.

Democracy ignores all **negative civic combination stability modifiers**, including Plutocracy with Planned Economy and Theocracy with Tolerance. Positive combination bonuses remain active. Other stability losses still apply.

The game uses its synchronized random generator for the election chance and both selections. The
government remains Democracy, and elections have no additional transition
stability penalty.

## Civic stability

### Dynastic inheritance

Independent and other minor states cannot inherit or be inherited. Human players
receive an explicit inheritance announcement when involved or in contact with
the collapsing country; this distinguishes inheritance from fragmentation.
The human heir also receives an addressed acknowledgement popup.

When a monarchy with a state religion collapses, it has a **50%** chance to be
inherited instead of fragmenting. An heir must be a living monarchy with the
same state religion, at least **0 stability**, and at least one city on the
continent of the collapsing monarchy's capital. Eligible heirs are selected with deterministic weighted odds: established dynastic
ties and accumulated influence increase a candidate's weight. There is no size requirement. Capitals must be within **12 map
tiles**, and every inherited city must be within **12 tiles** of a city already
owned by the heir (`RFCMP_MONARCHY_INHERITANCE_MAX_DISTANCE`). If even one city
is too distant, that candidate cannot inherit the realm. The heir receives every city
and unit of the collapsed realm. If no heir qualifies or the chance fails, the
normal collapse rules apply.

The following combinations contribute to base stability:

| Combination | Stability |
| --- | ---: |
| Tribal System + Despotism | +1 |
| Monarchy + Theocracy | +1 |
| Plutocracy + Planned Economy | -1 |
| Republic or Democracy + Rule of Law | +2 |
| Monarchy + Feudal Retinues | +2 |
| Theocracy in Legitimacy + State Religion or Holy State in Religion | +2 |
| Plutocracy + Market Economy | +1 |
| Theocracy in Legitimacy + Tolerance | -3 |

Theocracy with State Atheism gives land units +15% combat strength against
countries of any state religion, and still against barbarians. The bonus does
not apply against countries without a state religion. Religious buildings each
cause -2 happiness even while State Atheism suppresses their positive effects;
technologically obsolete buildings still do not count. There is no happiness
bonus for buildings of your own state religion. The combination selects bespoke
names such as **Pontificate of Reason** and **Holy Empire of Reason**. This combination causes no inherent stability penalty.

Matching contributions add together, with an overall limit of **-5 to +5**.
Other combinations contribute zero. This is a base-stability modifier recalculated
every three turns, not a permanent gain or loss accumulated every turn.
Actual happiness and economic performance continue to affect stability through
the existing general systems.

Anarchy applies a temporary stability penalty while it lasts, with no additional
lasting stability deduction.

The overhaul removes:

- Fixed stability values assigned to individual civics.
- Automatic government-specific stability rescue and threshold bonuses.
- The “outdated civics” penalty and Democracy's old transition instability.
- Market Economy's special depression mechanic and contagion through open borders.
- The eight-turn crisis after leaving Planned Economy.
- Extra religious-city penalties specific to State Religion and Holy State.
- Nationalism's separate foreign-culture stability threshold.
- The extra jail-construction stability bonus specific to Dictatorship.
- Civic bonuses from the removed Expansion column for vassals, distant cities,
  conquest, and trade/economy.

See [CivicStability.md](CivicStability.md) for the reasoning and save-game
behavior, and [CivicEffects.md](CivicEffects.md) for implementation details.

## Civilization spawns and flips

### Regional successor kingdoms

Both XL starts use the same regional successions. Dates are applied on the
first game turn at or after the listed year. In 490 the Franks, Visigoths,
Ostrogoths and Vandals claim cores in Gaul, Iberia, Italy and Africa.
Byzantine Africa (535), Lombard Italy (570) and the establishment of Wessex
(600) follow. Arabia can take Carthage in 705 if it is still active. In 720
Asturias and Al-Andalus establish separate cores in Iberia. The Carolingian
settlement follows in 800, then the division into West and East Francia in
843, England and Scotland in 925, the Holy Roman succession in 962, and
Castile and Aragon in 1230. East Francia adopts the Holy Roman title under
Christian monarchy from 962.

The schedule grants a capital and nearby historical cities to each founding
realm. A surviving realm can retain holdings outside the affected cores.
A retiring realm can cede additional local cities within its region. The
factions then fight and expand under ordinary game rules.

All grants in a regional event are planned together. One turn before a
transfer, a human losing cities can choose an available successor or stay
with their state. The map is checked again on the event turn. If the player
loses their last city, the available successor taking the most of their
cities is the default. Contested takeovers prioritize displaced players,
then the number of cities ceded and the existing player slot order.

### The two Roman courts

In either XL start, Rome can divide on the first turn at or after 395 AD,
through 425 AD. Rome needs two cities on each side, including Constantinople
in the East and an Italian city in the West. An eligible Rome receives a
warning around 385 AD that lists the cities due to transfer.

The Roman player continues as Western Rome, based in Rome or its largest
Italian city. Eastern Rome starts under AI control at Constantinople and
becomes available for multiplayer joining. It receives the eastern cities and
their defending garrisons, Roman technology and a share of the treasury
based on population. The two courts start at peace and receive a short
grace period before stability can fragment them.

Imperium Romanum ends by AD 395 even if Rome remains united. From AD 430,
the original Roman state faces a growing stability penalty that peaks at −120
from AD 490 to 510 and fades by AD 540. The ordinary civil-war rules determine
whether Rome fragments. Eastern Rome does not receive this penalty.

The XL division follows a provincial boundary through the Balkans and
North Africa and continues east across the map. Roman holdings in the
northeast and farther east pass to Constantinople as well.

AI countries cannot offer or accept voluntary vassalization for **30 turns**
after founding or restoration (`RFCMP_SPAWN_VASSAL_PROTECTION_TURNS`). This
also covers the first 30 turns of a scenario. Wartime capitulation and voluntary
choices by human-controlled teams retain their existing rules.

AI-initiated voluntary vassal offers require Pleased or better relations and a
prospective master's own military power of at least twice the offering team's
power, including its vassals. The offering country must also face either a stronger
major enemy at war, or a known hostile land neighbor with at least 1.5 times its
power and an Annoyed-or-worse attitude toward it. Eligible offers have a 25% chance
per opportunity at Normal speed (12.5% on XL), for both human and AI recipients.
Requested deals, wartime capitulation and dynastic personal unions use their
existing paths.

### Tile tooltips

Hovering over a tile shows the **base country names** of pending civilizations
whose core flip areas or additional scripted flip tiles include it. Each name
appears on its own line in that civilization's color. Your own civilization and civilizations currently alive
are excluded. The labels use names such as **Germany**, rather than an early
dynamic name such as “Germanic Peoples.”

The tooltip reads the core-area rectangles and additional exception tiles from
the same data as the spawn logic. It retains a birth-turn cutoff and does not
predict adjusted spawn delays or whether a particular city is eligible to flip,
so it is an aid to planning rather than a guarantee of a flip.

### Pre-flip unrest

**When the civilization appears**, cities in its core area and exception tiles
receive three turns of unrest using the occupation timer. For the usual
two-phase birth, this keeps unrest active until the city flip. An existing longer
occupation is preserved; a later flip extends unrest until the scheduled turn.

Affected human owners receive a message using the civilization's early dynamic
name, for example **“The [people] are rising up!”** This warning accompanies the inherited flip
system; it does not introduce a separate unit-flipping rule.

### Returning civilizations

Harappa, Babylonia, Carthage, Xiongnu and the Mississippians cannot respawn after
elimination. These slots do not represent later successor states. This restriction
uses civilization identity, so India remains eligible on starts where its slot
is India rather than Harappa. Maya, Inca, Aztec and Inuit returns remain enabled,
as does Rome's return as Italy. Surviving civilizations may continue or relocate
normally; a surviving Xiongnu state can still receive the Mongol replacement army.

A respawn can claim a major civilization's cities only when that owner's
stability is **below -20**. The hidden ten-point stability deduction and the
more permissive exception for the returning civilization's historical capital
are removed.

The owner's current and historical capitals and celebrating cities are
protected; the owner must have at least three cities. A claimed city must have
been founded by the returning civilization, be its historical capital, or have
at least **25% of its city culture**. At stability **from -40 to below -20**,
the city must also have angry citizens, be occupied, or be at least eight tiles
from the owner's capital; the distance condition requires at least four owned
cities. Below -40 this additional condition is waived.

Existing regional limits, minimum claimable city counts and rules for
independent and barbarian cities remain in place.

## Cultural uprisings

Successful cultural revolts in regular civilizations' cities now cause an uprising instead
of an automatic change of owner. The existing cultural-pressure and garrison
checks determine whether it occurs. Historical civilization-spawn flips remain
separate, as does the existing cultural flipping of barbarian and independent cities.

All cultural revolts and flips require one foreign civilization to hold **more
than 50% of the city tile's total culture**. A plurality or exactly 50% is not
enough. Independent and barbarian cities no longer bypass the garrison check or
receive their former increased revolt-test probability; garrison revolt protection
can reduce that probability to zero. Independent cities still need one warning
revolt before a later successful revolt can flip them, subject to game options.
Barbarian cities may flip on their first successful revolt. Historical spawn
flips are separate and do not use these cultural-revolt rules.

- The city loses **25% of its population, rounded up**, but remains at least size 1.
- The rebellious civilization's culture in the city and on the city tile decreases
  proportionally to the population lost. Other civilizations' culture is preserved.
  In a size-one city, rebellious culture decreases by 25% without population loss.
- **Two barbarian units per lost population point** appear on adjacent, passable
  land tiles without cities or non-barbarian units. They are distributed across
  eligible tiles and may stack. If no eligible tile exists, no units appear.
- Rebels use the strongest standard melee, archer, or gunpowder infantry type
  unlocked by the owner's technologies; strategic resources are not required.
- The city enters unrest using the base revolt occupation duration. Its garrison
  is not automatically damaged by this uprising.

Size-one cities spawn no rebels. The No Barbarians option suppresses rebel units,
while the population, culture, and unrest effects still apply. The owner receives
a message with the actual losses and number of spawned rebels. Barbarians can later
capture the city through combat; cultural pressure cannot directly transfer it.

The culture reduction normally lowers the foreign share, but a city with no
other culture can remain entirely foreign in percentage terms. Culture on nearby
tiles and existing units is not erased. The mechanism uses shared game state
and fixed unit/tile iteration order; multiplayer runtime validation is pending.

## Relocating conquered cities

The conquest popup offers **Relocate (receive a settler)** when more than **25%**
of the captured city's stored culture belongs to your team. This is city culture,
not tile culture; the comparison uses its unrounded stored value. Exactly 25%
does not qualify. The option is available only during the turn of acquisition.

Relocation removes the city and all its buildings and grants one settler of your
civilization on that tile, with no remaining movement for the turn. Normal
territory rules can move it to a valid tile when removal changes ownership.
Other units and tile culture follow the normal city-removal rules. This uses
city disbanding rather than the razing-specific diplomatic and event penalties.
Keeping, razing (where permitted), gifting and inspecting retain their usual options.

Eligible population-one cities receive the choice rather than automatically
being razed. No City Razing, One City Challenge and city-elimination modes
retain their restrictions. AI capture decisions are unchanged. Relocation uses
the existing synchronized city-task network message and rechecks eligibility
when executed; no new saved state or task-index changes are introduced.

## Production rushes

- **Serfdom** can sacrifice population to finish units, but cannot use this rush
  for buildings or projects.
- With **Banking**, gold can immediately finish a unit. The completed unit is a
  **mercenary**: it starts with one to three valid random promotions, cannot
  gain experience or further promotions, and cannot upgrade.
  Mercenaries do not consume free-unit or free-military-unit allowances. Each
  pays its regular unit cost plus a 100% surcharge, before difficulty modifiers.
- With **Corporation**, gold can also finish buildings.
- **Conscription** sends surplus food into production while training military
  land units. Food is therefore not stored for city growth during that production.

All mercenary random choices use Civ4's synchronized game RNG and are made while
the gold-rush command completes, so no additional persistent city state is used.

## Dynamic country names

Country names reflect government, legitimacy, economy, state religion, and
empire size. Existing vassal and colonial naming takes priority. Names refresh
after civic/religion changes and once per player turn.

The catalogue contains **569 entries covering 358 distinct English/German name
pairs**. Names are written individually, using historical identities where
appropriate and plausible alternate-history names elsewhere. A name need not
encode every active civic.

Examples include the **Holy Roman Empire**, **Hanseatic League**, **Commonwealth
of England**, **Batavian Republic**, **Novgorod Republic**, **North Sea Empire**,
**Celestial Empire**, **Heavenly Kingdom of Great Peace**, **Land of the Four
Quarters**, **Regno d'Italia**, **Nile League**, and **Union of Bharat**. Different civic
combinations can intentionally share the same natural country name.

See [CountryNames.csv](CountryNames.csv) for the catalogue and
[CountryNaming.md](CountryNaming.md) for selection rules. English and German
names are provided; French, Italian, and Spanish use English fallbacks for the
new country-name entries.

Harappa and the five XL Indian civilizations retain ten civic-dependent forms
as fallbacks, with full translations in all five languages. Historical names
now take precedence for monarchies with a matching date and capital region,
except under Planned Economy. Coordinates below refer to the XL 200 x 110 map;
other dimensions are normalized to that grid. Renaming has no gameplay effects.

| Civilization | Historical identities and selection conditions |
| --- | --- |
| Magadha | Eastern capital `(150..152, 63..66)`: Magadha from 800 BC; Nanda 362-322 BC (2+ cities), Maurya 321-186 BC (3+), Shunga 185-74 BC (2+), Kanva 73-29 BC, Gupta AD 320-549 (3+), and Buddhist Pala 750-1161 (3+). These names require a non-Islamic monarchy. |
| Magadha, western capitals | Kosala at Ayodhya `(149, 66)` in 600-301 BC; Harsha with a capital near Kannauj `(147..149, 64..67)` in AD 606-647 and 3+ cities. |
| Delhi | Islamic monarchy with capital in `(144..147, 63..67)`: Delhi Sultanate from 1200; with 3+ cities, Mughal Empire from 1526, interrupted by Sur in 1540-1554. |
| Bengal | Islamic monarchy with capital in `(153..157, 62..67)`: Bengal Sultanate from 1350; Nawabate of Bengal from 1717. No Mughal annexation or provincial status is implied. |
| Chola | Non-Islamic monarchy with capital in the Tamil core `(147..149, 51..54)` from 850 retains Chola; a Hindu capital at Madurai `(147, 51)` selects Pandya in 1279-1334, or an Islamic monarchy there selects Madurai Sultanate in 1335-1377. |
| Vijayanagara | Non-Islamic monarchy with capital in its original core `(144..146, 55..58)` from 1336 retains Vijayanagara; a relocated capital near Mysore `(145, 53..54)` selects Mysore from 1610. |
| Southern territorial successors | Chola or Vijayanagara with no more than two cities and a Hindu capital at Madurai from 1565 selects its Nayaka kingdom; at Thanjavur `(147, 52)`, Nayaka from 1565 and Maratha from 1676. |

These are historical and territorial naming associations, not claims that every
state was the direct political continuation of its predecessor. Early dates
are approximate; thresholds and region boxes are gameplay choices. Existing
empires can survive their historical defeat dates. Republican, democratic and
dictatorial alternatives keep civic-specific names rather than adopting a
royal dynasty. Harappa keeps descriptive names: its script and political
institutions do not justify assigning a known later dynasty as its successor.

The selection preview passes the scenario's palace location, city count and
year to the same DLL rule as live naming. Future Indian births use their
authored birth year, capital and intended starting faith; their eventual live
name still reflects the cities, available civics and religion at that time.
Regenerate both catalogues with
`python tools/build_indian_civs.py --country-names-only`.

Historical references: [Harvard's pre-Mauryan chronology](https://timelinesouthasianhistory.hsites.harvard.edu/pre-mauryan-age),
[the Mauryan Empire](https://education.nationalgeographic.org/resource/mauryan-empire/),
[Shunga and Kanva](https://ebooks.inflibnet.ac.in/icp01/chapter/sunga-kanva-and-satavahana-dynasties/),
[Gupta and Harsha](https://www.metmuseum.org/ko/toah/ht/06/ssn.html),
[Pala](https://en.banglapedia.org/index.php?title=Pala_Rule),
[Mughal and Sur succession](https://www.metmuseum.org/de/toah/ht/08/ssa.html),
[Bengal's nawabi regime](https://en.banglapedia.org/index.php?title=Murshid_Quli_Khan),
[Chola and Pandya](https://education.nationalgeographic.org/resource/three-crowned-kings-tamilakam/),
[Madurai Sultanate](https://dindigul.nic.in/history/),
[Thanjavur Nayakas](https://thanjavur.nic.in/nayaks-history/),
[Thanjavur Marathas](https://thanjavur.nic.in/marattas-history/),
[Mysore's Vijayanagara connection](https://whc.unesco.org/en/tentativelists/5895/),
and [Harappa's archaeological context](https://www.harappa.com/content/brief-introduction-ancient-indus-civilization).

## Korea

Korea is playable from the 800 BC scenario onward, starting as Korean
Chiefdoms. In the 3000 BC scenario it is not selectable and spawns around
800 BC as an AI civilization. It has established regional
starts in 600 AD, 900 AD and 1453 AD. Food, copper and coastal fish support a
compact peninsula economy. Its existing Hwacha and Seowon remain available.
See [the Korean starts and historical goals](800BCScenario.md#korea-across-the-scenarios).

## Installation and multiplayer

1. Copy the **`Awakened RFC`** folder into Beyond the Sword's **`Mods`** directory.
2. Keep that folder name: the included scenario files reference it. The original
   RFC MP mod can remain installed alongside this fork.
3. Load Awakened RFC from the game's mod menu, or use
   [Launch Awakened RFC.bat](<../Launch Awakened RFC.bat>). The launcher currently
   points to the standard Steam installation path; adjust it for other locations.
4. Choose an included scenario: **3000 BC**, **800 BC**, **600 AD**, **900 AD**, or **1453 AD**.

All multiplayer peers need the same mod assets, Python files, XML, and DLL.
Gameplay code uses synchronized game state and election randomness; multiplayer
runtime validation of the overhaul is still pending.

Start a new game when adopting changes to XML civic modifiers, since old saves
can retain cached player/city bonuses. The new stability combinations take effect
at the next base-stability recalculation in an existing save. Removed crisis
countdown fields remain readable but no longer impose penalties; past stability
changes are not retroactively rewritten.

## Building the game DLL

Use the original **32-bit VC7.1 toolchain**, Python 2.4, and Boost.Python 1.32
for compatibility with Civ4's runtime.

See [AGENTS.md](../AGENTS.md) and [BUILDING.md](<../Awakened RFC/CvGameCoreDLL/BUILDING.md>)
for prerequisites and the compilation routine. The configured build copies the
rebuilt DLL into the workspace mod and the installed mod folder. Close Civ4
before rebuilding so the installed DLL can be replaced.

### Modern era and future research

Global warming and air units, including missiles and nuclear weapons, are
removed. Three separate repeatable research fields improve happiness, health
or combat strength; each field's costs increase by 35% per completion. Military
Research ends at +15%. A very expensive AI/automation branch unlocks six new
city buildings. Welfare-state policies are not implemented yet.
See [rules, costs and implementation details](ModernEra.md).

### 900 AD settler start

France, Spain, Germany, Russia, England and the Vikings start together with
settlers and their medieval armies, without predefined cities. Spain starts in
Asturias in the north, providing a base for expansion south. Other regions use
an adapted 600 AD world. Later civilizations retain their normal births.
The Abbasids, Tulunids, Aghlabids and Umayyad Emirate of Córdoba are established,
selectable states with cities, capitals and armies appropriate to 900 AD.
The Fatimid caliphate does not yet exist; its historical foundation was in 909.
Seville, Badajoz, Toledo and Zaragoza represent autonomous Muslim city rulers.
Spain starts at war with their dedicated minor-state team, leaving unrelated
independent cities elsewhere outside that starting war.
See the [starting forces and setup notes](900ADScenario.md).

### 1453 AD start

The 1453 scenario begins immediately after the Ottoman capture of Constantinople,
with 109 cities and all 26 established major civilization slots selectable.
Period names and profiles represent the Mamluks, Ming, Muscovy, Italian states,
the Ottomans and their contemporaries. America keeps its usual future spawn.
See the [roster, map abstractions and setup notes](1453ADScenario.md).

### Food-transfer accounting

Each booked shipment has an equal export debit and import credit; rounding is
shared rather than performed independently by its endpoints. Raw trade food
therefore sums to zero across the participating cities. Growth speed need not:
small cities have cheaper population thresholds, granaries retain food, and
technology penalties affect positive surplus differently from starvation.
Redistributing food can increase population growth without increasing food
production. Imports from foreign cities also need not balance exports within
one country; the balance is global.

### Armed-slave upgrades

Slave units can upgrade directly to the most advanced armed-slave tier unlocked
by their team. Earlier armed tiers are no longer offered once a newer weapon
technology is known; normal upgrade costs and city requirements still apply.

Armed-slave equipment costs increase by weapon tier, before normal upgrade
discounts and AI adjustments:
The destination tier alone determines the price: direct upgrades do not pay
for skipped weapon tiers. Existing free-upgrade unique powers still apply.

| Armed-slave tier | Technology | Strength | Equipment gold |
| --- | --- | ---: | ---: |
| Bronze weapons | Bronze Working | 3 | 15 |
| Swordsman | Iron Working | 4 | 25 |
| Maceman | Machinery | 5 | 40 |
| Musketeer | Gunpowder | 7 | 60 |
| Rifleman | Rifling | 10 | 80 |
| Infantry | Assembly Line | 14 | 100 |
| Modern infantry | Robotics | 20 | 130 |

All tiers remain melee-class slave units with cannon fodder and quarter upkeep;
firearm tiers retain their matching firing animations. The final tier remains
a foot soldier rather than a mechanized vehicle. Revolts and garrison
suppression calculations use the strongest tier the owner has unlocked.

All slave tiers share the unarmed slave's distinctive body, with era-specific
weapons and animations, mixed figure variants and irregular formations. See [slave unit art](SlaveUnitArt.md)
for the tier roster, source credits and a static preview.

## Eskimos and the frozen north

The Eskimos are a fantastical umbrella civilization, selectable only in the 800 BC start.
They begin on the eastern Siberian coast at (122, 61), with one Settler and three Arctic Hunters. Their homeland and preferred polar-bear spawning region cover northeastern Siberia. Sparse deer, fur, fish and silver deposits enrich the Arctic without replacing existing resources. Nanuk is a fictional ruler using the existing Sitting Bull portrait.
They start with only Fishing and Hunting in both cases. In the 3000 BC
scenario, they are not selectable and appear in 800 BC with the same three units.
They are absent from later starts.
They use standard victories rather than another civilization's historical goals.

- The **Cooling house** replaces the Granary, retaining its food storage but providing no health bonus. It adds one food to each tundra or snow land tile worked by its city.
  Lakes qualify; overlapping terrain categories and city radii do not stack.
- Sea tiles provide one extra production; lakes do not qualify for this power.
- Cities founded outside snow or tundra produce half their normal local
  food, before consumption. Food shipments retain their ordinary transferred amounts.
- Eskimos may found cities on any snow or tundra tile, with the same minimum
  spacing of one tile as other civilizations. Ownership, peaks and other normal
  restrictions still apply.
- Ordinary improvements follow the standard terrain and irrigation rules;
  the former Eskimo exception for ordinary Arctic improvements is removed.
  Legal farms and mines still use snowy art on cold terrain.
- All civilizations gain +1 food and +1 commerce on snow or tundra land next
  to any sea or lake tile, representing seals and walruses. Diagonal water
  counts, the bonus applies once per land tile, and peaks receive no bonus.
- Cities on tundra gain +1 health; cities on ice (snow terrain) gain +2 health.
  This cold-climate bonus applies to all civilizations.
- The **Arctic hunter** replaces the Scout: strength 2, two moves, cost 30,
  available from the start and trainable in every era, even when ordinary
  Scouts become obsolete. It uses recon promotions, has no upgrade successors, and
  has a 50% withdrawal chance against animals when attacking or defending.
  Defensive withdrawal prevents the lethal blow and leaves the hunter on its
  current tile.
- Only Arctic hunters can build **Hunting grounds** (Hunting) and **Deep
  archives** (Mining), and only for Eskimos. The unit is consumed when the
  improvement finishes, not when construction starts. The three starting hunters are
  assigned building, city defense and reserve duties by the AI. Spare hunters
  can build nearby improvements, while idle builders return to military service.
  Hunters can also be trained for ordinary attack, reserve and garrison roles.
  AI construction values account for yield losses on neighboring Hunting grounds;
  optional road coverage preserves their supporting habitat.
- Workers (including unique replacements) and Arctic hunters can use **Pillage**
  to remove their own non-permanent improvements completely. This costs normal
  pillaging movement, gives no gold and does not consume the unit. If no
  improvement remains, another Pillage action removes the road or railroad.
- **Hunting grounds** can be built on flat snow or tundra. Each
  pair of adjacent snow or tundra tiles gives +1 food, +1 production and +1
  commerce if neither has an improvement, road, railroad or city and neither
  is a peak. All eight surrounding tiles count, including diagonals; odd
  counts are rounded down. Ownership and features do not affect eligibility.
  Neighbour changes update yields immediately.
  Other civilizations receive zero yields from the Hunting grounds tile,
  including its natural terrain yields. Its art combines a natural-wood Camp with
  winter-coated reindeer. Worked Hunting grounds show one reindeer per point
  of their improvement bonus (up to four); unworked tiles show no herd.
- **Deep archives** can only be built on snow hills. Each worked archive adds
  3 direct research and 1 Great Scientist point to its working Eskimo city.
  A city of another civilization gets 5 research and no Great Person points.
  Improvement and tile tooltips show these direct outputs. Yield display mode
  adds a beaker/Great Person badge alongside the normal tile yields.
  Its mystical bunker model has no cart, tracks or chimney. Stepped stonework
  frames ancient metal doors with luminous blue inlays and layered blue sparkles.
  Research does not depend on the slider. Standard research/Great Person rate
  modifiers apply. Unworked archives yield neither research nor points, and
  overlapping cities cannot share the same archive. Mines with blue emissive
  highlights and crystals represent these sites.
- Ordinary Eskimo city houses are igloos in the Ancient/Classical eras,
  recolored European medieval ice houses in the Medieval/Renaissance eras,
  and recolored European ice towers from the Industrial era onward. Igloos
  have blue-grey block seams and lower ice courses for contrast. Arctic palaces
  are larger ceremonial igloo halls. Their city lots use translucent grey snow
  dust instead of stone paving, without changing other civilizations' paving.
  Other buildings use pale blue icy versions of their ordinary textures in
  Arctic cities, preserving their shapes and effects. The Eskimo banner bears
  an angular gateway rune inside a broken polar halo.
- Roads on tundra and snow use a compacted snowy path, with ordinary road
  movement and connections.
- Snow deals **10 damage per unit turn after healing**, even in friendly
  territory and cities. Civilians are affected, and damage can kill. Eskimo
  units and animals are immune. This rule concerns snow land, not sea ice.
- **Ice bears** have strength 6 and prioritize attacks on cities within
  two tiles. They destroy cities once their defenders are defeated, including
  cities that are already undefended, without ever taking ownership. They can
  enter settled territory, but cannot board transports or move/attack beyond
  snow and tundra. Animals move independently and cannot join movement
  groups. Their patrol choices use independent synchronized random draws;
  they can still share tiles or converge on the same target.
  Every six turns, up to four replenish on empty cold land, including visible tiles,
  at least two tiles from owned territory (including diagonals), targeting
  one per 18 cold land tiles (maximum 48), with priority for six in the Arctic
  northeastern Siberian homeland. They persist beyond the ordinary animal era. No Barbarians
  disables replenishment.

Country names follow government: Eskimo Tribes, Kingdom, Republic or State.
Astronomy adds **Hyperborea**; Electricity replaces it with **Agartha**. These later names omit the Eskimo prefix. These identities and the early settler
starts are fantasy choices, not historical claims.

Seven civic combinations override the ordinary government title. Each has a
different name for the Eskimo, Hyperborean and Agarthan technology stages;
the first matching combination below wins. All names are in
[CountryNames.csv](CountryNames.csv), under `ESK`.

| Priority | Civic combination | Example name |
| --- | --- | --- |
| 1 | Monarchy + God State, with a state religion | Solar Hyperborea |
| 2 | Dictatorship + Professional Army or Conscription | Obsidian Council |
| 3 | Monarchy + Planned Economy | Frostcrown |
| 4 | Democracy + Planned Economy | Crystal Commune |
| 5 | Republic or Democracy + State Atheism | Agarthan Academies |
| 6 | Plutocracy + Naval Warfare | Eskimo Iceleague |
| 7 | Tribal System + Ancestor Cult, with a non-starting legitimacy, labor or military civic | Eskimo Fireleague |

The VC7.1 DLL builds successfully; gameplay, art rendering and multiplayer
balance still require user-operated in-game validation.

## Exploration experience

Scouts, Explorers and their unique replacements earn 0.1 XP for each tile they
reveal for the first time to their team. Every ten tiles grant one usable XP;
fractions remain with the unit through saves, upgrades and gifts. Previously
mapped tiles, including traded maps, do not count. Exploration grants no Great
General points. `SCOUT_EXPLORATION_XP_HUNDREDTHS` sets the rate in hundredths of XP
per tile; 0 disables it. This change is intended for new games.

## Barbarian town raids

Barbarian towns need at least two melee defenders and one archer or gunpowder
defender before they can construct buildings. They only build structures that
improve city defense, military training or military production. After garrisons
and workers, towns recruit toward one pillager per Barbarian town on the
landmass. Coastal towns can train pirate ships. Capturing or razing a town
cuts off the units it would have trained.
Wildlife still spawns in the wilderness, and the European Hun and Indian Huna
invasions still follow their historical schedules.

Non-animal barbarian patrols favor enemy territory, then unclaimed border tiles.
Barbarian attack and pillage units plunder their current enemy tile before
moving on. Their pillage searches include improvements around target cities
and outside city working areas.


## Intelligence networks

Spy units and missions are replaced by task forces. The intelligence advisor
lets you choose each force's focus; **No operations** is the default. One force
is available in the Ancient era, with one more unlocked on reaching each new
era through technology. Focus changes take effect at the next player turn.
Hovering a focus previews its rules without changing the selection.

Focuses unlock through technology. The advisor keeps locked focuses visible
with their requirements; matching navy-and-gold eye badges mark the unlocks
in the technology tree and their effects appear in technology help.

| Focus | Technology | Target conditions |
| --- | --- | --- |
| Military espionage | Writing | Contact; available in peace and war, including city-defense infiltration. |
| Technology stealing | Alphabet | Contact; stolen technologies retain their normal prerequisites. |
| Economic subversion | Currency | A direct trade route in either direction. |
| Political meddling | Code of Laws | Sponsor uses a non-Monarchy government. |
| Dynastic politics | Monarchy | Both countries use Monarchy and are at peace. |
| Intelligence cooperation | Civil Service in both countries | An embassy in either direction, peace and a mutual agreement. |

Hostile focuses require only the sponsor's technology. Invalid assignments
immediately stop receiving funding or applying effects and do not count toward
the funding divisor. Their force buildup continues to decay; replacement targets
wait for the normal reassessment. Economic operations pause when their last
direct trade route disappears, including when war ends trade.

Each unlocked force adds 10% of base espionage to the operations budget,
including forces with no operations. This budget is shared equally among forces
with valid active assignments. Forces with no operations or no valid assigned
targets receive no funding and do not enter the divisor. With three unlocked
forces, the budget is 130% of base espionage: one active force receives 130%,
two receive 65% each, and three receive about 43.3% each. Idle forces appear as
supporting operations when at least one force is active. The team list includes
an information tile explaining the budget and funding split.
Cooperation bonuses strengthen offensive operations, but cooperation itself
uses base output and never shares bonuses recursively.

Every five Normal turns (ten on XL), each force automatically chooses up to
three target teams. Changing focus starts a new assignment at the next turn
boundary. Targets are ranked by access, resistance and the focus's prospective
return. Military priority adds separate bonuses for war, poor relations and
being a land neighbor. Technology favors useful research sources; economics
favors gold income; cooperation requires an agreement and favors strong espionage
partners with mutual trust. Dynastic politics requires an eligible monarchy.

For the best one, two or three eligible targets, the force compares the sum of
scores multiplied by 100%, 70% or 57% respectively. Each selected country receives
that fraction of the force's effort. Thus three comparable targets yield 171%
of concentrated effort in total, whereas sharply weaker alternatives favor one
or two targets. Several forces may target the same country, including with
different focuses. Invalid assignments stop working immediately; replacement
waits for the next scheduled review.

Buildup belongs to the force and focus, so switching countries preserves it.
Each Normal turn retains 90% and adds twice the force's allocated base output;
XL retains 95% and adds one allocation. Inactive focuses continue to decay.
The advisor shows this funding-relative maturity as a consistent percentage
under every focus and in the details panel; No operations displays a dash.
Target-specific effects apply the concentration factor, access, resistance and
any applicable cooperation bonus to that stored buildup. The saturation curves
below use this derived target buildup, combining forces with the same focus.
Established dynastic stages remain attached to their countries.

The advisor lists forces, current targets, funding and turns until reassessment.
Clicking a target changes only the displayed details. Basic demographics remain
available for known civilizations. Existing espionage buildings, specialists
and settled Great Spies remain useful; Great Spies can establish Scotland Yard
or contribute to a Golden Age, but cannot perform infiltration missions.

Distance between capitals reduces access by up to 60 percentage points. An
embassy on either side adds 20 points; direct outgoing trade routes add 5 each,
up to four routes. Access is bounded at 40-140%. Counterintelligence reduces the
result: effective strength is `A * (A + 20) / (A + 20 + D)`, rounded down, where
`A` is output after access and `D` is 10 plus the target team's espionage output.
Security Bureaus increase `D`, weighted by their cities' share of team population.

- **Intelligence cooperation:** a mutual diplomatic Intelligence Cooperation
  agreement unlocks this mode for both countries; either side may invest
  independently. Both teams must know Civil Service, have an embassy in either
  direction, and remain at peace. AI partners require at least
  Pleased relations and no war preparations against the other party.
  Cooperation uses its force's allocated base output and portable buildup after access. Counterintelligence does not resist
  cooperation. Network strength is `B / (B + 40000)`, multiplied by mutual trust:
  Furious 0%, Annoyed 10%, Cautious 35%, Pleased 75%, Friendly 100%. Human teams'
  consent is represented by the agreement, so their side uses full trust.
  Each partner team contributes its base espionage output multiplied by this
  strength. Each team counts once. Combined contributions are capped at 100%
  of your own base output. Contributions never include cooperation bonuses,
  preventing feedback loops. The resulting effective output strengthens other
  operations before access and counterintelligence, including their shared
  research, culture and gold budgets. Operations against agreement partners
  receive only base output. Defensive counterintelligence still uses base output.
  The top-left UI shows base output followed by the effective total
  in colored parentheses when cooperation provides a bonus. The advisor lists each partner's contribution before
  the combined cap.
  Both countries gradually gain stability from their strongest incoming or
  outgoing cooperation network, up to +3; reciprocal networks and additional
  partners do not stack this limit. The target bonus is three times network
  strength, approached at 0.20 stability per Normal turn (0.10 on XL), rounded
  to the nearest point for gameplay. Cancelling the agreement or declaring war
  immediately ends its intelligence contribution and locks the mode again;
  stability fades at the same calendar-scaled rate. Cooperation has no discovery
  risk and does not change attitudes, civics, culture or political pressure.
- **Technology stealing:** one eligible technology is randomly selected as a
  shared project and retained until completed or unavailable. Prerequisites must
  be fulfilled. Each rival in technology mode that knows the project contributes
  effective strength multiplied by `1 + 0.1 * min(10, eligible technologies)`.
  Contributions add together, capped at three times your espionage output;
  concentration is already accounted for by the force allocation. Only the
  current project receives progress; excess does not spill into another stolen
  technology that turn. Progress is ordinary research progress and remains when
  you switch modes. A project pauses if no active technology network supplies it.
  Technology networks need buildup, with 10.0% decay and twice the effective espionage
  input per Normal turn; XL halves both. Let `E` be current effective espionage,
  `H = 20 * (20 + target research output)` and `S(B) = B / (B + H)`.
  Each source's old contribution is multiplied by `min(1, S(B) / S(20 * E))`.
  Steady funding therefore approaches the old stealing rate, without exceeding
  it. Increasing funding requires additional buildup; reducing it can leave an
  already mature network. Decay continues when unfunded or using another mode.
  At 100 effective espionage against 100 research output, the old rate is reached
  at 77.4% after 10 Normal turns, 93.0% after 20 and 99.2% after 40.
  Existing research progress remains, but missed startup research is not refunded.
- **Military espionage:** `B` is the combined assigned forces' derived buildup
  against the target team. Decay continues without funding and in other modes; effects require
  military mode. Without funding, buildup halves in about 6.6 Normal turns (13.5 on XL).
  With `U` enemy military units, the shared effect fraction is
  `B / (B + 20 * (40 + U))`. Combat strength approaches +30%, city-infiltration
  chance approaches 30%, and troop-tracking coverage approaches 100%. Effects retain hundredths of a percentage point internally and are
  displayed with one decimal. Final combat strength uses the game's normal rounding.
  Larger armies require more buildup, and additional investment has diminishing returns.
  Tracking follows a stable selection of enemy land, sea and air combat units,
  revealing only their occupied tiles. Ordinary invisibility rules still apply.
  A tracked tile can also reveal other units sharing it, including garrisons, but
  the network does not provide city-radius visibility. Sight leaves a tile when
  the tracked unit moves or dies, unless another source still reveals it.
  During war, an adjacent attacking land unit permits one city-infiltration roll
  per defending city per game turn, shared across attackers. Success suppresses
  the city's defense component for that game turn. Terrain, unit promotions and
  fortification remain. Stored bombardment damage is untouched.
- **Political meddling:** non-monarchies build political factions using a decaying
  network. Influence improves the target's relations toward the sponsor, promotes
  eligible sponsor civics, spreads the sponsor's city culture, and gradually
  destabilizes the target. Rare client-government outcomes require severe
  instability and independent countries. See Political factions below. Monarchies
  use dynastic politics instead.
- **Economic Subversion:** covert networks steal gold, divert growth food and
  occasionally steal art. Buildup gains twice the effective output and decays by 10.0% per Normal turn (5.0% on XL).
  Influence is `B / (B + 400)`. At 50.0% influence, the limits are 2.5% of
  positive growth-food surplus and a 0.5% art-theft chance per Normal turn.
  All attackers share ceilings of 5.0% of growth surplus and a 1.0% art-theft
  chance per target per Normal turn, weighted by influence. Gold is drawn from
  the current treasury, shared proportionally when requests exceed available gold. The financial advisor shows actual
  gold stolen and gold lost to espionage during the last completed game turn,
  including them in its income and expense totals. Each row is hidden when its
  amount is zero. These transfers are already included in the treasury; they
  do not change the ordinary gold-per-turn rate. Each sponsor shares a gold budget
  based on force allocation: 50.0% of the espionage assigned to that target,
  multiplied by its network influence. Fractional coins accrue. Fractional food shipments
  accrue per city after growth modifiers; only new positive growth surplus is
  diverted. Stored food, consumption and food used for unit production are
  untouched. Shipments go to the nearest orderly sponsor city. Food and gold
  are transferred rather than created. Art theft selects a city with at least
  100 local culture and positive culture production. The nearest orderly sponsor
  city gains five turns of the victim city's culture output, capped at 100 culture.
  The victim receives intelligence unrest (+2 unhappiness, three Normal turns),
  without stacking with existing intelligence unrest or removing historical
  culture and borders. XL halves buildup, decay, transfers and event chances
  per turn; art rewards remain unchanged. Operations require an active direct
  trade route in either direction and pause when that connection is lost.
  Map reports and their city visibility have been removed.

Discovery risk rises with effort, approaching the previous fixed chances as
upper bounds: 1.0% for technology/economic operations, 3.0% for military and
6.0% for political meddling per Normal turn. The formula is
`cap * effort / (effort + 50)`, where `effort = max(E, B / 20)`, using current
effective espionage `E` and the selected operation's buildup `B`. Small efforts
have lower risk; reducing funding leaves risk while stored buildup decays.
No funding and no buildup means no risk. Dynastic politics remains exempt.
One discovery roll is made per active focus, sponsor and target team, even
with multiple forces or players on that team. XL halves the chance. Discovery adds diplomatic resentment,
with respective caps of -1, -3 and -6 attitude. Existing resentment survives
mode changes and decays by two hundredths of an attitude point per Normal
turn, or one hundredth per XL turn. Non-combat event chances scale with the
calendar; military infiltration continues to roll every gameplay turn. The
advisor and diplomatic attitude tooltip show the resulting penalty. The AI
chooses modes and budgets for catch-up, warfare, political hostility, economic
subversion and cooperation, and can leave friendly networks inactive.


The AI chooses force focuses from the same target-efficacy scores, prioritizes
wartime military intelligence, and gives additional forces a preference for
useful alternative focuses. Allied targets are excluded from its hostile-focus
selection; automatic assignment itself follows the same rules as human forces.
Spending follows selected focuses and remains constrained by finances. These
heuristics do not guarantee optimal play.

For example, against 100 military units the half-effect buildup is 2,800.
At 100 effective espionage per Normal turn, starting from zero:

| Turns funded | Buildup | Combat bonus | Infiltration chance | Troop coverage |
| --- | ---: | ---: | ---: | ---: |
| 10 | 1,303 | +9.5% | 9.5% | 31.8% |
| 20 | 1,757 | +11.6% | 11.6% | 38.5% |
| 40 | 1,970 | +12.4% | 12.4% | 41.3% |
| Sustained equilibrium | about 2,000 | +12.5% | about 12.5% | about 41.7% |

Against the same army, sustained outputs of 25, 400 and 1,000 settle near
+4.5%, +22.2% and +26.3% combat strength, respectively. At 10,000 effective output,
the bonus still only reaches about +29.6%, with roughly 98.6% troop coverage. These
figures use effective output after access and resistance, not the raw slider.
Coverage is the fraction used to select troops; actual coverage varies with
unit identities and stacks. Switching modes ends military effects immediately
at the turn boundary but preserves the decaying buildup for later use.

### Political factions

Each target team has political buildup `B`, retaining 90% and adding twice the effective
espionage output each Normal turn; XL retains 95% and adds the unmultiplied output.
Switching modes or adopting Monarchy ends regular meddling effects and funding;
stored buildup continues decaying. Counterintelligence and access reduce funding.
With target population `P`, the shared effect fraction is
`F = B / (B + 20 * (20 + P))`.

- At 25% influence, the target gains +1 relations toward the sponsor; at 75%, +2.
  War suspends the relation bonus. Discovery resentment can outweigh these benefits.
- Each Normal turn has up to a 5% chance, multiplied by `F`, of adopting one civic
  currently used by the sponsor. The target must meet its prerequisites; forced
  civic options and the existing civic setter restrictions remain respected.
  Anarchy or an active revolution cooldown blocks this roll. A successful reform
  starts a five-Normal-turn cooldown, with no additional automatic anarchy.
- Each political target receives culture worth up to one quarter of the
  espionage allocated to it per Normal turn, multiplied by its own `F`, then distributes the share
  among its cities by population. Culture is added to the cities, without a free
  pulse of surrounding tile culture. More cities do not multiply the reward.
- Each network contributes up to `6 * F` stability pressure; combined foreign
  pressure remains capped at -6 and approaches its target gradually. Existing
  civic-change anarchy and occasional local unrest remain, with their previous caps
  and cooldowns. Incorporating countries retain their instability protection.
- Client-government chances approach 0.1% per Normal turn against ordinary
  governments, 0.3% against Republics and 1% against Democracies, multiplied by `F`.
  Stability must be below -20: vulnerability rises linearly from zero at -20 to
  full effect at -40. Both countries must be independent, at peace with one another,
  and have cities. Existing vassals cannot be reassigned. All living members of a
  target team must qualify; the least vulnerable member determines the team's
  chance. The No Vassal States option and existing jihad restrictions apply.
  A successful roll establishes voluntary vassalage, without annexing cities.

XL halves civic-adoption and client-government chances and culture per gameplay
turn. Relation and stability magnitudes do not change. Chance calculations retain
hundredths of a percent; the advisor shows one decimal and labels smaller nonzero
client chances as below 0.1%. All rolls and effects run in synchronized gameplay;
messages are addressed to the affected players and contain no gameplay click callback.

For example, with population 80, half effect requires 2,000 buildup. Sustained
100 effective espionage per Normal turn approaches that amount: +1 relations,
a 2.5% civic-adoption chance and about -3 stability pressure. Against a severely
unstable Democracy, the client-government chance approaches 0.5% per Normal turn.
At 400 effective output, influence approaches 80%: +2 relations, 4% civic adoption,
about -4.8 pressure and up to 0.8% client-government chance against that Democracy.

### Dynastic politics

Monarchy replaces political meddling with marriage politics toward other monarchies.
No common religion or relative empire size is required for this operation. The old
collapse-inheritance eligibility rules still apply separately. Marriage diplomacy
has no espionage-discovery penalty. Established kinship applies in both directions:
distant relatives grant +1 relations; close relatives and later stages grant +2.

Influence uses the assigned political forces' derived buildup: `B_next = 0.90 * B + 2 * E`
at Normal speed, or `0.95 * B + E` on XL. `E` is effective espionage after
access and counterintelligence, increased by 2% for each point of negative target
stability, capped at twice the normal rate at -50. Nonnegative stability adds no
resistance. There is no population or army-size divisor. Half strength is reached
at 100 influence. At Normal speed the signed stage chance is
`20% * B / (B + 100) - stage offset`:

| Current stage | Offset | Possible chance per Normal turn |
| --- | ---: | ---: |
| Insignificant | 0% | 0% to +20% |
| Distant relatives | 5% | -5% to +15% |
| Close relatives | 10% | -10% to +10% |
| Personal union | 10% | -10% to +10% |
| Incorporation | — | No further rolls |

XL halves the complete signed chance, including the offset. One synchronized
roll per target team per game turn advances one stage for positive chances or
regresses one stage for negative chances. War stops funding and advancement;
influence continues decaying. Changing operations or leaving Monarchy stops
funding. While both parties remain monarchies, unsupported kinship can regress
even in another mode. At Close relatives or later, the initiator of a war between
the dynasties suffers -6 stability for 20 Normal turns (40 on XL). This does not
add civic anarchy or unrest; repeated declarations refresh rather than stack it.

Personal union establishes ordinary voluntary vassalage. A vassal cannot become
a master, another master's vassal cannot be taken, and the No Vassal States option
blocks this step. Regression from Personal union ends vassalage created by that
network; pre-existing vassal agreements are not cancelled. If a personal union
breaks through ordinary vassal rules, its stage returns to Close relatives.

Incorporation is terminal. While the vassal relationship remains, the nearest
city to the heir's existing cities transfers peacefully each gameplay turn,
including on XL. Ties use stable player/city iteration order. The limit is one
city per target team per game turn, shared across claimants on the same team.
City garrisons transfer with their city; the remaining army transfers with its
owner's final city. No conquest rewards or razing choices are created. Transfers
continue without espionage funding and after civic changes, but pause during war
or if vassalage ends. The incorporating country has a stability floor of zero
while that union remains; political pressure cannot cause stability loss, extra
anarchy or local unrest during incorporation. Other unrelated city-loss mechanics
are unchanged.

Collapse inheritance keeps its existing 50% chance, religion, stability and distance
requirements. Candidate weight is `100 + 100 * stage + 400 * B / (B + 100)`.
Thus related and influential dynasties are favored, without excluding other
eligible monarchies. The AI moderately favors marriage politics against monarchies
at peace, with a higher score for established dynastic stages. It normally
reviews operations every five Normal turns (ten on XL) and requires a clear
advantage before switching. War and unusable operations permit earlier changes.
AI dynastic investment targets a 20% espionage budget when affordable.

At 20 effective espionage per Normal turn, buildup after 10 and 20 turns is about
261 and 351. These give first-stage chances of 14.5% and 15.6%, or 4.5% and 5.6%
at Close relatives. Sustained output of 20 approaches 400 buildup: about 16.0%,
11.0%, 6.0% and 6.0% at the four rolling stages. Stopping funding eventually turns
the later-stage chances negative. At 100 sustained output, the corresponding
chances approach 19.0%, 14.0%, 9.0% and 9.0%.

These are initial balance values. The VC7.1 DLL and static asset checks cover
implementation; in-game presentation, balance and multiplayer behavior require
user-operated validation. The new save layout targets new games.


## Birth succession

A civilization's historical birth can offer control to one affected human player.
Eligibility requires an actual city transfer during that birth; ordinary conquests,
resurrections, gifts and scenario setup transfers do not qualify. A birth into a
human-controlled civilization never offers a takeover.

A player whose entire city network transfers has first priority and switches
without a prompt. Otherwise the player losing the most cities receives the only
offer. Equal counts use the lower player-slot number. If several players lose all
their cities, the largest such civilization wins priority; the others can still be
eliminated. Declining leaves the new civilization under AI control, without a second
offer. A surviving former civilization becomes AI-controlled when its human switches.
Both civilizations retain their own leaders, technologies, diplomacy and victory progress.
Birth flips can include capitals and last cities, within the existing conversion limit.

Decisions are saved and resolved once through synchronized player-owned callbacks.
Last-city elimination waits until automatic succession is resolved. Network handover,
loading, hotseat and multiplayer behavior still require user-operated game validation.

## Harappa in the 3000 BC XL start

The original India slot represents a distinct Harappan civilization in this start.
Its capital site is Harappa at `(141, 64)`. The Indus/Punjab and Gujarat form its
preferred settlement area; the Ganges and southern peninsula are outside its core.
The separate geography profile retains XL's calendar, resource history and trade distances.
The XL 800 BC start instead gives the surviving northern Indian polity to Magadha;
Harappa is absent there. Standard maps retain their existing civilizations.

- **Urban Cycles:** cities grow and shrink 30% faster. Food surpluses and
  shortages change stored food at 1.3 times the normal rate. The normal technology-based growth modifier still applies
  to surpluses. Tile yields, food trade, consumption and food-based production
  are unchanged; starvation still removes at most one population per food turn.
- **City Founder:** replaces the Settler and founds cities with population 2.
  It has the ordinary Settler cost and movement, and cannot build improvements.
- **Reservoir:** replaces the Granary, retains its food storage and adds +2 health.
- The opening has Harappa at `(141, 64)` with population 6 and a Palace,
  Mohenjo-daro at `(140, 62)` with population 4, and Rakhigarhi at `(141, 66)`
  with population 5. All three centres stand on floodplains along a compact
  river corridor, with overlapping farmland and fewer grassland alternatives.
  An authored eastern distributary supplies the early alluvium. These cities
  retain ordinary population unhappiness and unhealthiness. Each
  has a Warrior. Agriculture is the only starting technology; there is no free
  Settler, City Founder or Worker, and no free improvements or Reservoirs.
- Historical goals: three cities of population 5 in the Indus region by 2000 BC;
  live trade routes with two foreign civilizations by 1500 BC; 500 gold by 1000 BC.
  The urban goal counts cities inside `(135, 55)` to `(146, 68)`, inclusive. Trade
  partners must belong to different teams from Harappa. Each goal can be achieved
  before its deadline; the trade partners must exist simultaneously.

The Harappan Council is an abstraction for unknown leadership. Archaeological site
names label the cities. The first implementation reuses existing leader, flag and
unit art. Harappa has its own power and goals rather than India's no-anarchy power,
religious victory or Huna event. There is no forced historical collapse.
Around 1850 BC, the barbarian town of Pirak can appear in the Kachi Plain
at `(137, 64)` if its site is available and barbarians are enabled. An Archer
garrisons the town and two Axemen can raid nearby cities. The raid is a
gameplay addition inspired by the real settlement.
Hinduism and Buddhism can found in the Ganges belt `(146, 60)` to `(155, 69)`, with
the existing Varanasi/Bodh Gaya preferences and technology/fallback dates. Ownership
is unrestricted, so an independent or Harappan city in that belt can host a religion.

## Other Indian civilizations on XL

Both XL scenarios include these five major civilizations. Their births use the
ordinary two-stage birth and city-flip system, including the human succession
choice. Only Magadha is selectable at either scenario's opening; the other four
arrive at their scheduled births. Dates use the nearest existing calendar turn. The 3000 BC opening gives
Magadha a Settler and Warrior, Agriculture and Mysticism, without Harappa's prebuilt
city, City Founder or exceptional Indus farmland. Its capital is nine tiles east of Harappa.
The early Magadhan Council represents farming communities rather than an already
unified Vedic kingdom. In 800 BC, Magadha inherits the old northern Indian cities,
troops, technology and diplomacy, with its palace at Pataliputra.

| Civilization | Birth | Capital site | Unique power |
|---|---|---|---|
| Magadha | 3000 BC | Pataliputra `(150, 65)` | Sacred Learning: Priests gain +1 research, +1 Great Scientist point and -1 Great Prophet point. |
| Chola | 850 AD | Thanjavur `(147, 52)` | Oceanic Networks: coastal cities gain one trade route. |
| Delhi | 1200 AD | Delhi `(145, 65)` | Mounted Conquest: mounted units gain +25% city attack. |
| Bengal | 1350 AD | Gaur `(154, 65)` | Delta Commerce: river tiles gain +1 commerce. |
| Vijayanagara | 1350 AD | Vijayanagara `(145, 56)` | Fortified Heartland: cities gain +25% defense. |

- Magadha's **Mahout Elephant** replaces the War Elephant with strength 9. Its
  **Gurukula** replaces the Library's two Scientist slots with two Priest slots.
- Chola's **Kappal** replaces the Galley with three movement and three cargo
  slots. Its **Merchant Guild** replaces the Harbor, raising its trade-route
  modifier from 50% to 75%.
- Delhi's **Ghulam** replaces the Knight with strength 11. Its **Diwan** replaces
  the Courthouse, reducing maintenance by 60% instead of 50%.
- Bengal's **Paik** replaces the Crossbowman and adds 25% city defense. Its
  **Muslin Bazaar** replaces the Market, raising the gold modifier to 35%.
- Vijayanagara's **Nayaka** replaces the Pikeman with strength 7. Its **Royal
  Temple** replaces the Hindu Temple and adds two production per turn.

Later births receive era-appropriate technologies, two Settlers, workers and
regional armies. Chola also receives coastal ships; Delhi emphasizes mounted
assault, Bengal crossbow defense and Vijayanagara pikes. They adopt Hinduism
(Chola/Vijayanagara) or Islam (Delhi/Bengal) when already founded, with a
missionary to establish it. These are opening forces, not ongoing cost modifiers.
The Huna event now targets Magadha on XL; Harappa retains its separate identity.

Each civilization has three historical goals, completed at any time before its
deadline: Magadha controls both Indian holy cities by 200 BC, reaches 2,500 culture
by 200 AD and controls six Gangetic cities by 600 AD. Chola controls four southern
cities by 1100, holds a Sri Lankan city while trading with three foreign teams by
1250 and stores 3,000 gold by 1300. Delhi controls six northern cities by 1350,
has Islam in eight cities by 1450 and controls Delhi plus three Deccan cities by
1500. Bengal holds six river cities by 1500, trades with four foreign teams by
1600 and stores 5,000 gold by 1700. Vijayanagara controls four southern cities by
1500, has eight Hindu temples by 1600 and reaches 50,000 culture by 1650. City and
trade goals require simultaneous control. Goal regions are explicit XL bounds in
`IndianCivs.py`. Expired goals are failed when starting a later scenario.

The five slots are 33–37; minor players shift to 38–43 and barbarians to 44. Older
maps receive empty reserved slots and the corresponding owner/team renumbering,
without gaining these civilizations. All player tables and geography planes use
the expanded DLL capacity. The authoring tools preserve the XL additions.
Existing art is reused for leaders, units, buildings and flags. All new text keys
have five languages; the unique-power effects are translated, with English
fallbacks for other unfinished translations. Loading, balance and multiplayer
gameplay remain user-operated validation.


## Famine, migration and abandonment

New cities begin with half of their growth food threshold in storage, rounded down.
Ownership changes preserve existing food and famine pressure instead of supplying a
fresh reserve; captured stores are capped below the new growth threshold. Explicitly
authored scenario food values still apply.

A food deficit first consumes stored food. If the deficit exceeds the remaining
reserve, the city loses one population, as before. A city already at size one is
instead abandoned and leaves ruins. There is no size-one starvation floor or extra
grace period. The food tooltip warns size-one cities with a deficit.

A city of any size is also abandoned after repeated starvation losses relative
to its current population, measured after the latest loss. The required number
of distinct starvation-loss turns is `max(3, ceil(0.7 * population))`, within the
latest `max(5, population + 2)` game turns, including the current turn. For example,
a city shrinking from size 10 to 6 after four losses survives: it needs five
starvation-loss turns within eight turns. At size 5, four such turns within seven
turns are enough, so shrinking from 10 to 5 over five to seven turns triggers
abandonment. A single turn losing several people counts only once toward this
trigger. The window uses actual turns on every speed and follows the city through
ownership changes; refounding starts a new history. Capitals and
independent/barbarian cities follow this rule too. The remaining population
disperses, causing garrison damage and possible refugee resettlement but no
additional stability penalty. A major civilization's final
city instead supplies one Settler, as described below.

Population loss is peaceful emigration when retaining that turn's food exports
would have prevented the loss, including growth scaling and fractional food.
The city still loses one population, but this does not count toward famine
abandonment or population-loss stability penalties, damage its garrison, create
famine refugees, or increase famine pressure. Exports cannot remove the final
population point. A shortage that would cause population loss even without
exports remains starvation.

Famine pressure increases on each food turn whose deficit exhausts the reserve,
up to 12. It falls by two per food turn when supplies recover. After three such
turns it causes one unhappiness, rising to two at five turns and three at seven.
These counters follow actual food-consumption turns on every map, including XL.
Cities that prohibit unhappiness still ignore famine unhappiness.

Each population point lost to starvation has a 25% chance to resettle in a city
within 12 tiles on the same landmass, with a land path and enough current food
surplus for the additional citizen. Otherwise the population is lost. Own cities have priority, then distance and player/city order. Foreign
cities require peace, open borders (or a shared team) and a trade connection.
There is no population award when no suitable destination exists. If a major
civilization loses its final city, the last inhabitants instead become a Settler
before the city disappears, allowing relocation. Existing units remain available.

After three famine turns, a non-capital city above size one can become independent
if it still has empty stores and a deficit, and also has political unhappiness
beyond famine anger or a majority of foreign plot culture. Occupied cities do not
secede. The city and its local garrison use the existing independent-city transfer
rules. Its food and famine state persist. This is not a civilization birth and
never grants a takeover offer.

At the first starvation loss of an episode, calculate how many consecutive
ordinary loss turns would cause abandonment under the existing rule. Hold this
denominator fixed until the city recovers. A complete decline to abandonment
costs national stability equal to `60 * city population / national population`,
plus 30 points for the capital. Divide that budget across the projected loss
turns. For a fresh episode starting at size 7, the denominator is 3; at size 20,
it is 9.

Freeze national and city reference populations immediately before the first
starvation loss of the national crisis. Keep them until all its starvation
penalties have cleared, so shrinking cities do not increase later penalties.
Cities founded or acquired during the crisis use their population before their
first loss. For equally sized cities, five ordinary cities collapsing in a
40-city empire cost 7.5 points in total; its capital costs 31.5. A capital in a
four-city empire costs 45, and in a two-city empire 60. Budgets round to the
nearest hundredth; hundredths are distributed across losses so the budget is
preserved. Existing recent loss turns are included when projecting abandonment.
Immigration, other causes of population loss or a change of capital can alter
the episode's total; there is no cap. A city already at size one has no ordinary
loss before abandonment.
The population removed by abandonment adds no stability penalty. Other
involuntary losses still cost 4 points per person in the capital or 1 elsewhere.
Capital status is evaluated when the loss occurs; a later capital move does not
reprice earlier losses.

Starvation penalties do not decay while their source city has a food deficit
excluding exports, or lost population to starvation that turn. Once supplies
recover, they fade over ten recovery turns on normal maps or twenty on XL;
renewed starvation pauses recovery again. Abandoned cities start recovery on
the following turn. A recovered city's next famine starts a new episode.
Other involuntary-loss penalties fade over ten normal-map or twenty XL turns
regardless of hunger.
All outstanding losses stack without a limit. Fractional contributions are
summed before rounding the total penalty away from zero for integer stability.
The penalty updates after every player turn; it is a temporary part of the
stability base, not a repeated permanent deduction.

Starvation, disasters and revolt losses count, including ordinary starvation
losses whose survivors successfully resettle. Final famine abandonment, whipping,
drafting, Advanced Start sales and peaceful emigration do not count. The previous
population-weighted famine-pressure score, its -30 cap and its separate recovery
rate are removed. Hunger without population loss causes no direct national
stability penalty. Famine anger remains excluded from national happiness
stability; famine secessions add no separate national city-loss shock. Ordinary
economic and territorial consequences still apply.

Civil-war collapse checks run at the end of every game turn. Stability at -80
or lower triggers civil war immediately at that check, without a history window.
Otherwise, stability must be below -40 on at least four of the latest five
consecutive game turns, on every game speed. This sustained-instability trigger
requires a full five-turn window. Each civilization retains its
initial protection of twenty-five reference turns (fifty XL turns) and Golden
Age protection. Protected turns clear the history, as does a civil war.

Units in a city cannot heal while its food stores are empty and its food
balance is zero or negative. Outside cities, healing requires positive tile
food output or fresh water, regardless of ownership. These restrictions apply
to ordinary healing, medics, promotions and experience-event recovery. The Huns'
named recovery through raiding remains active.

Each population point lost involuntarily inflicts an independently rolled
10–30 HP of damage on every military unit stationed in the city, including
ships and aircraft. Damage can kill; civilians are exempt. Starvation, plague,
disasters and revolt losses use this rule, including the final population lost
when a city is abandoned to famine. Whipping, drafting, Advanced Start sales
and peaceful emigration do not cause garrison damage. Plague is temporarily
disabled through `Plague.ENABLED`: scheduled outbreaks, first-contact outbreaks,
infection, spread and plague population losses are inactive. If re-enabled,
its population losses use the same stability and garrison rules; it has no
separate direct unit-damage mechanic.

Wounded AI groups seek nearby safe tiles where healing is possible and avoid
unsupplied recovery cities. A city is not stripped of its last defending group
solely to find healing. Unit and city tooltips explain blocked healing.
Food and unrest warnings are localized in all five languages. Famine counters
and synchronized damage rolls use the normal multiplayer state and RNG.
Gameplay and multiplayer balance remain unverified.

## Refounding ruined cities

Founding a city on ruins recovers a random selection of the destroyed city's
ordinary buildings: **50%, rounded down**. Technologies, religions, resources,
coastal location and other construction prerequisites do not restrict recovery.
Original building variants are retained, including another civilization's
unique buildings. Palaces, world/team/national wonders, plague markers and
display proxies are excluded from the recoverable pool.

Buildings already supplied to the new city are not duplicated. Recovery draws
from the remaining building classes, up to half the original recoverable count;
if too few remain, it restores all remaining candidates. For example, seven
eligible buildings yield up to three recovered buildings, while one yields none.
The restored buildings have their normal effects, including obsolescence.

Ruins remember the most recently destroyed city, including cities abandoned to
famine. Founding consumes that record; clearing or replacing the ruins also
removes it. Ordinary captures and ownership transfers do not grant this recovery.
Scenario-authored ruins without a recorded city have no buildings to recover.
The record is saved and included in the multiplayer checksum, and selection
uses synchronized gameplay randomness. Ruins tooltips show the recoverable
count, and AI settlement evaluation gives known recoverable ruins a modest bonus.
Gameplay and multiplayer behavior remain unverified.

## Fertile soil

Fertile soil adds **1 food** on selected flat plains and grassland. It remains
under farms and cottages, with normal resource and technology bonuses. It has
no seasonal fluctuations, depletion, health bonus or technology requirement.
It occupies the usual feature slot, so it does not stack with forests, jungle
or floodplains. Both XL starts have the same 46 selected soil tiles in the
European loess and black-earth belts, North American prairies, Pampas and China.
Brown humus and green grass patches identify it; the tooltip shows the food.

## Floodplain fertility on XL maps

Floodplains can occupy flat desert, plains or grassland beside rivers, without
reducing city health. Their food is the greater of terrain food and current
floodplain fertility; resources, improvements, technologies and named unique
powers add their bonuses afterward. Existing authored floodplains remain in
place; this does not automatically add floodplains to every river bank.

| Conditions | Fertility | Ordinary irrigated desert farm |
| --- | ---: | ---: |
| Normal | 3 | 4 food |
| Weak flood | 2 | 3 food |
| Drought | 1 | 1 food, because desert irrigation stops |
| Strong flood | 4 | 5 food while the farm remains |
| Extreme flood | 1 | 2 food while the farm remains |

Drought disables irrigation on desert floodplains, including irrigation passed
through them. Fresh-water health, river commerce, crossings and trade remain.
Other terrain retains irrigation during drought. Resource, technology and
unique-power bonuses are not suppressed by the fertility floor.

Random events follow a seeded continuous path of six to twelve river segments,
shortened by river ends or missing flow directions. Branches choose one channel;
events never spread through every tributary. A drought or extreme flood has a
small core of two to three segments; the rest of the reach has weak or strong
flooding respectively. Conditions apply only to existing floodplains on the banks.
After 4–6 actual game turns, the surroundings return to normal and the core
changes to weak or strong flooding for another independently chosen 4–6 turns.
Standalone weak and strong floods also last 4–6 actual turns. XL does not double
these durations. Droughts and extreme floods have one turn of advance warning.

Event starts use equal weights for weak and strong floods, with droughts half as
common as weak floods and extreme floods half as common as strong floods
(2:1:2:1). These are event frequencies, not percentages of affected tiles or turns.
Each connected river system has at most one random event at a time. There are
40 actual turns of opening protection and 12 protected turns after a drought or
extreme-flood recovery. When eligible, a system's initiation chance per actual
turn is 0.5% per segment bordering remaining floodplains, using a minimum weight
of three segments and a maximum chance of 25%. These are initial balance values.

Damage is rolled once per exposed improved tile at event onset: 5% in strong
flooding, including the surroundings of an extreme flood, and 50% in the extreme
core. Farms and other improvements are destroyed; towns, villages and hamlets
lose one level, and cottages are destroyed. Roads and cities are unaffected.
Recovery never rolls damage again, so rebuilding during strong-flood recovery is
safe from that event. Extreme flooding pauses improvement construction and
improvement upgrades, including cottage growth, while retaining accumulated work
and growth progress. Queued worker builds resume when extreme flooding ends;
paused work does not charge construction gold. Roads can still be built.

Settlement and improvement AI use per-tile long-run expected yields derived from
the saved reach catalogue, event weights, durations, warning and protection
periods. Expectations are rounded to the DLL's integer yield precision. Planning
includes the desert irrigation loss, but excludes historical events and the
opening grace period; it assumes the evaluated improvement remains in place,
rather than estimating worker replacement costs or permanent flood damage.
Citizen assignment continues to use current yields. Independent river systems
sharing a tile use the more disruptive state, in this order: extreme flood,
drought, weak flood, strong flood, normal. This rule also combines their expected
state distributions. Harappa's scripted drought takes precedence over random
conditions throughout the affected Indus river systems during its historical sequence.

The 3000 BC XL start adds early alluvial farmland and a narrow eastern
distributary around the three Harappan cities. Their centres and shared
floodplains are exposed together. Nearby grassland becomes plains, reducing
food sources that would otherwise escape the drying. A historical sequence
affects all surviving floodplains along the connected river systems crossing
its homeland, including the lower Indus and tributaries. A warning begins in
2100 BC. Severe drought covers this entire footprint from 2000 to 1800 BC,
followed by weak flooding until 1700 BC. These fixed historical phases replace
the short, local core-and-halo cycle used by random events. Scripted conditions
override random fertility and suppress random flood damage across their active
footprint. Starvation losses in the three original Indus cities accumulate
through the recovery. If four or more population starve in the original capital
or across at least two Indus cities by 1700 BC, AI Harappa fragments. Human
Harappa keeps its loyal cities
under the usual civil-war rule. Supplying the cities through the famine prevents
this drought-driven breakup.
Five added floodplains at `(141, 63)`, `(141, 66)`, `(142, 66)`,
`(140, 62)` and `(141, 62)` disappear permanently from 1950 BC.
This includes Rakhigarhi's and Mohenjo-daro's centres. These tiles retain their
desert substrate, rivers, farms and cities, but lose the floodplain food bonus.
Recovery does not restore them. Harappa retains its added city-centre
floodplain, and the original Indus floodplains remain.
These dates and boundaries are gameplay approximations. This sequence depends
on geography, not the survival or ownership of Harappa. The 800 BC XL start
uses the reduced floodplain footprint and random
droughts without replaying this ancient sequence. Other maps retain
ordinary flood-plain yields. No other historical droughts are scripted yet.

Normal and wet states use the green floodplain texture; weak floods use the
faded texture and drought uses dry ochre, without changing river geometry.
Tile help identifies all five states. The dry source is
`art/drought/FloodPlain_SevereDrought.png`, edited with the built-in imagegen tool
from Civ4's flood-plain texture using the prompt: "Severe drought version; flat,
homogeneous, fine-grained, tileable ochre/tan soil and dead vegetation; preserve
scale and omit objects, rivers, large cracks, borders and lighting gradients."
`tools/build_drought_art.py` prepares the two DDS variants, retaining the original
alpha and blending the intermediate stage with the original green texture.
Climate state is saved and included in the multiplayer checksum. In-game balance,
multiplayer behavior and the engine's display of the separate drought feature
types remain
user-operated validation.
