# AI-only observer recordings

## Standalone land-battle simulator

Run the simulator with Python 3.10 or later. It reads the checkout's unit and
promotion XML, the combat profiles from `CvLandBattle.cpp`, and the generated
Unit Mastery rewards. A single trial shows formations, damage and morale by
phase. Batches report wins, mutual disengagements and survivors after rout
losses.

```powershell
python -B testing/simulate_land_battle.py --list
python -B testing/simulate_land_battle.py forest-specialists --seed 12
python -B testing/simulate_land_battle.py legions-vs-axemen --trials 100 --seed 1
python -B testing/simulate_land_battle.py my-battle.json
python -B testing/assess_unit_catalogue.py --trials 24
python -B testing/assess_unit_catalogue.py --probes-only --trials 160 --seed 101
python -B testing/assess_unit_catalogue.py --new-units --trials 160 --seed 101
```

The catalogue screen compares groups of the same size in a shared lineup on
open ground, in forest and at a city with 40% defense. It reports the XML
production cost of each replacement group. Unique units face their class
defaults. Standard units face a reference for their combat role and technology
window. A score counts half a point for mutual disengagement. Each pairing
uses the same seeds in both attack directions. The focused comparisons also
try specific counters, mixed forces and comparable production budgets.

Use `UNIT_LIGHT_SPEARMAN`, `UNIT_LIGHT_CAVALRY` and
`UNIT_HEAVY_SWORDSMAN` in custom battles to compare the new units.
Light Cavalry fills the generic mounted slot. The Mongols and Xiongnu
train `UNIT_HORSE_ARCHER` in that slot. Scenario authors choose which unit
appears in each army.

A custom scenario supplies two lists of unit groups. Use `width_techs` for
actual technology-based frontage, `width` for a shared field width, or an
optional `era` shorthand for earlier scenarios. Field width defaults to three.
Reinforcements are keyed by the contact round before which they arrive.

```json
{
  "width_techs": {
    "attackers": ["TECH_IRON_WORKING"],
    "defenders": []
  },
  "terrain": "forest",
  "attackers": [
    {"unit": "UNIT_AXEMAN", "count": 2},
    {"unit": "UNIT_SPEARMAN", "promotions": ["PROMOTION_WOODSMAN1"]}
  ],
  "defenders": [
    {"unit": "UNIT_ROME_PRAETORIAN", "count": 2, "hp": 85}
  ],
  "reinforcements": {
    "2": {"defenders": [{"unit": "UNIT_ARCHER", "count": 2}]}
  }
}
```

Terrain options are `open`, `hills`, `forest`, `jungle`, `forested-hills`,
`jungle-hills` and `swamp`. A scenario can also set `city`, effective
`city_defense` or `immediate_contact`. Unit groups can specify
`fortify_turns`, a `mastery` rank, and extra `promotions`. Unit XML free
promotions are automatic. Use `civilization: "CIVILIZATION_DELHI"` on a unit
group to model Delhi's mounted city attack bonus.

The simulator follows shared-grid deployment, approach fire, simultaneous fire
and shock, pinning, morale, and withdrawal. It uses Python's seeded RNG and
assumes retreat tiles are available. Stack composition, effective city
defense, and reinforcements are scenario inputs. City bombardment between
rounds, map movement and game callbacks require Civ IV. The older comparison
scripts (`assess_land_battle.py`, `assess_army_retreats.py` and
`simulate_historical_battles.py`) reproduce prototype experiments.

## Native camera timings

Close Civ4 and run `testing/Capture Native Camera Profile.cmd`. It launches the
installed mod using the path in ignored `Makefile.settings` (or pass
`-GameExecutable` to the PowerShell script). Load the affected XL map, return to
the console, enter the map/mode and follow the prompt. Switch back within eight
seconds and pan/zoom for 10 seconds without ending the turn. The user runs this
launcher; agents must not execute it or monitor the session.

A reporting-enabled DLL records native lookup keys, caller addresses, enclosing
display callbacks and 20 ms timing buckets under `testing/runs/camera-native-*`.
It samples lookups/dirty flags at 1/64 and plot callbacks at 1/16; map callbacks
and script-data getters are timed on every call. CSV `calls` rows are exact
instrumented-entry counts; `total_sample_ms` is measured sampled time, not an
exact total. Multiplying by `sample_stride` is an estimate. Nested scopes overlap
and their times must not be added together. Timing changes absolute performance;
compare the recurring shape and attribution rather than claiming clean gains.

The private per-process control mapping arms collection only during the requested
interval. Output is written afterward, with a save acknowledgement. Ordinary
launches do not open a mapping or record timings. Production builds compile the
hooks out. No observer control or synchronized gameplay state is changed. Matching
PDB/map files are retained beside the CSV when available. Ask for analysis after
the launcher reports that saving completed.

## Manual camera-stutter capture

Load the affected map, then run `testing/Capture Camera Stutter.cmd` and accept
the Windows administrator prompt. Enter the map/mode, press Enter when ready,
and switch back to Civ4 within eight seconds. Pan and zoom for 30 seconds without
ending the turn. The script stops and saves automatically under
`testing/runs/camera-stutter-*/camera-stutter.etl`, with PID/build metadata and a
WPR log beside it. It never launches Civ4 or enables observer/autoplay controls.
Ask for analysis afterward; do not run the launcher through an agent session.

This uses WPR's built-in GeneralProfile and GPU profiles in memory mode to
capture CPU stacks, scheduling, storage activity and graphics events. It requires
Windows Performance Recorder; Windows Performance Analyzer opens the ETL.
The trace covers system activity as well as Civ4. Exact mod function names depend
on matching linker symbols; GPU events may identify stalls without exposing an
engine-internal function. The script does not cancel other WPR recordings.

Overseas settlement uses normally produced settlers and ships rather than free
expedition packages. First contact no longer creates conqueror armies. In
performance reports, `count.colony.*` tracks known overseas sites, port
opportunities, production orders, loaded-transport reviews, issued or failed
transport missions, and AI cities founded on a different land area from the
capital. Reviews and missions can count the same ship repeatedly; overseas
cities are not necessarily in the Americas. Compare outcomes across scenarios,
including XL, because these counters do not establish successful gameplay.

## Administration observations

Balance and diagnostics recordings include explicit per-turn administration records
(version 2): capacity, effort, overload, Jihad suspension, actual extra upkeep,
production yield lost, stability contribution and city travel/isolation values.
Version 2 separates connection status, full capital travel, effective travel,
chosen residence and fixed residence costs; residence removals are semantic events.
The existing report adds a compact Administration table; summary.json retains
per-era totals and release/purge events. Older recordings remain readable and
show missing observations as unavailable. Formula mismatches enter the existing
recording checks. Upkeep checks use half the administrative effort, with the
overload multiplier applied before rounding. Reports separate overload upkeep
from residence costs and reconstruct the baseline from city effort in older
recordings. Existing recorded findings remain unchanged.
Purges retain predicted and actual happiness changes; predictions
are local estimates. These observations describe outcomes, not causal proof.
Performance mode does not collect these state records.

## Experimental fast AI behavior

`RFCMP_FAST_LATE_GAME=1` enables the retained optimizations from
`RFCMP_FAST_LATE_YEAR` (-10000 by default, covering all scenario starts). All
multiplayer peers must use identical mod files and settings. Set the switch to 0
to disable these changes.

Barbarian attack, pillage and pirate roles react to visible adjacent plots:
defend a last city garrison, pillage, attack, heal, blockade or move one tile.
They do not plan multi-turn raids or search for distant cities. Active barbarian
blockades persist unless an adjacent attack, healing, invalid position or another
forced update warrants a response. This deliberately makes barbarians less
strategic. Other minor civilizations and player-owned privateers retain their
existing AI.

Normal AI civilizations still reconsider naval orders each turn, but a valid
blockade remains active while they choose an action and renew a plunder order.
This avoids temporary trade-network reconnections when the ship continues the
same blockade. Other missions, movement, death and invalid blockade positions
still remove it. This optimization uses the same fast-AI switch and leaves
human orders unchanged. `count.fast.civBlockadePreserved` counts individual unit
blockades retained through activity transitions, not ships or turns. Its time
savings and multiplayer behavior remain unverified in-game.

For AI civilizations, settlement-site scores refresh every eight turns with a
settler and every sixteen turns otherwise; direct and starting-location updates
remain immediate. Diplomacy and unit promotion, upgrade and associated disband
reviews are staggered over four turns. Worker threat checks conservatively treat
a visible attacker in range as dangerous without checking its path. These changes
can delay decisions or cause workers to avoid unreachable threats. Human behavior
is unchanged. An independent upgrade lookup optimization retains the normal
upgrade-tier rules.

Performance reports include `count.fast.*` events for skipped and performed
reviews, settlement refreshes, threat checks and barbarian decisions, as well as
`fast.barbarianLocalMove` and `fast.barbarianBlockadeUpdate` timings. These counts
do not directly measure time saved. Compare matched scenarios and turn ranges;
gameplay and multiplayer behavior require in-game validation.

Authenticated performance recordings add `count.fast.*` event counters and
record both settings. The report lists events alongside elapsed times. Compare
matched scenarios and turn ranges, and inspect world state and outcomes as well
as timings. Event counts do not measure saved time. Neither gameplay nor
multiplayer synchronization has been validated in-game.

All external test launchers, analysis tools, configuration and recordings live
in this `testing/` directory. Launchers can be double-clicked from here;
Python command examples below assume the repository root as the working directory.
Existing recordings are preserved under `testing/runs/`. Game-side observer
hooks remain in the mod source because Civ4 loads them from there.

Reporting is excluded from normal DLL builds and release packages. Before using
an observer launcher, build the DLL with `ARFC_ENABLE_REPORTING=1` in the build
environment (or ignored `Makefile.settings`) and synchronize the development
Python files. The launcher refuses a DLL without reporting support. Existing
token/PID authorization and multiplayer restrictions still apply.

For ordinary builds, unset the environment flag or set `ARFC_ENABLE_REPORTING=0`.
Gameplay and reporting objects/PCHs use separate directories under `temp_files`;
switching modes does not reuse objects from the other mode. The final DLL still
uses the standard output/install paths. Development packages require
`python tools/package_release.py --include-reporting` and receive a `-reporting`
filename suffix; normal packaging rejects a reporting-enabled DLL.

## Working with the assistant

1. Describe the test you want: purpose, mode, game count, duration and any
   specific settings or seeds.
2. The assistant creates a standalone script with that configuration and
   gives you its path. It does not launch the game or poll progress.
3. Run the script yourself. The launcher manages its own progress monitoring
   and writes the recordings to disk without an active assistant session.
4. Ask the assistant to analyze the resulting run/batch folder when ready.

Requesting a test script does not authorize the assistant to execute it.

The observer is opt-in development tooling. Normal launches do not register
observer event handlers, collect state, seed RNGs or write recordings. Its
module performs no XML lookups during import. Python 3.9+ is needed only for
the external launcher and analyzer, not to play the mod.

## Run a batch

From the repository root in PowerShell:

```powershell
.\testing\run-test --mode diagnostics --start 0 --runs 5 --turns 150
.\testing\run-test --mode performance --start 1 --runs 1 --turns 150 --seed 1
.\testing\run-test --help
```

Modes are `balance`, `diagnostics`, and `performance`. Starts are zero-based:

| `--start` | Scenario | Observer |
| --- | --- | --- |
| 0 | XL 3000 BC | America |
| 1 | XL 800 BC | America |

Both supported starts always use XL. `--xl` remains accepted for existing
commands, but there is no smaller-map fallback. Historical 600 AD commands and
results later in this document are archived and no longer supported.
XL uses its own calendar automatically. `--turns` counts simulated turns. The
years covered depend on the calendar segment. The 800 BC XL scenario starts
at engine turn 174 and its observer uses America.

```powershell
.\testing\run-test --mode diagnostics --start 1 --xl --runs 1 --turns 150
```

`--runs` sets the total number of games. `--turns` counts simulated turns
from the scenario start. Seeds begin at `--seed` (default 1) and increment for
each run. All existing launcher options remain available, including output and
checkpoint intervals. Without `--turns`, the local configuration applies,
falling back to 500. Add the `testing` directory to your shell PATH yourself if
you want to invoke bare `run-test` from any directory. The wrapper does not pause
on completion and preserves the launcher's exit code.

### Ancient balance milestones

Use the 3000 BC XL start as the primary sample and the 800 BC XL start as a separate check on the Classical-era setup. Score each checkpoint at the last end-of-turn snapshot on or before its deadline. These are observer measurements. They confer no in-game rewards or penalties.

| AI civilization | Deadline | Milestone | Target |
| --- | --- | --- | --- |
| Egypt | 1500 BC | Hold at least one city along the Upper Nile (XL x108–114, y50–55) and one in Lower Egypt (x109–116, y56–60). | Over 50% |
| Greece | 400 BC | Hold Athens (109, 67) and at least two other cities in the Aegean (x105–114, y63–72). | Over 50% |
| Persia | 400 BC | Hold at least one Persian heartland city (x128–136, y60–68) and Babylon (123, 65). | Over 50% |
| Carthage | 250 BC | Hold Carthage (94, 63) and at least one western Mediterranean foothold in southern Iberia (x81–88, y65–68), Sardinia (x93–95, y67–69) or western Sicily (x96–98, y65–66). | Over 50% |
| Rome | 250 BC | Hold Rome (97, 71) and at least two other cities on the Italian mainland (x94–101, y69–76). | Over 50% |
| Rome | End of 1 BC | Hold Rome, Carthage, Athens and a Lower Egypt city. At least one of those overseas cities must have been acquired through conquest. | 25–50% |

Run with `--record-interval 1` and use `python -B testing/score_ancient_balance.py <batch folder>` to score the recordings. The current calendar needs at least 317 simulated turns from 3000 BC or 143 from 800 BC to cover the final checkpoint. The report includes each Roman overseas objective and whether Rome holds Athens or Carthage at their own earlier checkpoints. Results are grouped by start and runtime fingerprint. A missed milestone counts as a failure even if the civilization never establishes. A run that falls short of a checkpoint is excluded from that checkpoint, and a checkpoint with an earlier observer error is reported separately.

To diagnose a campaign, replay the same observer checkpoint with each build. Pass the checkpoint from the original run's `saves` directory, set `--start` to the original XL start and keep the turn limit fixed.

```powershell
python -B testing/run_observer.py --mode balance --start 0 --resume <checkpoint-path> --naval-trace --turns 52 --checkpoint-interval 0
```

The replay retains the saved RNG state and records the checkpoint hash. The optional naval trace records ship positions, unit roles, cargo, queued missions and known western settlement sites. Use fresh starts to measure milestone rates.

Repeat `--resume` and set `--jobs` to replay several checkpoints together.
The same trace records Roman production queues, trained settlers, administration
techs and combat. Compare results at the same calendar dates with
`python -B testing/analyze_roman_expansion.py <batch folder>`. Its western and
northern frontier counts use coarse XL regions covering Iberia, Gaul, Britain
and the land north of Italy.

### Parallel mechanics and balance runs

```powershell
.\testing\run-test --mode diagnostics --start 0 --runs 5 --turns 150 --jobs 2
```

`--jobs` defaults to 1. With 2, at most two launcher-owned games run concurrently.
Parallel batches pass Civ4's `multiple` option to every child, including the first,
to allow additional instances past the executable's startup guard.
Setup is serialized: the next instance launches only after the current setup
reports that initialization and its initial snapshot/checkpoint have finished.
This keeps foreground keyboard confirmation exclusive to one setup window.
Keep the desktop unlocked. Background instances must continue simulating for
parallelism to improve throughput; actual multi-instance behavior needs local
validation. Start with two workers.

Parallel execution requires unattended balance or diagnostics mode. Performance
mode rejects `--jobs` above 1 because competing processes distort measurements.
Each game has its own token, PID, observer output and checkpoint directory.
Civ4's ordinary profile, cache and standard logs remain shared; ordinary logs
may be overwritten or interleaved. Do not change settings while the batch runs.
Observer autosaves remain suppressed. The launcher initially requires Civ4 to
be closed, and stops only its own child processes. A failed run cancels pending
runs and stops active sibling runs, preserving partial recordings. Ctrl+C also
cleans up the batch's children. Existing unrelated processes are never killed.
`batch.json` records finished/cancelled active games in seed order.

For three balance games of 500 turns, using seeds 1-3 and snapshots/checkpoint
saves every 25 turns:

```powershell
.\testing\run-test --mode balance --start 0 --runs 3 --turns 500 --seed 1 --record-interval 25 --checkpoint-interval 25
```

Run locally with Civ4 closed and the desktop unlocked. Recordings default to
`testing/runs/`; use `--output-dir` to choose another parent directory.
The former preset test `.bat` launchers have been replaced by this CLI.

Batch folder names include mode, control type, scenario, game count, turn limit,
seed range and timestamp; individual game folders include mode, control type,
turn limit and seed. Reports generated by the analyzer remain in those folders.

Close Civ4 and synchronize the workspace runtime files and compiled DLL into
the installed `Mods/Awakened RFC` folder. The launcher compares SHA-256
fingerprints of both copies and refuses to mix different builds.

```powershell
python testing/run_observer.py --mode balance --games 10 --turns 500 --seed 1
python testing/run_observer.py --mode diagnostics --turns 100 --checkpoint-interval 25
python testing/run_observer.py --mode balance --turns 250 --record-interval 25 --checkpoint-interval 25
```

All modes support the three start dates above, including available XL variants. Loaded saves are rejected.
Runtime validation checks each scenario's expected starting turn, start year,
and WorldBuilder filename when available. If the filename is unavailable,
metadata marks this and validation relies on turn/year checks and the launcher's
fixed scenario path/fingerprint. Seeds increment across the batch. The seed is
applied to both RNGs at GameStart, before RFC setup; the executable has already
loaded the map and initial placement by that point. This is recorded explicitly
in metadata, rather than claiming to seed earlier executable initialization.

The launcher targets the Steam executable by default; override with `--exe`.
It uses Civ4's `/fxsload` scenario argument. AI-only runs now automatically
confirm scenario setup for each game in the batch. An authenticated WorldBuilder
hook restricts the human selector to the scenario observer, sets Prince/Normal, and signals the
launcher when the correct scenario has loaded. Other civilizations still spawn
and play normally. The launcher brings only its own game window forward and
sends Enter's physical scan code to advance setup. Setup polling runs every
50 ms, with a 500 ms initial readiness delay. The launcher retries 500 ms
after each key release, for up to two minutes after the first confirmation.
Keyboard focus settles for 300 ms for each new game window, and Enter is held
for 200 ms for DirectInput polling.
After bringing the game forward it waits for keyboard focus to settle before
pressing the key. `setup-input.log` records focus waits and each confirmation;
the launcher prefers an already focused game window, restores minimized game
windows asynchronously, and makes one ordinary foreground activation attempt.
if Windows refuses focus, select the game window to allow startup to continue.
It stops sending input
as soon as GameStart begins, before RFC initialization. Native error dialogs
stop the run instead of being dismissed. No screen coordinates or extra
automation packages are required, and the user's CivilizationIV.ini is unchanged.

Keep the Windows desktop unlocked and available to Civ4 during startup; do not
type into the game while automatic setup runs. This is desktop automation, not
headless execution. Use `--manual-start` to disable setup confirmation for
troubleshooting; `--observe-only` always leaves setup manual. The launcher waits
up to five minutes for GameStart by default. The new automatic setup path still
needs validation in a user-operated short run before relying on a large batch.

The AI observer preserves the active civilization, its cities and units. It
suppresses Civ4's initial and periodic autosaves for the AI test session,
including the final turn after AI control stops. Explicit observer checkpoint
saves remain controlled by `--checkpoint-interval`. The suppression is transient,
is not saved, and does not change normal-game autosave settings or `--observe-only`.
It does not call RFC's existing `setAIAutoPlay`, which deletes that player's
possessions. While explicitly enabled, all civilizations use their AI paths
and the game can continue without a surviving human civilization.

Add `--autosave X` to save every X simulated turns in any mode, including
performance mode. For example:
`testing\run-test.cmd --mode performance --start 0 --xl --turns 250 --autosave 10`.
These normal Civ4 save files go under each game's `saves/autosave-<game-turn>.CivBeyondSwordSave`
and remain separate from the game's usual autosave folder and other runs.
The interval counts actual simulated turns, including on XL maps. Omit the
option or use `--autosave 0` to disable these saves. Explicit autosaves are
independent of `--checkpoint-interval` and add save overhead to performance timings.

Pass `--reveal-map` to `testing\run-test.cmd` to watch the AI on a fully
revealed map with the normal HUD, minimap and scoreboard. For example:
`testing\run-test.cmd --mode balance --turns 220 --seed 1 --reveal-map`.
The camera looks directly down with twice the default view span. This uses
a wider field of view at the default physical zoom to retain normal map detail
instead of triggering distance-based detail reduction or globe view. Camera
settings are temporary and restored when observation ends.
This changes spectator display only; AI visibility remains unchanged. It
requires AI control (omit `--observe-only`) and adds rendering overhead, so
leave it off for comparable performance measurements. The setting is recorded
in run metadata and is not saved in checkpoints.

By default, AI simulations use an **interface-only black progress screen** with a centered
green progress bar on a white track, with a localized completed/target turn counter
below it. Map rendering, normal HUD/minimap/scoreboard
refreshes, and spectator reveal overrides are disabled. No zoom setup runs.
Movement display, combat presentation, enemy glow and mission-animation delays
are suppressed only while observer AI control is active. This includes balance,
diagnostics and performance simulations; ordinary games and `--observe-only`
retain their normal presentation. User graphics/player preferences are not
rewritten. Actual moves, combat resolution, AI visibility and recording continue.
The screen still requires a running Civ4 process; this is not a headless server.

Enemy-sighting warnings are suppressed and old on-screen event messages are
cleared each turn during AI observer control. Their real-time lifetimes would
otherwise let flashing icons accumulate across rapidly simulated turns. Normal
play and observation without AI control retain the ordinary notifications.
Periodic historian rankings (such as "the most powerful civilizations") and
technology, wonder, era, introduction and victory presentation screens are
also suppressed during AI observer control. Their underlying gameplay effects
remain active; no gameplay decisions are auto-dismissed by this screen guard.

`--observe-only` records a manually played game without enabling AI control.
This is independent of recording mode. It is still a finite launcher session:
the launcher closes its child game when the requested recording ends.

Use `--startup-timeout` and `--stall-timeout` to accommodate slow loading,
long late-game turns or manual play. On completion, failure or timeout the
launcher terminates **only the game process it created**. Balance and diagnostics
batches retain failed/stalled outcomes and continue the other active and queued
games, then return a nonzero exit status if any game did not complete. Performance
batches still stop on failure. Launcher/safety errors and emergency stop requests
stop the whole batch. Turns are flushed and
checkpoint saves are written before completion. It never terminates a game
that was already running.

## Activation and safety

### Native crash evidence

Every batch starts an independent emergency-stop helper before launching Civ4.
Press **Ctrl+Alt+Shift+F10** to stop that batch without focusing the game or
launcher. The helper terminates only games assigned to the batch's private Windows
job. If debugger cleanup cannot finish, it also stops that exact launcher after
five seconds. Closing the launcher also terminates its job's games. The launcher
refuses to start games if the job or emergency hotkey cannot be initialized.
An external stop request can also be made by creating an empty `STOP` file in
the batch directory. After a stall timeout, the helper enforces a 30-second
cleanup deadline for that child only, allowing both bounded dump attempts before
terminating it. Other games continue; the emergency hotkey still stops the batch.
The default no-progress timeout is 90 seconds, reset by each heartbeat; use
`--stall-timeout` to override it. The separate startup timeout remains five minutes.
Emergency hotkey/`STOP` requests attempt `hang-emergency.dmp` for the game with
the oldest heartbeat before minimizing the windows, so minimization does not
alter the captured game-thread state. Capture runs
in a separate process with a three-second limit, then shutdown proceeds even if
capture failed. This preserves evidence when stopping before the normal timeout.
Flushed recordings are preserved, but emergency termination can interrupt the
final compression; the analyzer accepts the original `turns.jsonl`.

Setup makes one ordinary foreground activation attempt per game. It never joins
another application's input queue or repeatedly takes focus back. If Windows
declines activation, select the game's setup window yourself. Foreground handling
ends as soon as GameStart begins. Hotkey termination has been confirmed in a
user-operated run; the updated x86 stack writer still needs runtime validation.

Crash and hang capture use `testing/bin/observer_dump32.exe`, an external x86
writer, even when the launcher runs under Python x64. A dump from the x64 writer
can retain only the WOW64 side of a thread and omit its actual game stack.
The launcher refuses to start if the native writer is missing. Build it from
`Awakened RFC/CvGameCoreDLL` using the existing legacy environment/settings:

```powershell
$env:TARGET = 'Release'
nmake observer_dump_writer
```

This builds only the diagnostic helper, not the game DLL. Its source is
`testing/observer_dump32.cpp`; its generated binary is ignored by Git and imports
only Windows system DLLs. Normal mod launches do not use it.

Balance and diagnostics launches automatically debug only their own child game.
The game starts normally; capture attaches after authenticated `started.json`
confirms GameStart. Starting Civ4 under a debugger can cause an early exit before
scenario setup, so startup itself is not captured. `crash-capture.json` records
whether attachment succeeded. An attachment failure is reported but does not
stop the test.
The final capture status also records received debug-event counts; successful
attachment alone is not proof that exception events were received. Process and
exception events are flushed to `debug-events.jsonl`. After an abnormal exit
without a captured dump, the launcher waits up to two minutes for Windows to
finish its per-PID dump in `%LOCALAPPDATA%/CrashDumps` and copies it into the run
as `crash-windows.dmp`. This fallback uses existing Windows dump configuration;
it does not enable WER or change the registry. Missing dumps are recorded explicitly.
Stall timeouts after GameStart save `hang-1.dmp` and `hang-2.dmp` with companion
JSON files before terminating the child. The samples are separated by at least
two seconds and contain live thread stacks/registers, allowing a busy loop or
blocked thread to be located even when no exception occurs. Capture failures
are recorded explicitly. This also works in performance mode without attaching
a debugger; the extra work occurs only after a stall timeout.
The launcher saves `crash-*.json` and `crash-*.dmp` inside the affected game folder
on serious native faults and unhandled exceptions. JSON identifies the exception
code/address, faulting thread, loaded module bases and last flushed heartbeat;
access-violation parameters identify read/write/execute and the accessed address.
First-chance evidence is captured before Civ4's handler runs: a handled fault can
therefore leave evidence even when the game completes. `unhandled` reports mark
exceptions that reached the debugger after application handlers failed. Capture
does not suppress application exceptions or change gameplay decisions.

Each batch preserves its exact `CvGameCoreDLL.dll` in `crash-build/`, along with
matching PDB/map files when available and the native source diff. Untracked native
`.cpp`/`.h` additions are retained under `crash-build/native-source-extra/`. Reporting Release
builds now generate optimized VC7.1 debug symbols; rebuild once after this change.
Keep the batch folder for analysis after subsequent DLL rebuilds. In WinDbg, add
`crash-build/` to the symbol/image paths, open the dump and select the JSON's
`thread_id` before inspecting its stack/registers.
These dumps save thread contexts without an exception stream, so use that thread
selection rather than `.ecxr`. No debugger install, registry change or administrator
access is needed to capture them. Capture errors are reported explicitly.

Performance mode does not attach a debugger, to avoid debug-event overhead in
measurements. Dumps and fault capture remain unverified in a user-operated game;
implementing this support does not start a run.

Copy `testing/observer.example.ini` to `testing/observer.local.ini` for optional launcher
defaults. That file alone cannot activate instrumentation. The launcher
creates a private per-run configuration and passes its path and a random
token only to the child process. The mod requires a matching token **and
process ID**. The configuration is removed afterward; even if the launcher
crashes, it cannot activate a later ordinary launch.

Recordings default to the ignored `testing/runs/` directory. Use
`--output-dir` to choose another location. Neither that directory nor the
local configuration is part of the playable release package. The dormant
runtime module is included because the event manager imports it.

Recording does not consume game randomness or write synchronized game data.
Experiment setup deliberately reseeds the RNGs; AI control is another separate
explicit mutation. This initial launcher rejects multiplayer, including
Pitboss/hotseat/PBEM. The observer flag is process-local and not serialized in
saves, so reopening a checkpoint normally does not enable AI control.

For 3000 BC and 800 BC observer runs, America is selected as the observer civilization. It
does not spawn during the first 150 turns (its ordinary spawn is turn 346).
If the setup screen retains Egypt or China, or Persia in the 800 BC start, the observer
transfers the active and human slots to America before RFC initialization, leaving the
previously selected civilization controlled by AI.
For 3000 BC the observer restores Egypt's playable flag because
RFC uses it to identify the early scenario. Other civilizations retain their
ordinary participation and spawn rules. The 600 AD observer remains China.

## Modes and output

### Performance-only recordings

For one AI-controlled **600 AD** game lasting **150 simulated turns**, seed 1,
Prince/Normal, with automatic setup as China:

```powershell
.\testing\run-test --mode performance --start 2 --runs 1 --turns 150 --seed 1 --startup-timeout 600 --stall-timeout 1800 --output-dir testing/runs/performance-600ad-150turns
```
The scenario starts at engine turn 181 (its StartYear remains -3000); the limit
counts completed turns from that start. Egypt's non-playable flag is preserved
so RFC's late-start initialization still recognizes the scenario.

The launcher accepts `--mode performance --scenario 600ad --turns 150`.
Performance mode also supports the default `--scenario 3000bc`. It requires AI
control, disables checkpoint saves, and skips gameplay snapshots, event payloads,
civilization tracking and diagnostic invariant scans. Activation and progress
files and exceptions remain available.

Performance mode applies the selected seed to both game RNGs during DLL
`CvGame.init`, before scenario initialization, rather than reseeding at GameStart.
The token/PID-bound `seed-initialized.ini` confirms the initialization stage and
effective seeds; a missing/mismatched marker stops the recording. No second
GameStart reseed discards the random draws made while initializing the scenario.
This earlier seeding and the new 150-turn duration establish a new benchmark;
older 100-turn recordings used later seeding and are not an identical replay.
Fixed seeds improve comparability but do not prove identical game trajectories
across mechanic changes or provide constant machine load.

Unit-AI boolean danger queries now stop at the first qualifying threat. Callers
that need exact threat counts retain the full scan. `unitAI.generatePath`
measures pathfinding; danger scan time stays in its parent AI scopes. Completion
elapsed time now uses the same high-resolution timer as turn boundaries.
`unitAI.AI_*Move` timers additionally distinguish combat, worker, exploration,
settler, missionary, naval and air roles. These include nested pathfinding and
danger timings; compare inclusive parent totals rather than adding them.
Captive, barbarian and the remaining movement roles are timed separately too.
`unitTask.*` timers cover regrouping, city targeting/guarding, pillaging,
post-attack decisions, follower actions and upgrade-city searches. Work units count
visited candidates for captive cities, regrouping units, target cities and pillage
tiles. `playerAI.*` timers separate mission-target scans and exact movement-threat
queries. Existing report tables include these scopes automatically.

### Retained turn-time improvements and evidence

The existing shared worker search remains. The retained November 8 gameplay
optimization caches harbor presence and food-trade attraction only during one
synchronous trade-route update pass, including nested city updates. It does not
cache across turns, civic transitions or later mutations, change update ordering,
or draw gameplay RNG. In the completed recording it avoided 81% of scoped
attraction recalculations and 85% of scoped harbor scans. All 153,670 sampled
native getter comparisons matched. These are work reductions, not measured
whole-trade or turn-time speedup factors.

Two defines remain in `Assets/XML/GlobalDefines.xml`:

| Define | Default | Purpose |
| --- | ---: | --- |
| `RFCMP_PERF_TRADE_CACHE` | 1 | Enable the pass-scoped trade cache. Set to 0 for an uncached comparison. |
| `RFCMP_PERF_SHADOW_INTERVAL` | 64 | Reporting-only deterministic cache/reference sampling. Set to 0 for clean timing runs. It does not draw gameplay RNG. |

Reports show configuration, `count.perf.trade.*` hit/miss/sample/mismatch counters,
`perf.trade.*Compute` timing and `check.perf.trade.*Reference` shadow timing under
**Optimization evidence**. Mismatches invalidate the cache-lifetime assumption;
zero samples provide no validation. Shadow time is included in turn timings.
Reporting remains compiled out of production DLLs and disabled in ordinary launches.

Expanded unit/mission/upgrade timings and the visible loading-screen turn counter
remain. `performance-outcomes.csv` records cities, units, population, gold and
research per player plus hashes of citizen assignments, improvement plans,
unit positions/missions and trade partners. These locate the first divergence
in matched runs, not full game-state equivalence; their cost is timed as
`reporting.outcomes`. `performance-decisions.csv` identifies units reaching the
original 100-iteration AI loop guard, without changing that fallback.

Bounded guard searches, target reuse/pruning, settlement/improvement planning
deferrals, clean-assignment skipping, civic refresh batching and the early
repeated-decision stop were removed. Their speed or gameplay evidence was
insufficient. In particular, isolated modeling of the implemented target bound
skipped only 1 of 512 requests on broad synthetic maps, with effectively unchanged
Python time. Its earlier 83% result used a tighter model-specific bound.

Historical recordings and offline results remain under ignored `testing/runs/`.
The final isolated result folder also preserves the benchmark/replay source under
`source/`; these models are research evidence, not installed game algorithms.
Python models and differing full-game trajectories do not establish native
turn-time gains. In-game multiplayer validation remains user-operated.

### Expanded parallelism assessment

Run `testing/Run Expanded Performance Profile.cmd` for one serial 3000 BC game,
seed 1, 400 turns, with a 600-second setup timeout and 1800-second stall timeout.
This launcher is user-operated; preparing it does not start a game.

The expanded DLL records city AI production/build/worker planning, plot culture,
trade influence, espionage visibility, player maintenance, diplomacy and game
turn substeps. Native callback scopes attribute Python event time within DLL
parents. Trade updates separate clearing, scoring/selection and commitment;
scoring still includes intermediate route assignments and revelation, so it is
not a pure worker-ready calculation. Search queue visits and scored candidates
are recorded as `work_units`; settlement-value batches also count native tile
evaluations without timing each tile. No gameplay order or RNG calls are changed.

`performance-native.csv` adds inclusive call-duration histogram bins (<0.1 ms,
0.1-1 ms, 1-10 ms, 10-100 ms, >=100 ms). Reports show calls, mean/max call size,
work units, inclusive/exclusive elapsed shares and exclusive milliseconds per
turn. Histograms identify where dispatch would need batching; they do not prove
that calls share unchanged inputs or may safely run concurrently.

`performance-runtime.csv` samples process and main-thread CPU time with Windows
accounting APIs once per native timing flush, plus cities, units and alive
players. Explicit start/end turns distinguish these intervals from Python
EndGameTurn intervals. CPU busy percentage distinguishes computation from time
off CPU, but off-CPU time does not uniquely identify rendering or waiting.
Function scopes still measure wall time, not individual function CPU time.

The analyzer reports the full pre-exception window and its last 100 recorded
turns, excluding the first affected turn onward. It includes p95 turn intervals
and optimistic 2/4/8-worker ceilings for candidate subsystems. These ceilings
assume full parallelizability and zero overhead; actual safe batching,
snapshot/commit overhead, worker scaling and multiplayer determinism require a
prototype and separate validation. Legacy recordings remain readable, with
missing CPU/histogram data identified as unavailable.

The very frequent `unitAI.plotDanger` timer is removed; its cost stays inside
parent unit-AI/path timers. Detailed per-node/path-destination logging remains
disabled. Additional profiling changes benchmark overhead, so compare future
implementations using this same instrumentation configuration.

### Drought state storage

Drought state, including the river reach catalogue, is saved in its own DLL
payload using Python 2.4's binary pickle protocol 2. Shared RFC script-data
lookups no longer deserialize or rewrite that catalogue. The drought update
reads and writes its payload once per turn; event rules and RNG order are
unchanged. This save-layout change targets new games. Turn-time gains and
save/load and multiplayer behavior still need user-operated validation.

### Plot-culture follow-up

The same `Run Expanded Performance Profile.cmd` includes targeted culture
diagnostics. The experimental lazy irrigation allocation and duplicate
working-city-refresh removal were reverted after the comparison showed no
measurable benefit. Original allocation and refresh behavior is restored;
diagnostic timers remain active during performance recordings.

Reports distinguish normal city-turn culture from explicit immediate ownership
updates. Timers under `culture.*` include only work nested inside
`CvCity::doPlotCulture`; equivalent `plot.*`/`plotGroup.*` timers capture other
callers. Real owner changes separate old/new sight, working-city assignment,
irrigation, yields, direct plot-group updates, unit validation and symbols.
Plot-group recalculation separates connectivity flood fills from rebuilding;
the counters show how often a check finds the existing group still connected,
and average group sizes. Checks triggered indirectly by visibility appear under
the corresponding sight scope as well as the nested group scope.

Culture call-duration bins now record elapsed seconds as well as call counts,
so the report can quantify how much time the rare slow calls consume. The
slowest-culture-turn table combines duplicate native flush rows and shows
ownership, network-check, rebuild and irrigation costs alongside culture totals.
Inclusive columns overlap. Historical recordings retain counters for avoided
irrigation allocations and duplicate working-city refreshes. New recordings
count the restored irrigation allocations without reporting avoided work.

This adds profiling overhead and does not establish a measured speedup. Network
updates still run immediately. Following the targeted comparison, plot-group
rebuilding now retains the reached component when its starting tile belongs to
the trade network and it contains more than half the original group. Only the
unreachable members are removed and reassigned, in their original list order,
through the existing resource-accounting methods. A membership/count mismatch,
invalid starting tile or small component retains the original full rebuild.

Connected groups still use one allocation-free connectivity check. A split
eligible for retention performs a second search to collect membership, followed
by incremental removal/reassignment. Timers distinguish `collectComponent`,
`incremental` and full fallback `rebuild`; counters record retained and detached
memberships. Compare the inclusive `plotGroup.recalculate` totals across all
callers, since the full-rebuild child alone no longer represents every split.
This changes internal group IDs/lifetimes and requires all multiplayer peers to
use the same DLL. Gameplay resource and connectivity behavior needs validation
in the user-operated run; no speedup or multiplayer validation is claimed.

Run the same 400-turn seed-1 launcher for the next comparison; no game is started
by building or analysing recordings.

### Worker candidate distance fields

Land AI workers travelling alone now share a lazy Dijkstra distance field across
candidate queries in one worker decision, with separate fields for movement flags.
Terrain/road movement costs, ownership/damage costs, danger and movement permissions
use the existing rules. One movement-state label per plot is an approximation;
candidate rankings and arrival estimates may differ. Mission execution still uses
the engine pathfinder. Human automation, combat workers, groups, cargo and unsupported
flags retain the engine search. Fields are discarded at the end of each decision;
integer costs and plot-index ties make the new search deterministic.
The algorithm uses the [single-source distance-field pattern](https://www.redblobgames.com/pathfinding/distance-to-any/),
extended to weighted movement with Dijkstra's algorithm.

The November 2 seed-1 XL comparison reduced mean turn-boundary time for turns
200-249 from 7.773 to 2.994 seconds. Combined engine/shared pathfinding fell from
5.915 to 1.432 seconds per turn. All 250 sampled city/unit/alive-player counts
matched the baseline; this does not establish identical routes or gameplay.
The remaining shared-search cost is concentrated in `AI_retreatToCity`
(about 0.95 seconds per late turn). No replay comparisons were available from
that run because the original capture threshold produced no files.
The November 3 capture run saved two resource-improvement batches (ten queries):
paired shared/legacy query times were 2.559/10.776 ms in total (4.21x faster),
with matching reachability, arrival turns and remaining movement, and zero
native/replay mismatches. These samples do not cover the retreat bottleneck.
Weighted A* with weight 32 reduced expansions on those local queries, but
broader destination probes on the saved graphs favored sharing explored regions
over restarting searches. This is search-work evidence, not a DLL speed estimate.

Worker retreats now collect eligible cities before searching and stop the shared
field at the first eligible city reached in path-cost order. Already explored
cities can be reused. Safer-city preferences, primary-area/airlift restrictions,
turn limits and fallback phases remain; noncombat workers in no danger skip
the impossible search for a city with negative danger. City selection now favors
path cost rather than exhaustively comparing every city's arrival turn, so
choices may differ. Other unit roles keep their previous retreat selection.
Speedup for this change has not yet been measured.

For a short user-operated comparison, `Compare Retreat From Autosave.cmd` selects
the preserved before/after production DLLs under ignored `testing/bin/retreat-comparison/`.
Close Civ4, select **before**, load a fixed autosave and time 3-5 end turns. Close
Civ4, select **after**, reload the same save and repeat the same turns/actions.
Use the same graphics settings and finish with **after** installed. Neither the
switcher nor the assistant launches the game. No reporting build or full observer
run is needed. These local DLL snapshots must be prepared again in a fresh checkout.
The save fixes the initial state; changed AI choices can diverge afterward.

Double-click `Profile XL Worker Paths.cmd` to build the reporting DLL, run one
250-turn 3000 BC XL capture game with seed 1, and restore the production DLL afterward.
Pass `-IncludeCleanRun` to the PowerShell script to precede capture with a separate
clean timing run. Capture uses `--capture-worker-paths`: one worker decision
with at least four candidate queries or a query expanding at least 256 plots is
captured every 25 turns from turn 150 through 350. The former 16-query threshold
produced no captures in the November 2 XL run, whose expensive decisions were
short retreat-to-city batches. Missing capture reports now make the launcher
return an error even when the game itself completes. No game is started by
compiling or analyzing this code.
Mode switches compare the selected cached DLL with the shared output by content,
so a newer production DLL cannot mask an older reporting build. The launcher
verifies the published DLL hashes and mode tag before proceeding. Build logs
are kept separately as `legacy-toolchain/worker-profile-build-0.log` and
`legacy-toolchain/worker-profile-build-1.log`.

Captures write `worker-path-*-queries.csv` with paired native/legacy query timings
and `worker-path-*-flags<N>.json` with replayable terrain, road costs, permissions,
danger and movement state. Sampled turn durations include substantial graph-export
and comparison overhead; use a clean run for whole-game timing. Query CSV timings
exclude graph export. Capture is reporting-only and requires the explicit launcher
flag; normal games and ordinary performance recordings do not export graphs.

The capture run automatically writes `worker-path-report.md` and
`worker-path-summary.json`. Regenerate with
`python testing/analyze_worker_paths.py <run-or-batch-folder>`.
The analyzer checks that captured native results and expansion counts replay,
compares repeated A* and weighted A* (weights 8 and 32), and reports changes in
reachability/arrival estimates. Repeated A* is an independent algorithm reference;
the paired in-game timings, which honor legacy reuse requests, measure actual
engine comparisons. Python replay times are not estimates of DLL speed.

### Historical path query detail

Detailed path-query collection is disabled: simulations no longer write
`performance-paths.csv`, count per-node callbacks or build destination batches.
Broad pathfinding, danger and unit-role timers remain in the normal performance
report. The analyzer can still read detailed CSVs in historical recordings.

Python event handlers and RFC turn-system entry points (including stability,
implosion, spawns, barbarians, religion, resources, unique powers, AI wars,
plague, victory and communications) use the Windows Python 2.4 `time.clock`
high-resolution wall timer. Timings are aggregated and written once per
EndGameTurn into the usual `turns.jsonl`, compressed on exit. These records
contain timing statistics rather than city/unit state.

The launcher automatically writes `performance-report.md` and
`performance-summary.json` in each game folder, under
`testing/runs/performance-600ad-150turns/`. To regenerate them manually:

```powershell
python testing/analyze_performance.py <run-or-batch-folder>
```

Inclusive times overlap nested measurements. Exclusive times subtract only
instrumented children in the same layer; DLL timings can include Python
callbacks, so do not add both layers together. Turn-boundary intervals include
UI/rendering waits as well as simulation. Instrumentation has overhead and
does not measure every function; compare matching builds/settings/seeds.

### Gameplay recordings

Both modes write `turns.jsonl`: metadata, an initial snapshot and state
snapshots at the configured interval (`--record-interval`, default 1).
The final state is always recorded, including when the limit is not a multiple
of the interval. The boundary is **after RFC end-turn implosion
processing and before the next turn's trade recalculation**, not an arbitrary
screen capture. Each record is appended and the file closed immediately,
keeping earlier lines readable if a later write is interrupted. Civ4's reduced
Python library has no `gzip` module, so the external Python 3 launcher compresses
the log to `turns.jsonl.gz` after its child game exits. If the launcher itself
is interrupted or compression fails, plain JSONL remains usable. The analyzer
accepts both formats and reports incomplete trailing records.

City acquisition events include `old_owner`, `new_owner` and `conquest`;
`new_owner` identifies the conqueror when `conquest` is true. City razing events
include `razer`, taken from the engine event rather than the city's current
owner. City events also include civilization XML names for each recorded owner
and razer (`owner_civilization`, etc.); unknown players use null. These fields
are recorded in both balance and diagnostics mode. A barbarian razer identifies
the barbarian player, not the attacking unit type. Older recordings lack the
new attribution fields.

Events retain their actual game turn/year and are collected between snapshots.
Lightweight per-turn tracking preserves civic usage counts, first-establishment
dates and 0/10/25/50-turn establishment checkpoints even with sparse snapshots.
Records distinguish `elapsed_turns` from the engine's zero-based `turn` and
include `span_turns`; the analyzer does not count ten snapshots as ten simulated
turns. Population/army dominance peaks and diagnostic invariants are evaluated
only at snapshot boundaries, so sparse sampling can miss short-lived changes.

| Data | Balance | Diagnostics |
| --- | --- | --- |
| Seed, build fingerprint, speed, difficulty, game options and info ID dictionaries | Yes | Yes |
| Civilization population, cities, land, gold/rate, research/rate, era, tech count, power, army composition, civics, religion and stability | Yes | Yes |
| Basic city population, food, imports/exports, yields, happiness, health and slaves | Yes | Yes |
| War, city founding/conquest/razing, technologies, religion, victory and observed civic/alive/religion changes | Yes | Yes |
| Espionage spending, forces, assignments, buildup, cooperation, target effects and actual stolen research/gold (every turn) | Yes | Yes |
| Arabian combat units: positions, damage, movement, roles, groups, missions, targets and cached AI decisions (every turn) | Yes | Yes |
| Exact known-tech lists, all-unit positions/damage/XP/promotions | No | Yes |
| Buildings, specialists, production target/progress, occupation and city/tile culture | No | Yes |
| Routes with infrastructure efficiency, profit and net food; slave revolt chance | No | Yes |
| Initial terrain/features/resources/improvements/routes/owners and subsequent changes | No | Yes |
| Global food conservation and city export-cap checks | No | Yes |

Detailed espionage recording version 1 writes a separate `kind: espionage`
record at every EndGameTurn in balance and diagnostics mode, independently of
`--record-interval`. It is disabled in performance mode and ordinary games.
Metadata identifies the version and maps the six focus IDs. Established major
players are included, plus eliminated/cityless players with a previous-turn
gold transfer still to report. The observer only reads state; it does not choose
targets, run AI decisions or roll gameplay RNG.

Each player records base/effective EP, slider, cooperation EP and stability,
political stability penalty, research project/progress/cost, current research
rate and actual research stolen on that player turn. Each force records active
and pending focus, assigned player IDs, next-review countdown, funding in basis
points of total EP, per-target concentration percentage, and all six stored
focus-maturity percentages. A funding value of 4333 means 43.33% of total output;
`buildup_bp` uses basis points too, with -1 for No operations.

Every unique assigned target records war, mutual attitudes, agreement, access,
embassy, routes and resistance; raw stocks; current research contribution;
military combat/infiltration/tracking effects; political influence, culture
budget, civic/client probabilities and relations; dynastic stage/eligibility/
chance; economic shares/art probability; cooperation contribution/influence;
and discovery probability for each focus. Effects combine all assigned forces
of that focus: do not sum a target's effect again for each force. Stocks are in
whole EP-equivalent points, culture budget in hundredths, and fields ending
`_bp` are hundredths of a percent (negative dynastic chance means regression).
Mutual attitudes are AI attitude IDs; human agreement consent still uses the
gameplay trust rule. Probabilities and budgets describe current state, not
proof that a roll succeeded or a transfer happened. Actual food/art theft,
discovery incidents, civic adoption and client creation are not separately
attributed by these records.

Gold fields are actual previous-completed-game-turn transfers from the financial
advisor ledger. `gold_transfer_turn` identifies their accounting window, which
lags the current engine turn by one; the run's final engine turn is therefore
not included in gold totals. The analyzer deduplicates windows and player-turns,
never multiplies them by snapshot spans. `report.md` adds civilization totals
and per-era force usage, target concentration, maturity and military effects.
`summary.json` retains the counters by civilization/era and observed assignment
changes; full per-turn details remain in the recordings. Older recordings show
espionage as unavailable, not zero. These observations support balance analysis
but do not establish causal impact or multiplayer correctness.

`arabian_army_state` events capture every combat unit each turn after Arabia
has a city, and for any other nation while its full jihad event is active,
even with `--record-interval` greater than one. Each event identifies its player.
Army recording version 2 adds the unit's `campaign`, effective `group_campaign`,
`attached_general` flag and Unicode `general_name`; metadata maps campaign IDs
to names. A campaign ID of -1 means unassigned. Observation does not run AI or
pathfinding evaluations. The records also include group
heads/sizes, activity, mission queues (`type, data1, data2, flags`), mission
plot/unit targets, area AI/target city (`x, y, owner`), and head-group war plans
(`team, at_war, plan`). Metadata maps AI/activity/war-plan IDs to names; mission
IDs use the existing `infos.mission` dictionary. Missing targets use `-1`.

The DLL caches the last successful branch in attack, city-assault, reserve,
counter and city-defense movement; no AI predicates are repeated for logging.
`decision_fresh` distinguishes this turn's decisions from old ones; followers
and units continuing queued missions may have no fresh decision.
`AI_update:entered` and `other_return` indicate an uncovered branch, not a
specific explanation. `city_target_result` distinguishes a selector that was
not attempted, no reachable city, no approach tile, already at the chosen
approach tile, and a queued advance; `selected_city_target` gives its coordinates.
These fields describe `AI_targetCity`, not barbarian/minor-city selectors.
`decision_markers` counts diagnostic markers this turn
(including entry), not moves. Stack readiness uses `-1` when not evaluated;
ignore cached readiness when the decision is stale. `unchanged_position_turns`
counts consecutive equal end-turn positions, which can also include legitimate
guarding or moving away and back. These diagnostics are transient, excluded
from saves, and disabled in performance mode and ordinary games.

The 2026-10-19 40-game batch exposed an inherited ten-unit iteration cap in
`CvSelectionGroup::canMoveThrough`: groups above ten members rejected paths
through intermediate tiles and repeatedly chose safety or staging. The cap is
removed; every member still has to pass the normal movement restrictions.
The correction needs confirmation in a subsequent user-operated recording.

Diagnostics are detailed observations, **not a replacement save format**:
they do not serialize every engine field, mission queue, plot culture or
private mechanic timer. Checkpoints preserve the full game state. Not every
custom event has a dedicated semantic label yet; many appear through city,
civic and alive-state changes. Balance-mode summaries do not claim to explain
the cause of a collapse or prove that a popular civic is overpowered.

Errors represent the implemented invariants or Python exceptions. A route
with zero efficiency at the recording boundary is marked **investigate**,
because connections may have changed before the next route recalculation.
The checks do not yet cover every civic, inheritance rule or slave transaction.

`started.json`, `heartbeat.json`, `complete.json` and `failed.json` communicate
progress with the launcher. Saves are written initially, periodically and at
completion when `--checkpoint-interval` is positive; use 0 to disable them.
Defaults are 100 turns for balance and 25 for diagnostics. Engine save/load
behavior still requires in-game validation. Observer logging failures disable
logging and are reported separately from gameplay exceptions.

## Analyze a run or batch

```powershell
python testing/analyze_observer.py testing/runs/<batch-directory>
python testing/analyze_observer.py testing/runs/<new-batch> --compare testing/runs/<baseline-batch>
```

This streams records into `report.md` and `summary.json`, including:

- Final survival/population (both all-game and survivor-only medians) and population
  shares at exact common 50-turn elapsed boundaries and the run end.
- Survival, population, technology count and power 0/10/25/50 turns after first
  establishment (first owned city, not necessarily the historical spawn turn).
- Labor civic starting spells, switch destinations and completed durations,
  separated from ongoing right-censored spells and deaths.
- Slave employment conditional on active Slavery, with assigned and free slaves
  separated. Snapshot counts are not extrapolated to city-turn exposure.
- Food by city size (1-3, 4-7, 8+): local production, imports, exports, consumption,
  surplus, storage fill, deficit samples and observed net population changes.
  Normal samples exclude disorder, anarchy, occupation and food-based production.
  Population losses alone do not establish famine.
- Semantic collapse events for barbarian losses, halved city count, lost homeland
  and stability civil war, distinguishing inheritance from full/partial fragmentation.
- Sparse labor evaluations copied from existing DLL calculations, including raw
  and current-civic-adjusted scores. These can originate in planning as well as
  revolution selection; they do not certify an actual switch. No civic scoring is
  re-run for reporting. Evaluations are sampled when current/best civic changes
  and at 25-turn boundaries when an evaluation occurs; sample frequency is biased
  towards changes and must not be interpreted as preference prevalence.
- Apostolic Palace/Papacy/Crusade coverage: founding requests and choices, accumulated
  refusal penalties and exact diplomatic refunds, Palace activation changes,
  courier schedules/delivery, frozen voting weights, votes with civic context,
  results and resolution effects, Crusade deadlines/activity, plunder and combat
  rewards, coalition joins, new holy states and selected/completed settlements.
  Native state is recorded every turn in balance/diagnostics autoplay, independently
  of the expensive snapshot interval, immediately before `EndGameTurn` callbacks.
  It includes reserved Papal/Crusader slots, coalition/target masks, war/peace/access
  permissions and pending ballots. Events are retained until the next snapshot.
  Automatic findings flag broken coalition peace/access, separate Crusade peace,
  invalid Palace activation, retained refusal penalties, incorrect timer resets,
  settlement owners, religious reform or refunds, and Ancestor Worship with a
  state religion. The report shows observed coverage; unexercised paths remain
  unverified. Recordings do not establish multiplayer popup or rendered HUD behavior.
- A compact run-integrity table and grouped diagnostics with one traceback per
  error signature, affected seeds and first error turn.

Raw civic exposure, era dates and full findings remain in `summary.json`; the
main report omits raw civic-frequency lists, the fixed 40-percent dominance column
and repeated per-game tracebacks. Same-age 50-turn survival remains in an appendix;
all establishment checkpoints remain in the JSON.

With `--compare`, `comparison.md` pairs unique matching seeds with identical
settings, scenario, mode, recording interval and final turn. It reports paired
population/city/technology deltas at exact common boundaries, paired medians and
population-delta ranges. Each build pair remains separate. Missing/ambiguous
pairs and affected recordings are excluded, not converted to zero. In particular,
the previous 20-game batch has only nine games without recorded errors, so a
clean comparison cannot contain all twenty seeds. Error-free selection itself
may correlate with gameplay and is not a causal guarantee.

Only complete recordings without recording-integrity issues contribute to pooled
balance tables. Games with gameplay errors have their own explicitly qualified
tables and are excluded from matched comparisons. Duplicate seeds within a
cohort are excluded from pooled statistics. Different build
fingerprints, modes, AI-control settings, effective game settings and final
turns are separated into cohorts. Runs are not automatically independent:
avoid counting repeated seeds as additional independent evidence. Older recordings
remain readable; missing context, assigned/free slave splits and semantic collapse
events are reported as unavailable rather than inferred. Era-entry
dates include civilization spawns with advanced starting technologies.

Keep settings constant within an experiment and compare matching seeds across
builds. AI-only results measure the current AI; they do not establish human
multiplayer balance or synchronization. In-game startup, Python 2.4 execution,
AI control and multiplayer behavior have not been validated by this implementation.
