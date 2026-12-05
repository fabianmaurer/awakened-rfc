from Reporting import ENABLED as REPORTING_ENABLED
if not REPORTING_ENABLED:
    raise ImportError("Reporting requires a DLL built with ARFC_ENABLE_REPORTING=1")

# Optional developer instrumentation. Compatible with Civilization IV Python 2.4.
# No XML lookups, files, RNG calls or event hooks when the launcher is absent.
import os
import time
import traceback

SCHEMA = 2
CURRENT = None


def record_mechanic(event, player, details):
    """Optional semantic event; a recording failure must not affect gameplay."""
    observer = CURRENT
    if observer is None or not observer.enabled or not observer.started or observer.mode == 'performance':
        return
    try:
        item = {'event': event, 'player': player, 'turn': observer.game.getGameTurn(),
                'year': observer.game.getGameTurnYear()}
        item.update(details)
        observer.events.append(item)
    except:
        observer.fail('mechanic_recording')


def record_religion_purge(player, values):
    fields = ('city', 'founded', 'x', 'y', 'retained_religion', 'happiness_before',
              'happiness_change_expected', 'effort100_before', 'religions_before',
              'ai_value', 'happiness_after', 'effort100_after', 'religions_after', 'unit_type')
    record_mechanic('administration_religion_purged', player, dict(zip(fields, values)))


# Semantic payload version 1. Fields mirror the guarded native call sites.
APOSTOLIC_FIELDS = {
    'papal_request': ('decision', 'can_become', 'cities', 'x', 'y', 'refuge'),
    'papal_decision': ('decision', 'choice'),
    'papal_penalty_applied': ('observer', 'amount', 'accumulated', 'attitude_extra_after'),
    'papal_penalty_cleared': ('observer', 'amount', 'attitude_extra_before', 'attitude_extra_after'),
    'papal_palace_effects': ('enabled',),
    'papacy_founded': ('previous_owner', 'became_papacy', 'rome_owner', 'enabled'),
    'papal_rome_lost': ('recovery_deadline',),
    'papal_dissolved': ('recovery_deadline',),
    'council_opened': ('ballot', 'proposal', 'target_player', 'region', 'deadline', 'threshold_percent'),
    'council_voter': ('ballot', 'weight', 'delivery_turn'),
    'council_delivered': ('ballot', 'weight', 'deadline'),
    'council_vote': ('ballot', 'choice', 'weight', 'deadline'),
    'council_result': ('ballot', 'proposal', 'passed', 'yes', 'no', 'abstain', 'total', 'required'),
    'council_resolution_applied': ('ballot', 'proposal'),
    'council_closed': ('ballot', 'palace_active'),
    'council_reformed': ('ballot', 'required_legitimation', 'required_religion_civic', 'actual_legitimation', 'actual_religion_civic'),
    'council_tithe': ('ballot', 'gold_change', 'recipient', 'gold_after'),
    'council_college_paid': ('ballot', 'cost', 'gold_after'),
    'council_college_grant': ('ballot', 'tech', 'research_grant', 'team'),
    'crusade_started': ('region', 'end_turn', 'base_duration', 'inactivity_duration'),
    'crusade_ended': ('region', 'end_turn', 'reason'),
    'crusade_joined': ('team', 'region'),
    'crusade_activity': ('team', 'enemy_team', 'x', 'y', 'previous_end_turn', 'end_turn', 'inactivity_duration'),
    'crusade_plunder': ('amount', 'accumulated', 'enemy_team', 'x', 'y'),
    'crusade_reward': ('amount', 'rewards_received', 'x', 'y'),
    'crusade_state_founded': ('sponsor', 'state_religion', 'legitimation', 'religion_civic'),
    'crusade_settlement_selected': ('recipient', 'previous_owner', 'x', 'y', 'priority', 'new_state'),
    'crusade_settlement_completed': ('recipient', 'actual_owner', 'x', 'y', 'state_religion'),
}


def record_apostolic_mechanic(event, player, values):
    observer = CURRENT
    if observer is None or not observer.enabled or not observer.started or observer.mode == 'performance':
        return
    try:
        fields = APOSTOLIC_FIELDS[event]
        details = dict(zip(fields, list(values)[:len(fields)]))
        if event == 'council_vote':
            from CvPythonExtensions import PlayerVoteTypes
            choices = dict([(int(getattr(PlayerVoteTypes, key)), key) for key in
                            ('PLAYER_VOTE_YES', 'PLAYER_VOTE_NO', 'PLAYER_VOTE_ABSTAIN')])
            details['choice_name'] = choices.get(details['choice'], 'INVALID')
            voter = observer.gc.getPlayer(player)
            details['civics'] = [voter.getCivics(c) for c in range(observer.gc.getNumCivicOptionInfos())]
            details['state_religion'] = voter.getStateReligion()
            details['human'] = voter.isHuman()
        elif event == 'papal_decision':
            details['choice_name'] = ('cede_rome', 'refuse', 'become_papacy')[details['choice']]
        elif event == 'crusade_ended':
            details['reason_name'] = ('inactivity', 'targets_eliminated', 'coalition_eliminated')[details['reason']]
        elif event == 'crusade_settlement_selected':
            details['priority_name'] = ('historical_claim', 'christian_neighbor', 'dedicated_independent')[details['priority'] - 1]
        record_mechanic(event, player, details)
        rule = None
        if event == 'crusade_activity' and details['end_turn'] != max(details['previous_end_turn'], observer.game.getGameTurn() + details['inactivity_duration']):
            rule = 'crusade_activity_deadline'
        elif event == 'papal_penalty_cleared' and details['attitude_extra_after'] != details['attitude_extra_before'] + details['amount']:
            rule = 'papal_refusal_refund'
        elif event == 'crusade_settlement_completed' and details['recipient'] != details['actual_owner']:
            rule = 'crusade_settlement_owner'
        elif event == 'council_reformed' and (details['required_legitimation'] != details['actual_legitimation'] or details['required_religion_civic'] != details['actual_religion_civic']):
            rule = 'council_religious_reform'
        if rule:
            record_mechanic('apostolic_violation', player, {'severity': 'error', 'rule': rule, 'source_event': event})
    except:
        observer.fail('apostolic_event_recording')


def record_apostolic_state(header, flat_players, flat_teams, flat_pairs, flat_ballots):
    observer = CURRENT
    if observer is None or not observer.enabled or not observer.started or observer.mode == 'performance':
        return
    try:
        header_keys = ('version', 'papal_player', 'refuser', 'retry_turn', 'palace_active',
                       'rome_owner', 'rome_christian', 'founding_eligible', 'palace_buildings',
                       'crusade_region', 'crusade_end_turn', 'base_duration', 'inactivity_duration')
        if header[0] == 2:
            header_keys += ('seat_x', 'seat_y', 'protector', 'exile', 'conqueror')
        if len(header) != len(header_keys) or header[0] not in (1, 2):
            raise ValueError('Unexpected apostolic state payload')
        details = dict(zip(header_keys, header))
        if header[0] == 2:
            details['seat_owner'] = details['rome_owner']
            details['seat_christian'] = details['rome_christian']
        def rows(values, keys):
            width = len(keys)
            if len(values) % width:
                raise ValueError('Incomplete apostolic state rows')
            return [dict(zip(keys, values[i:i+width])) for i in range(0, len(values), width)]
        player_keys = ('id', 'alive', 'team', 'state_religion', 'legitimation',
                       'religion_civic', 'gold', 'plunder', 'rewards', 'holy_state')
        if header[0] == 1:
            player_keys += ('refusal_penalty', 'attitude_extra_to_refuser', 'cities')
        else:
            player_keys += ('refusal_turns', 'papal_relation_to_refuser', 'cities')
        details['players'] = rows(flat_players, player_keys)
        details['teams'] = rows(flat_teams, ('id', 'alive', 'participant', 'target'))
        details['pairs'] = rows(flat_pairs, ('team', 'other', 'at_war', 'can_declare_war', 'can_change_war_peace', 'military_access'))
        details['ballots'] = rows(flat_ballots, ('ballot', 'proposal', 'deadline', 'player', 'weight', 'delivery_turn', 'choice'))
        details['boundary'] = 'native pre-EndGameTurn; before RFC end-turn callbacks'
        record_mechanic('apostolic_state', -1, details)
        players = dict([(p['id'], p) for p in details['players']])
        teams = dict([(t['id'], t) for t in details['teams']])
        gc = observer.gc
        christian = gc.getInfoTypeForString('RELIGION_CHRISTIANITY')
        tolerance = gc.getInfoTypeForString('CIVIC_TOLERANCE')
        atheism = gc.getInfoTypeForString('CIVIC_STATE_ATHEISM')
        issues = []
        if details['palace_active']:
            pope = players.get(details['papal_player'])
            if not pope or details['rome_owner'] != details['papal_player'] or pope['state_religion'] != christian or pope['religion_civic'] == tolerance or details['palace_buildings'] <= 0:
                issues.append('palace_active_without_christian_papal_rome')
        pope = players.get(details['papal_player'])
        if pope and pope['alive'] and pope['religion_civic'] == atheism:
            issues.append('papacy_adopted_state_atheism')
        if header[0] == 1 and details['refuser'] >= 0 and details['rome_owner'] != details['refuser']:
            issues.append('refusal_penalty_survived_loss_of_rome')
        if header[0] == 1 and details['refuser'] < 0 and sum([p['refusal_penalty'] for p in players.values()]):
            issues.append('refusal_penalty_without_refuser')
        if details['crusade_region'] >= 0:
            for pair in details['pairs']:
                other = teams[pair['other']]
                if other['participant']:
                    if pair['at_war'] or pair['can_declare_war'] or not pair['military_access']:
                        issues.append('coalition_peace_or_access:%d:%d' % (pair['team'], pair['other']))
                elif other['target'] and (not pair['at_war'] or pair['can_change_war_peace']):
                    issues.append('binding_crusade_war:%d:%d' % (pair['team'], pair['other']))
        for issue in issues:
            record_mechanic('apostolic_violation', -1, {'severity': 'error', 'rule': issue, 'boundary': details['boundary']})
    except:
        observer.fail('apostolic_state_recording')


def record_labor_evaluation(player, current, best, flat_scores):
    observer = CURRENT
    if observer is None or not observer.enabled or not observer.started or observer.mode == 'performance':
        return
    try:
        turn = observer.game.getGameTurn()
        previous = observer.labor_evaluations.get(player)
        marker = (current, best)
        if previous and previous[1] == marker and (turn % 25 != 0 or previous[0] == turn):
            return
        observer.labor_evaluations[player] = (turn, marker)
        scores = [list(flat_scores[i:i+3]) for i in range(0, len(flat_scores), 3)]
        record_mechanic('labor_evaluation', player, {'current': current, 'best': best,
                        'scores': scores, 'context': 'AI_bestCivic; not a committed revolution'})
    except:
        observer.fail('labor_evaluation_recording')


def json_text(value):
    """Small ASCII JSON encoder; the embedded Python predates stdlib json."""
    if value is None:
        return 'null'
    if value is True:
        return 'true'
    if value is False:
        return 'false'
    if isinstance(value, (int, long)):
        # Boost.Python enum.__str__ may be a symbolic name, not a JSON number.
        return str(long(value))
    if isinstance(value, float):
        return str(value)
    if isinstance(value, dict):
        return '{' + ','.join([json_text(k) + ':' + json_text(value[k]) for k in sorted(value.keys())]) + '}'
    if isinstance(value, (list, tuple)):
        return '[' + ','.join([json_text(v) for v in value]) + ']'
    if not isinstance(value, unicode):
        value = unicode(str(value), 'utf-8', 'replace')
    out = []
    for char in value:
        code = ord(char)
        if char == '"' or char == '\\':
            out.append('\\' + str(char))
        elif code < 32 or code > 126:
            out.append('\\u%04x' % code)
        else:
            out.append(str(char))
    return '"' + ''.join(out) + '"'


class Observer:
    def __init__(self):
        global CURRENT
        if CURRENT is not None:
            CURRENT.restore_camera()
        CURRENT = self
        self.enabled = False
        self.started = False
        self.reveal_map = False
        self.events = []
        self.previous = {}
        self.administration_previous = {}
        self.births = {}
        self.turns = 0
        self.error_count = 0
        self.last_snapshot = 0
        self.civic_exposure = {}
        self.labor_evaluations = {}
        self.jihad_positions = {}
        self.checkpoints_seen = set()
        self.camera_pending = False
        self.camera_elapsed = 0.0
        self.camera_original = None
        self.performance = {}
        self.performance_stack = []
        self.performance_boundary = None
        self.performance_start = None
        self.performance_recent_turns = []
        self.output = None
        config = os.environ.get('AWAKENED_RFC_OBSERVER_CONFIG')
        token = os.environ.get('AWAKENED_RFC_OBSERVER_TOKEN')
        if not config or not token:
            return
        try:
            import ConfigParser
            parser = ConfigParser.RawConfigParser()
            parser.read(config)
            def get(key):
                return parser.get('Observer', key)
            if get('Token') != token or int(get('ProcessId')) != os.getpid():
                return
            self.mode = get('Mode').lower()
            self.scenario = '3000bc'
            if parser.has_option('Observer', 'Scenario'):
                self.scenario = get('Scenario')
            if self.scenario not in ('3000bc', '800bc', '600ad'):
                raise ValueError('Unsupported observer scenario/mode')
            self.xl = (parser.has_option('Observer', 'XL') and parser.getboolean('Observer', 'XL'))
            if self.xl and self.scenario not in ('3000bc', '800bc'):
                raise ValueError('Unsupported XL observer scenario')
            if self.mode == 'off':
                return
            if self.mode not in ('balance', 'diagnostics', 'performance'):
                raise ValueError('Invalid observer mode')
            self.output = os.path.abspath(get('OutputDirectory'))
            self.autoplay = parser.getboolean('Observer', 'Autoplay')
            self.reveal_map = (parser.has_option('Observer', 'RevealMap') and
                               parser.getboolean('Observer', 'RevealMap'))
            self.unattended = (parser.has_option('Observer', 'Unattended') and
                               parser.getboolean('Observer', 'Unattended'))
            self.limit = int(get('Turns'))
            self.checkpoint_interval = int(get('CheckpointInterval'))
            self.autosave_interval = 0
            if parser.has_option('Observer', 'AutosaveInterval'):
                self.autosave_interval = int(get('AutosaveInterval'))
            if self.autosave_interval < 0:
                raise ValueError('Autosave interval must be zero or positive')
            self.record_interval = parser.getint('Observer', 'RecordInterval')
            self.seed = int(get('Seed'))
            self.version = get('ModVersion')
            self.fingerprint = get('RuntimeFingerprint')
            self.run_id = get('RunId')
            self.resume_turn = None
            self.resume_hash = None
            if parser.has_option('Observer', 'ResumeTurn'):
                self.resume_turn = int(get('ResumeTurn'))
                self.resume_hash = get('ResumeSHA256')
            self.naval_trace = (parser.has_option('Observer', 'NavalTrace') and
                                parser.getboolean('Observer', 'NavalTrace'))
            if self.limit < 1 or self.record_interval < 1:
                raise ValueError('Turns must be positive')
            if not os.path.isdir(self.output):
                raise ValueError('Output directory must be created by launcher')
            self.path = os.path.join(self.output, 'turns.jsonl')
            if os.path.exists(self.path) or os.path.exists(self.path + '.gz'):
                raise ValueError('Refusing to append to another game recording')
            self.enabled = True
        except:
            self.fail('configuration')

    def install_before(self, manager):
        if self.enabled:
            # Before the base handler too: it otherwise queues human-only
            # introduction popups before the AI observer takes control.
            manager.EventHandlerMap['GameStart'].insert(0, self.prepare)

    def install_after(self, manager):
        if self.enabled:
            if self.mode == 'performance':
                # Wrap turn-system entry points, not every Python call.
                # No per-call file writes and no gameplay data collection.
                seen = set()
                # Shared RFC utility instances perform the expensive collapse work.
                # Wrap their class methods once; Python 2.4 binds self normally.
                import RFCUtils
                for name in ('pickFragmentation', 'killAndFragmentCiv', 'flipCity', 'cultureManager'):
                    method = getattr(RFCUtils.RFCUtils, name)
                    setattr(RFCUtils.RFCUtils, name, self.timed('RFCUtils.' + name, method))
                for handlers in manager.EventHandlerMap.values():
                    for handler in handlers:
                        owner = getattr(handler, 'im_self', None)
                        if owner is None or owner is self:
                            continue
                        for component in getattr(owner, '__dict__', {}).values():
                            if id(component) in seen:
                                continue
                            seen.add(id(component))
                            for name in ('checkTurn', 'checkPlayerTurn', 'checkImplosion', 'endTurn', 'onEndGameTurn'):
                                method = getattr(component, name, None)
                                if callable(method):
                                    label = component.__class__.__module__ + '.' + component.__class__.__name__ + '.' + name
                                    setattr(component, name, self.timed(label, method))
                for event, handlers in manager.EventHandlerMap.items():
                    for index in range(len(handlers)):
                        handler = handlers[index]
                        if getattr(handler, 'im_self', None) is not self:
                            label = event + ':' + getattr(handler, '__module__', '') + '.' + getattr(handler, '__name__', 'handler')
                            handlers[index] = self.timed(label, handler)
            manager.addEventHandler('GameStart', self.start)
            manager.addEventHandler('OnLoad', self.loaded_save)
            manager.addEventHandler('EndGameTurn', self.end_turn)

    def timed(self, label, function):
        def measured(*args, **kwargs):
            if not self.enabled or not self.started:
                return function(*args, **kwargs)
            frame = [time.clock(), 0.0]
            self.performance_stack.append(frame)
            try:
                return function(*args, **kwargs)
            finally:
                elapsed = time.clock() - frame[0]
                self.performance_stack.pop()
                if self.performance_stack:
                    self.performance_stack[-1][1] += elapsed
                data = self.performance.setdefault(label, {'calls': 0, 'inclusive_seconds': 0.0,
                                                         'exclusive_seconds': 0.0, 'max_seconds': 0.0})
                data['calls'] += 1
                data['inclusive_seconds'] += elapsed
                data['exclusive_seconds'] += max(0.0, elapsed - frame[1])
                data['max_seconds'] = max(data['max_seconds'], elapsed)
        return measured

    def status(self, name, data):
        handle = open(os.path.join(self.output, name + '.json'), 'wb')
        try:
            handle.write(json_text(data))
        finally:
            handle.close()

    def write(self, data):
        # Civ4 ships a reduced Python library without gzip. Append and close
        # each JSONL record here; the external launcher compresses afterward.
        # Serialize first so an encoding error cannot write a partial record.
        record = json_text(data) + '\n'
        handle = open(self.path, 'ab')
        try:
            handle.write(record)
        finally:
            handle.close()

    def fail(self, phase):
        error = traceback.format_exc()
        print('Awakened RFC observer disabled: ' + phase + '\n' + error)
        self.enabled = False
        self.restore_camera()
        if self.output and os.path.isdir(self.output):
            try:
                self.status('failed', {'phase': phase, 'traceback': error})
            except:
                pass
        # Preserve an AI run on a logging failure. The owning launcher ends
        # only its own process when it sees failed.json.

    def loaded_save(self, args):
        if self.enabled:
            try:
                if self.resume_turn is None or self.started:
                    raise ValueError('Loading a save requires a fresh checkpoint replay')
                from CvPythonExtensions import CyGlobalContext, CommerceTypes
                self.gc = CyGlobalContext()
                self.game = self.gc.getGame()
                self.research_commerce = CommerceTypes.COMMERCE_RESEARCH
                self.espionage_commerce = CommerceTypes.COMMERCE_ESPIONAGE
                game = self.game
                expected_start = {'3000bc': 0, '800bc': 174}[self.scenario]
                actual = (game.getStartTurn(), game.getGameTurn(), game.getActivePlayer(),
                          self.gc.getGameSpeedInfo(game.getGameSpeedType()).getType())
                if (game.isGameMultiPlayer() or game.isPitboss() or not self.autoplay or
                    actual[:2] != (expected_start, self.resume_turn) or actual[3] != 'GAMESPEED_XL' or
                    not 0 <= actual[2] < self.gc.getMAX_CIV_PLAYERS() or
                    self.gc.getPlayer(actual[2]).getCivilizationType() < 0 or
                    self.gc.getPlayer(26).getCivilizationType() != self.gc.getInfoTypeForString('CIVILIZATION_AMERICA')):
                    raise ValueError('Checkpoint mismatch (start, turn, slot, speed): %r' % (actual,))
                if actual[2] != 26:
                    game.setActivePlayer(26, False)
                    game.switchActivePlayer(actual[2], 26, False)
                self.map_script = self.gc.getMap().getMapScriptName()
                self.loaded_scenario = None
                self.start_time = time.clock()
                game.setObserverAutoPlay(True)
                if self.reveal_map:
                    game.setObserverRevealMap(True)
                self.start(args)
            except:
                self.fail('loaded_save')

    def prepare(self, args):
        if not self.enabled:
            return
        try:
            if self.resume_turn is not None:
                raise ValueError('Checkpoint replay launched a new game')
            # Stop launcher setup input immediately, before RFC initialization.
            self.status('game-starting', {'pid': os.getpid()})
            from CvPythonExtensions import CyGlobalContext, CommerceTypes
            self.gc = CyGlobalContext()
            self.game = self.gc.getGame()
            self.research_commerce = CommerceTypes.COMMERCE_RESEARCH
            self.espionage_commerce = CommerceTypes.COMMERCE_ESPIONAGE
            game = self.game
            if game.isGameMultiPlayer() or game.isPitboss():
                raise ValueError('Observer launcher currently supports single-player only')
            expected_turn, expected_player = {'3000bc': (0, 26), '800bc': (87, 26),
                                               '600ad': (181, 2)}[self.scenario]
            if self.xl:
                expected_turn *= 2
            if game.getStartYear() != -3000 or game.getGameTurn() != expected_turn:
                raise ValueError('Observer scenario start turn/year mismatch')
            if self.unattended:
                if self.scenario == '3000bc':
                    # Restore the early-scenario marker even if validation
                    # fails: RFC handlers still run after prepare returns.
                    self.gc.getPlayer(0).setPlayable(True)
                actual_player = game.getActivePlayer()
                setup_player = actual_player
                setup_slots = {'3000bc': (0, 2), '800bc': (0, 2, 5)}.get(self.scenario, ())
                if (self.scenario in ('3000bc', '800bc') and self.autoplay and
                        actual_player in setup_slots and expected_player == 26):
                    # The executable can retain an earlier slot despite the WB
                    # selector restriction, including Persia in the 800 BC start.
                    # Transfer control before RFC setup;
                    # neither operation creates/deletes cities or units.
                    if self.gc.getPlayer(26).getCivilizationType() != self.gc.getInfoTypeForString('CIVILIZATION_AMERICA'):
                        raise ValueError('Observer America slot mismatch')
                    # Change the viewpoint first, while America is still AI,
                    # then transfer the human slot without a hotseat prompt.
                    game.setActivePlayer(26, False)
                    game.switchActivePlayer(setup_player, 26, False)
                    actual_player = game.getActivePlayer()
                actual_speed = self.gc.getGameSpeedInfo(game.getGameSpeedType()).getType()
                actual_handicap = self.gc.getHandicapInfo(game.getHandicapType()).getType()
                actual_civ = 'NO_PLAYER'
                if actual_player >= 0:
                    actual_civ = self.gc.getCivilizationInfo(self.gc.getPlayer(actual_player).getCivilizationType()).getType()
                self.status('setup-settings', {'active_player': actual_player,
                            'setup_player': setup_player,
                            'civilization': actual_civ, 'speed': actual_speed,
                            'handicap': actual_handicap, 'expected_player': expected_player})
                expected_speed = 'GAMESPEED_NORMAL'
                if self.xl:
                    expected_speed = 'GAMESPEED_XL'
                if (actual_player != expected_player or
                        actual_speed != expected_speed or
                        actual_handicap != 'HANDICAP_PRINCE'):
                    raise ValueError('Automatic setup mismatch: player=%d (%s), expected=%d; speed=%s, expected=%s; handicap=%s, expected=HANDICAP_PRINCE' %
                                     (actual_player, actual_civ, expected_player, actual_speed, expected_speed, actual_handicap))
            # A WorldBuilder scenario need not appear in getMapScriptName():
            # that API names the map generator, not necessarily the loaded WB
            # file. Prefer the loader's cached filename when it is available.
            import CvWBInterface
            self.map_script = self.gc.getMap().getMapScriptName()
            self.loaded_scenario = getattr(CvWBInterface, 'lastFileRead', None)
            expected = {'3000bc': 'start 1 - 3000 bc', '800bc': 'start 2 - 800 bc',
                        '600ad': 'start 3 - 600 ad'}[self.scenario]
            if self.xl:
                expected = {'3000bc': 'start 1 xl - 3000bc', '800bc': 'start 2 xl - 800bc'}[self.scenario]
            expected += '.civbeyondswordwbsave'
            if self.loaded_scenario:
                filename = str(self.loaded_scenario).replace('\\', '/').split('/')[-1].lower()
                if filename != expected:
                    raise ValueError('Observer scenario mismatch; WB loader reports: ' + str(self.loaded_scenario))
            elif str(self.map_script).lower().endswith('.civbeyondswordwbsave'):
                filename = str(self.map_script).replace('\\', '/').split('/')[-1].lower()
                if filename != expected:
                    raise ValueError('Observer scenario mismatch; map reports: ' + str(self.map_script))
            # If neither API exposes a filename, the turn/year checks above
            # remain mandatory. The launcher itself selects and fingerprints
            # the exact 3000 BC scenario; record unavailable identity honestly.
            # Explicit experiment setup, separate from passive observation.
            # Happens before RFC GameStart setup; never draw from either RNG.
            if self.mode == 'performance':
                import ConfigParser
                early = ConfigParser.RawConfigParser()
                early.read(os.path.join(self.output, 'seed-initialized.ini'))
                if (early.getint('Seed', 'Value') != self.seed or
                        early.getint('Seed', 'ProcessId') != os.getpid() or
                        early.get('Seed', 'Stage') != 'CvGame.init'):
                    raise ValueError('Performance RNG seed was not applied during DLL initialization')
                self.initial_rng_state = {'map': game.getMapRand().getSeed(),
                                          'sync': game.getSorenRand().getSeed()}
            else:
                self.game.getSorenRand().init(self.seed)
                self.game.getMapRand().init(self.seed)
            if self.autoplay:
                self.game.setObserverAutoPlay(True)
                if self.reveal_map:
                    self.game.setObserverRevealMap(True)
            self.start_time = time.clock()
        except:
            self.fail('prepare')

    def start(self, args):
        if not self.enabled:
            return
        try:
            gc = self.gc
            game = self.game
            if self.mode == 'performance':
                native_path = os.environ.get('AWAKENED_RFC_PERFORMANCE_OUTPUT', '')
                if not native_path or not os.path.isfile(native_path):
                    raise ValueError('Native performance timings were not activated; rebuild/sync the observer DLL')
                self.started = True
                self.camera_pending = self.reveal_map and self.autoplay
                self.performance_boundary = time.clock()
                self.performance_start = self.performance_boundary
                scenario_label = self.scenario
                if self.xl:
                    scenario_label += '-xl'
                self.write({'kind': 'performance_metadata', 'mode': self.mode,
                            'scenario': scenario_label, 'start_turn': game.getGameTurn(),
                            'seed': self.seed, 'reveal_map': self.reveal_map, 'runtime_fingerprint': self.fingerprint,
                            'autosave_interval': self.autosave_interval,
                            'seed_applied_at': 'CvGame.init before scenario initialization; no GameStart reseed',
                            'rng_state_before_rfc_setup': self.initial_rng_state,
                            'timer': 'Windows Python time.clock wall seconds',
                            'native_timings': 'performance-native.csv'})
                self.status('started', {'run_id': self.run_id, 'pid': os.getpid(), 'mode': self.mode})
                return
            settings = {'speed': gc.getGameSpeedInfo(game.getGameSpeedType()).getType(),
                        'handicap': gc.getHandicapInfo(game.getHandicapType()).getType(),
                        'options': [gc.getGameOptionInfo(i).getType() for i in range(gc.getNumGameOptionInfos()) if game.isOption(i)]}
            infos = {}
            for category in ('Civic', 'Unit', 'Tech', 'Building', 'Religion', 'Specialist', 'Promotion', 'Era', 'Mission', 'Vote'):
                count = getattr(gc, 'getNum' + category + 'Infos')()
                getter = getattr(gc, 'get' + category + 'Info')
                infos[category.lower()] = [getter(i).getType() for i in range(count)]
            import CvPythonExtensions as extensions
            enum_names = {}
            for category, prefix in (('UnitAITypes', 'UNITAI_'), ('ActivityTypes', 'ACTIVITY_'),
                                     ('MissionAITypes', 'MISSIONAI_'), ('AreaAITypes', 'AREAAI_'),
                                     ('WarPlanTypes', 'WARPLAN_')):
                enum = getattr(extensions, category)
                enum_names[category] = dict([(str(int(getattr(enum, name))), name)
                                            for name in dir(enum) if name.startswith(prefix)])
            seed_stage = 'GameStart, before RFC setup (map and initial placement already loaded)'
            saved_rng = None
            if self.resume_turn is not None:
                seed_stage = 'Save load; retained checkpoint RNG state'
                saved_rng = {'map': game.getMapRand().getSeed(), 'sync': game.getSorenRand().getSeed()}
            self.write({'kind': 'metadata', 'schema': SCHEMA, 'run_id': self.run_id,
                        'mode': self.mode, 'autoplay': self.autoplay, 'seed': self.seed,
                        'reveal_map': self.reveal_map, 'army_enum_names': enum_names,
                        'army_recording_version': 2, 'apostolic_recording_version': 2,
                        'espionage_recording_version': 2,
                        'administration_recording_version': 2,
                        'administration_units': 'capacity/effort/upkeep amounts: hundredths; overload/production/upkeep percentages: basis points; stability: points; travel: hundredths of reference turns',
                        'intelligence_modes': ['technology', 'military', 'politics', 'economy', 'cooperation', 'none'],
                        'jihad_campaign_names': {'0': 'Khalid: Levant / Iraq',
                                                 '1': 'Amr: Egypt / North Africa',
                                                 '2': "Sa'd: Iraq / Persia"},
                        'seed_applied_at': seed_stage, 'resume_turn': self.resume_turn,
                        'resume_sha256': self.resume_hash, 'saved_rng': saved_rng,
                        'mod_version': self.version, 'runtime_fingerprint': self.fingerprint,
                        'scenario': self.loaded_scenario, 'map_script': self.map_script,
                        'xl': self.xl,
                        'scenario_identity_available': bool(self.loaded_scenario), 'settings': settings,
                        'record_interval': self.record_interval,
                        'autosave_interval': self.autosave_interval,
                        'infos': infos, 'boundary': 'EndGameTurn after RFC implosion processing, before next-turn trade recalculation'})
            if self.mode == 'diagnostics':
                plots = []
                world = gc.getMap()
                for i in range(world.numPlots()):
                    plot = world.plotByIndex(i)
                    plots.append([plot.getX(), plot.getY(), plot.getPlotType(), plot.getTerrainType(),
                                  plot.getFeatureType(), plot.getBonusType(-1), plot.getImprovementType(),
                                  plot.getRouteType(), plot.getOwner()])
                self.write({'kind': 'initial_map', 'plots': plots})
                self.map_previous = plots
            self.started = True
            self.camera_pending = self.reveal_map and self.autoplay
            self.observe_players(False)
            self.observe_administration(True)
            self.snapshot('initial')
            if self.naval_trace:
                self.observe_naval_campaigns()
            # A replay already has its initial checkpoint. Defer saving until
            # gameplay resumes so the executable can finish loading the file.
            if self.resume_turn is None:
                self.checkpoint('initial')
            self.status('started', {'run_id': self.run_id, 'pid': os.getpid(), 'mode': self.mode})
        except:
            self.fail('start')

    def cities(self, player):
        city, iterator = player.firstCity(False)
        while city and not city.isNone():
            yield city
            city, iterator = player.nextCity(iterator, False)

    def setup_camera(self, args):
        # Called by the main interface refresh; the engine's optional Update
        # event is disabled by the stock Python callback defines.
        if self.camera_original is not None and (not self.enabled or
                not self.game.isObserverAutoPlay()):
            self.restore_camera()
        if not self.enabled or not self.started or not self.camera_pending:
            return
        if not self.reveal_map or not self.game.isObserverAutoPlay():
            self.camera_pending = False
            return
        self.camera_elapsed += 0.25
        if self.camera_elapsed < 1.0:
            return
        self.camera_pending = False
        try:
            from CvPythonExtensions import CyCamera
            import math
            camera = CyCamera()
            names = ('FIELD_OF_VIEW', 'CAMERA_UPPER_PITCH', 'CAMERA_LOWER_PITCH')
            defines = dict([(name, self.gc.getDefineFLOAT(name)) for name in names])
            self.camera_original = (defines, camera.GetZoom(),
                                    camera.GetBasePitch(), camera.GetBaseTurn())
            # Doubling tan(FOV/2) gives the framing of twice the distance.
            # Keep the default physical zoom so distance-based detail culling
            # and globe-view transitions do not hide units/cities/features.
            field_of_view = math.degrees(2.0 * math.atan(
                2.0 * math.tan(math.radians(defines['FIELD_OF_VIEW']) / 2.0)))
            self.gc.setDefineFLOAT('FIELD_OF_VIEW', field_of_view)
            self.gc.setDefineFLOAT('CAMERA_UPPER_PITCH', -90.0)
            self.gc.setDefineFLOAT('CAMERA_LOWER_PITCH', -90.0)
            camera.ResetZoom()
            camera.SetBaseTurn(0.0)
            # Base pitch is an offset from the zoom-dependent pitch, which
            # the limits above already fix at -90 degrees. Keep it neutral
            # to avoid tilting past overhead and inverting the map.
            camera.SetBasePitch(0.0)
            self.status('camera', {'view': 'overhead', 'distance_equivalent': 2.0,
                                   'field_of_view': field_of_view,
                                   'reported_zoom': camera.GetZoom()})
        except:
            # A presentation failure must not discard a valid recording.
            self.events.append({'event': 'observer_camera_error', 'traceback': traceback.format_exc()})
            self.restore_camera()

    def restore_camera(self):
        if self.camera_original is None:
            return
        try:
            from CvPythonExtensions import CyCamera
            defines, zoom, pitch, turn = self.camera_original
            for name, value in defines.items():
                self.gc.setDefineFLOAT(name, value)
            camera = CyCamera()
            camera.SetZoom(zoom)
            camera.SetBasePitch(pitch)
            camera.SetBaseTurn(turn)
            self.camera_original = None
        except:
            self.events.append({'event': 'observer_camera_restore_error',
                                'traceback': traceback.format_exc()})

    def units(self, player):
        unit, iterator = player.firstUnit(False)
        while unit and not unit.isNone():
            yield unit
            unit, iterator = player.nextUnit(iterator, False)

    def observe_players(self, count_exposure):
        # Cheap per-turn tracking preserves exact civic/spawn/era dates even
        # when expensive city/unit snapshots are only written every 25 turns.
        import Consts
        gc = self.gc
        turn = self.game.getGameTurn()
        year = self.game.getGameTurnYear()
        for i in range(gc.getMAX_PLAYERS()):
            player = gc.getPlayer(i)
            if player.getCivilizationType() < 0:
                continue
            state = {'alive': player.isAlive(), 'cities': player.getNumCities(), 'state_religion': player.getStateReligion(),
                     'civics': [player.getCivics(c) for c in range(gc.getNumCivicOptionInfos())],
                     'era': player.getCurrentEra()}
            old = self.previous.get(i)
            if old:
                for field in ('alive', 'civics', 'state_religion', 'era'):
                    if old[field] != state[field]:
                        self.events.append({'event': field + '_changed', 'player': i, 'turn': turn, 'year': year,
                                            'before': old[field], 'after': state[field], 'civics': state['civics']})
            if state['alive'] and player.getNumCities() and i not in self.births:
                self.births[i] = turn
                self.events.append({'event': 'first_established', 'player': i, 'turn': turn, 'year': year,
                                    'civics': state['civics']})
            if i < Consts.iNumPlayers and i in self.births:
                age = turn - self.births[i]
                marker = (i, age)
                if age in (0, 10, 25, 50) and marker not in self.checkpoints_seen:
                    self.checkpoints_seen.add(marker)
                    team = gc.getTeam(player.getTeam())
                    self.events.append({'event': 'establishment_checkpoint', 'player': i,
                                        'civilization': gc.getCivilizationInfo(player.getCivilizationType()).getType(),
                                        'age': age, 'turn': turn, 'year': year, 'era': state['era'],
                                        'alive': state['alive'], 'cities': player.getNumCities(),
                                        'population': player.getTotalPopulation(), 'power': player.getPower(),
                                        'techs': sum([1 for t in range(gc.getNumTechInfos()) if team.isHasTech(t)])})
                if count_exposure and state['alive'] and player.getNumCities():
                    for civic in state['civics']:
                        key = str(civic)
                        self.civic_exposure[key] = self.civic_exposure.get(key, 0) + 1
            self.previous[i] = state

    def administration_city(self, city, script):
        player = self.gc.getPlayer(city.getOwner())
        travel = player.getAdministrationValue(7, city.getID())
        local = player.getAdministrationValue(9, city.getID())
        effort = player.getAdministrationValue(8, city.getID())
        before = max(0, city.getBaseYieldRate(1) * city.getBaseYieldRateModifier(1, 0) // 100)
        key = (city.getOwner(), city.getID(), city.getGameTurnFounded())
        return {'city': city.getID(), 'founded': city.getGameTurnFounded(), 'population': city.getPopulation(),
                'travel_time100': travel, 'capital_travel_time100': player.getAdministrationValue(13, city.getID()),
                'connected': bool(player.getAdministrationValue(14, city.getID())),
                'residence_city': player.getAdministrationValue(15, city.getID()),
                'residence_cost100': player.getAdministrationValue(16, city.getID()), 'effort100': effort,
                'local_modifier_percent': local, 'building_modifier_percent': city.getMaintenanceModifier(),
                'religion_modifier_percent': local - city.getMaintenanceModifier(),
                'isolation_turns': script.get('administrationIsolation', {}).get(key, (-1, 0))[1],
                'government_center': city.isGovernmentCenter(),
                'upkeep_base100': effort // 2, 'upkeep100': city.getMaintenanceTimes100(),
                'production_before_penalty': before, 'production': city.getYieldRate(1),
                'production_yield_lost': before - city.getYieldRate(1)}

    def administration_player(self, player, cities, script):
        capacity = player.getAdministrationValue(0, -1)
        effort = player.getAdministrationValue(1, -1)
        overload = player.getAdministrationValue(2, -1)
        baseline = script.get('lStability', [])
        stability_base = None
        stability_effective = None
        if player.getID() < len(baseline):
            stability_base = baseline[player.getID()]
            import RFCUtils
            stability_effective = stability_base + RFCUtils.RFCUtils().getStabilityModifier(player.getID())
        return {'capacity100': capacity, 'effort100': effort,
                'raw_overload100': max(0, effort * 10000 // max(1, capacity) - 10000),
                'overload100': overload, 'suspended': bool(player.getAdministrationValue(10, -1)),
                'stability_penalty': player.getAdministrationValue(3, -1),
                'production_penalty100': player.getAdministrationValue(4, -1),
                'upkeep_surcharge100': player.getAdministrationValue(5, -1),
                'upkeep_base100': sum([c['upkeep_base100'] for c in cities]),
                'upkeep100': sum([c['upkeep100'] for c in cities]),
                'upkeep_gold': player.getTotalMaintenance(),
                'residence_upkeep100': sum([c['residence_cost100'] for c in cities]),
                'production_yield_lost': sum([c['production_yield_lost'] for c in cities]),
                'isolated_cities': sum([not c['connected'] for c in cities]),
                'growth_limited_cities': sum([c['population'] >= 3 and not player.isHuman() and
                    not player.getAdministrationValue(10, -1) and effort + c['effort100'] // max(1, c['population']) > capacity for c in cities]),
                'stability_baseline': stability_base, 'stability_effective': stability_effective,
                'city_details': cities}

    def observe_administration(self, initial=False):
        import cPickle
        import Consts
        script = cPickle.loads(self.game.getScriptData())
        players, checks = [], []
        turn, year = self.game.getGameTurn(), self.game.getGameTurnYear()
        for owner in range(Consts.iNumMajorPlayers):
            player = self.gc.getPlayer(owner)
            if not player.isAlive() or not player.getNumCities():
                continue
            cities = [self.administration_city(city, script) for city in self.cities(player)]
            data = self.administration_player(player, cities, script)
            data.update({'id': owner, 'civilization': self.gc.getCivilizationInfo(player.getCivilizationType()).getType(),
                         'era': player.getCurrentEra(), 'population': player.getTotalPopulation(),
                         'cities': len(cities), 'gold_rate': player.calculateGoldRate(),
                         'research_rate': player.getCommerceRate(self.research_commerce),
                         'civics': [player.getCivics(c) for c in range(self.gc.getNumCivicOptionInfos())]})
            expected = data['raw_overload100']
            if data['suspended'] or player.isMinorCiv() or player.isBarbarian():
                expected = 0
            rules = [('administration_effort_sum', data['effort100'], sum([c['effort100'] for c in cities])),
                     ('administration_overload', data['overload100'], expected),
                     ('administration_stability', data['stability_penalty'], -(expected // 250)),
                     ('administration_production_penalty', data['production_penalty100'], min(10000, expected // 5)),
                     ('administration_upkeep_surcharge', data['upkeep_surcharge100'], 2 * expected),
                     ('administration_upkeep_total', data['upkeep_gold'], data['upkeep100'] // 100)]
            for rule, actual, target in rules:
                if actual != target:
                    checks.append({'severity': 'error', 'rule': rule, 'player': owner, 'actual': actual, 'expected': target})
            anarchy = player.isAnarchy()
            for city in cities:
                expected_upkeep = 0
                if not anarchy:
                    expected_upkeep = city['effort100'] * (10000 + 2 * expected) // 20000 + city['residence_cost100']
                rules = [('administration_city_effort', city['effort100'], ((city['population'] * (10000 + 5 * city['travel_time100']) * max(0, 100 + city['local_modifier_percent']) + 99999) // 100000) * 10),
                         ('administration_city_upkeep', city['upkeep100'], expected_upkeep),
                         ('administration_city_production', city['production'], city['production_before_penalty'] * max(0, 10000 - expected // 5) // 10000)]
                for rule, actual, target in rules:
                    if actual != target:
                        checks.append({'severity': 'error', 'rule': rule, 'player': owner, 'city': city['city'], 'actual': actual, 'expected': target})
            state = {'capacity100': data['capacity100'], 'overloaded': data['raw_overload100'] > 0, 'suspended': data['suspended']}
            before = self.administration_previous.get(owner)
            if before is not None and before != state:
                record_mechanic('administration_state_changed', owner, {'before': before, 'after': state})
            self.administration_previous[owner] = state
            players.append(data)
        phase = 'turn'
        if initial:
            phase = 'initial'
        self.write({'kind': 'administration', 'phase': phase,
                    'turn': turn, 'year': year, 'elapsed_turns': self.turns, 'players': players, 'checks': checks})
        self.error_count += len(checks)

    def city_data(self, city, diagnostic, script):
        data = {'id': city.getID(), 'name': city.getName(), 'x': city.getX(), 'y': city.getY(),
                'population': city.getPopulation(), 'food': city.getFood(),
                'famine_turns': city.getFamineTurns(), 'famine_unhappiness': city.getFamineUnhappiness(),
                'food_consumption': city.foodConsumption(False, 0), 'growth_threshold': city.growthThreshold(),
                'disorder': city.isDisorder(), 'anarchy': self.gc.getPlayer(city.getOwner()).isAnarchy(),
                'occupation': city.getOccupationTimer(), 'food_production': city.isFoodProduction(),
                'food_surplus': city.foodDifference(False), 'local_food': city.getLocalFoodYield(),
                'food_imports': city.getFoodTradeImports(), 'food_exports': city.getFoodTradeExports(),
                'production': city.getYieldRate(1), 'commerce': city.getYieldRate(2),
                'happiness': city.happyLevel() - city.unhappyLevel(0),
                'health': city.goodHealth() - city.badHealth(False)}
        infrastructure = getattr(self, 'urban_infrastructure_buildings', None)
        if infrastructure is None:
            infrastructure = [self.gc.getInfoTypeForString('BUILDING_URBAN_INFRASTRUCTURE_%d' % tier)
                              for tier in range(1, 8)]
            self.urban_infrastructure_buildings = infrastructure
        tier = max([0] + [i + 1 for i in range(len(infrastructure))
                          if infrastructure[i] >= 0 and city.getNumRealBuilding(infrastructure[i]) > 0])
        data['infrastructure_tier'] = tier
        data['crowding_food'] = 2 * max(0, data['population'] - 3 * (tier + 1))
        data['administration'] = self.administration_city(city, script)
        if diagnostic:
            player = self.gc.getPlayer(city.getOwner())
            data['administration']['purge_happiness_change_expected'] = player.getAdministrationValue(11, city.getID())
            data['administration']['purge_ai_value'] = player.getAdministrationValue(12, city.getID())
        slave = self.gc.getInfoTypeForString('SPECIALIST_SLAVE')
        if slave >= 0:
            data['slaves'] = city.getSpecialistCount(slave) + city.getFreeSpecialistCount(slave)
            data['assigned_slaves'] = city.getSpecialistCount(slave)
            data['free_slaves'] = city.getFreeSpecialistCount(slave)
        if diagnostic:
            import Slavery
            data.update({'growth_threshold': city.growthThreshold(), 'food_export_cap': city.getFoodExportLimit(),
                         'production_stored': city.getProduction(), 'production_unit': city.getProductionUnit(),
                         'production_building': city.getProductionBuilding(),
                         'production_project': city.getProductionProject(), 'production_process': city.getProductionProcess(),
                         'occupation': city.getOccupationTimer(), 'slave_revolt_chance': Slavery.slavery.revoltChance(city, city.getOwner()),
                         'specialists': [city.getSpecialistCount(i) for i in range(self.gc.getNumSpecialistInfos())],
                         'free_specialists': [city.getFreeSpecialistCount(i) for i in range(self.gc.getNumSpecialistInfos())],
                         'buildings': [city.getNumRealBuilding(i) for i in range(self.gc.getNumBuildingInfos())],
                         'religions': [i for i in range(self.gc.getNumReligionInfos()) if city.isHasReligion(i)],
                         'city_culture_times100': [city.getCultureTimes100(i) for i in range(self.gc.getMAX_PLAYERS())],
                         'tile_culture': [city.plot().getCulture(i) for i in range(self.gc.getMAX_PLAYERS())]})
            routes = []
            for i in range(city.getTradeRoutes()):
                partner = city.getTradeCity(i)
                if partner and not partner.isNone():
                    routes.append({'owner': partner.getOwner(), 'city': partner.getID(),
                                   'profit': city.calculateTradeProfit(partner),
                                   'efficiency': city.getTradeInfrastructureEfficiency(partner),
                                   'food_net': city.getFoodTradeWith(partner)})
            data['routes'] = routes
        return data

    def snapshot(self, kind):
        gc = self.gc
        turn = self.game.getGameTurn()
        diagnostic = self.mode == 'diagnostics'
        import cPickle
        import Consts
        # Read RFC state once instead of repeatedly unpickling per player.
        script = cPickle.loads(self.game.getScriptData())
        stability = script.get('lStability', [])
        players = []
        checks = []
        imported, exported = 0, 0
        for i in range(gc.getMAX_PLAYERS()):
            player = gc.getPlayer(i)
            if player.getCivilizationType() < 0:
                continue
            team = gc.getTeam(player.getTeam())
            cities = [self.city_data(city, diagnostic, script) for city in self.cities(player)]
            military = 0
            army = {}
            units = []
            for unit in self.units(player):
                unit_type = unit.getUnitType()
                key = gc.getUnitInfo(unit_type).getType()
                army[key] = army.get(key, 0) + 1
                if unit.baseCombatStr() > 0:
                    military += 1
                if diagnostic:
                    units.append({'id': unit.getID(), 'type': unit_type, 'x': unit.getX(), 'y': unit.getY(),
                                  'damage': unit.getDamage(), 'xp': unit.getExperience(),
                                  'promotions': [p for p in range(gc.getNumPromotionInfos()) if unit.isHasPromotion(p)]})
            civics = [player.getCivics(c) for c in range(gc.getNumCivicOptionInfos())]
            player_stability = None
            if i < len(stability):
                player_stability = stability[i]
            data = {'id': i, 'civilization': gc.getCivilizationInfo(player.getCivilizationType()).getType(),
                    'major': i < Consts.iNumPlayers,
                    'name': player.getCivilizationDescription(0), 'team': player.getTeam(),
                    'handicap': gc.getHandicapInfo(player.getHandicapType()).getType(),
                    'alive': player.isAlive(), 'minor': player.isMinorCiv(), 'barbarian': player.isBarbarian(),
                    'cities': len(cities), 'population': player.getTotalPopulation(), 'land': player.getTotalLand(),
                    'gold': player.getGold(), 'gold_rate': player.calculateGoldRate(),
                    'research_rate': player.getCommerceRate(self.research_commerce), 'researching': player.getCurrentResearch(),
                    'era': player.getCurrentEra(), 'known_techs': sum([1 for t in range(gc.getNumTechInfos()) if team.isHasTech(t)]),
                    'civics': civics, 'state_religion': player.getStateReligion(),
                    'power': player.getPower(), 'military_units': military, 'army': army,
                    'stability': player_stability,
                    'starvation_losses': player.getStarvationLosses(),
                    'population_loss_stability': (script['lPopulationLossPenalty'] + [0] * gc.getMAX_PLAYERS())[i],
                    'food_imports': sum([c['food_imports'] for c in cities]),
                    'food_exports': sum([c['food_exports'] for c in cities]),
                    'slaves': sum([c.get('slaves', 0) for c in cities])}
            data['city_details'] = cities
            data['administration'] = self.administration_player(player, [c['administration'] for c in cities], script)
            data['stability_baseline'] = player_stability
            data['stability'] = data['administration']['stability_effective']
            imported += data['food_imports']
            exported += data['food_exports']
            if i in self.births:
                data['turns_since_established'] = turn - self.births[i]
            if diagnostic:
                data['unit_details'] = units
                data['techs'] = [t for t in range(gc.getNumTechInfos()) if team.isHasTech(t)]
                for city in cities:
                    if city['food_exports'] > city['food_export_cap']:
                        checks.append({'severity': 'error', 'rule': 'food_export_cap', 'player': i, 'city': city['id']})
                    for route in city['routes']:
                        if route['efficiency'] <= 0:
                            checks.append({'severity': 'investigate', 'rule': 'zero_efficiency_route_at_boundary',
                                           'player': i, 'city': city['id'], 'route': route})
            players.append(data)
        if diagnostic and imported != exported:
            checks.append({'severity': 'error', 'rule': 'global_food_conservation', 'imports': imported, 'exports': exported})
        checks.extend([dict(event) for event in self.events if event.get('event') == 'apostolic_violation'])
        record = {'kind': kind, 'turn': turn, 'year': self.game.getGameTurnYear(), 'players': players,
                  'elapsed_turns': self.turns, 'span_turns': self.turns - self.last_snapshot,
                  'civic_player_turns': self.civic_exposure,
                  'events': self.events, 'checks': checks,
                  'wars': [[a,b] for a in range(gc.getMAX_TEAMS()) for b in range(a+1,gc.getMAX_TEAMS())
                           if gc.getTeam(a).isAtWar(b)]}
        if diagnostic:
            world = gc.getMap()
            changed = []
            for i in range(world.numPlots()):
                p = world.plotByIndex(i)
                row = [p.getX(), p.getY(), p.getPlotType(), p.getTerrainType(), p.getFeatureType(),
                       p.getBonusType(-1), p.getImprovementType(), p.getRouteType(), p.getOwner()]
                if row != self.map_previous[i]:
                    changed.append([i, row])
                    self.map_previous[i] = row
            record['map_changes'] = changed
            record['rng_seed'] = self.game.getSorenRand().getSeed()
        self.write(record)
        self.error_count += len([c for c in checks if c['severity'] == 'error'])
        self.last_snapshot = self.turns
        self.civic_exposure = {}
        self.events = []

    def observe_naval_campaigns(self):
        from CvPythonExtensions import DomainTypes, UnitAITypes
        import Consts
        civilizations = []
        for owner in (Consts.iRome, Consts.iCarthage):
            player = self.gc.getPlayer(owner)
            team = self.gc.getTeam(player.getTeam())
            units = []
            war_plans = None
            for unit in self.units(player):
                role = unit.getUnitAIType()
                if (unit.getDomainType() != DomainTypes.DOMAIN_SEA and
                    role not in (UnitAITypes.UNITAI_SETTLE, UnitAITypes.UNITAI_ATTACK, UnitAITypes.UNITAI_ATTACK_CITY) and
                    not unit.isCargo()):
                    continue
                group = unit.getGroup()
                transport = None
                if unit.isCargo():
                    transport = unit.getTransportUnit().getID()
                queue = [(group.getMissionType(i), group.getMissionData1(i), group.getMissionData2(i))
                         for i in range(group.getLengthMissionQueue())]
                native = unit.getObserverArmyState()
                if war_plans is None and 'war_plans' in native:
                    war_plans = native['war_plans']
                decision = None
                if native.get('decision_fresh'):
                    decision = native.get('last_decision')
                units.append({'id': unit.getID(), 'type': unit.getUnitType(), 'role': role,
                              'x': unit.getX(), 'y': unit.getY(), 'capacity': unit.cargoSpace(),
                              'cargo': unit.getCargo(), 'transport': transport, 'group': group.getID(),
                              'plot_owner': unit.plot().getOwner(),
                              'area_ai': unit.area().getAreaAIType(team.getID()),
                              'decision': decision,
                              'target_result': native.get('city_target_result'),
                              'destination': native.get('mission_target'), 'mission_ai': native.get('mission_ai'),
                              'activity': group.getActivityType(), 'queue': queue, 'damage': unit.getDamage()})
            state = {'player': owner, 'units': units, 'war_plans': war_plans,
                     'wars': [i for i in range(self.gc.getMAX_TEAMS()) if team.isAtWar(i)],
                     'financial_trouble': player.isAlive() and player.AI_isFinancialTrouble()}
            if owner == Consts.iRome:
                state['imperium_romanum'] = player.isRomanGoldenAge()
                state['city_orders'] = [(city.getX(), city.getY(), city.getProductionUnit(),
                                         city.getProductionUnitAI(), city.getProduction(), city.getYieldRate(1))
                                        for city in self.cities(player)]
                state['administration_techs'] = [name for name in ('WRITING', 'CODE_OF_LAWS', 'CIVIL_SERVICE')
                                                 if team.isHasTech(self.gc.getInfoTypeForString('TECH_' + name))]
            if owner == Consts.iCarthage and player.isAlive():
                sites = []
                world = self.gc.getMap()
                for west, east, south, north in ((81, 88, 65, 68), (93, 95, 67, 69), (96, 98, 65, 66)):
                    for x in range(west, east + 1):
                        for y in range(south, north + 1):
                            plot = world.plot(x, y)
                            if plot.isCoastalLand() and plot.isRevealed(team.getID(), False):
                                sites.append((x, y, plot.getOwner(), player.canFound(x, y), plot.getFoundValue(owner)))
                state['punic_sites'] = sites
            civilizations.append(state)
        self.write({'kind': 'naval_campaigns', 'turn': self.game.getGameTurn(),
                    'year': self.game.getGameTurnYear(), 'players': civilizations})

    def observe_arabian_army(self):
        # Every boundary; observation reads state without evaluating AI or RNG.
        if not self.autoplay or self.mode == 'performance':
            return
        import Consts
        positions = {}
        for iPlayer in range(self.gc.getMAX_PLAYERS()):
            player = self.gc.getPlayer(iPlayer)
            if not player.isAlive() or player.getNumCities() == 0:
                continue
            if iPlayer != Consts.iArabia and not player.isArabianJihadActive():
                continue
            units = []
            for unit in self.units(player):
                if unit.baseCombatStr() <= 0:
                    continue
                state = unit.getObserverArmyState()
                position = (unit.getX(), unit.getY())
                key = (iPlayer, unit.getID())
                previous = self.jihad_positions.get(key)
                unchanged = 0
                if previous and previous[0] == position:
                    unchanged = previous[1] + 1
                positions[key] = (position, unchanged)
                state.update({'id': unit.getID(), 'created_turn': unit.getGameTurnCreated(),
                              'type': self.gc.getUnitInfo(unit.getUnitType()).getType(),
                              'ai': int(unit.getUnitAIType()), 'x': position[0], 'y': position[1],
                              'damage': unit.getDamage(), 'moves_left': unit.movesLeft(),
                              'cargo': unit.isCargo(), 'plot_owner': unit.plot().getOwner(),
                              'unchanged_position_turns': unchanged})
                units.append(state)
            # Retain the existing event name for recording-reader compatibility.
            self.events.append({'event': 'arabian_army_state', 'player': iPlayer,
                                'turn': self.game.getGameTurn(), 'year': self.game.getGameTurnYear(),
                                'units': units})
        self.jihad_positions = positions

    def observe_espionage(self):
        """Read-only per-turn state, independent of the general snapshot interval."""
        import Consts
        gc = self.gc
        turn = self.game.getGameTurn()
        players = []
        for i in range(Consts.iNumPlayers):
            player = gc.getPlayer(i)
            gold_received = player.getIntelligenceData(-1, 66)
            gold_lost = player.getIntelligenceData(-1, 67)
            if not player.isAlive() and not gold_received and not gold_lost:
                continue
            operating = player.isAlive() and player.getNumCities() > 0 and not player.isMinorCiv()
            if not operating and not gold_received and not gold_lost:
                continue
            forces = []
            assigned = set()
            if operating:
                for f in range(player.getIntelligenceData(-1, 300)):
                    targets = [player.getIntelligenceData(f, 320 + slot) for slot in range(3)]
                    targets = [target for target in targets if target >= 0]
                    assigned.update(targets)
                    forces.append({'id': f, 'mode': player.getIntelligenceData(f, 310),
                                   'pending_mode': player.getIntelligenceData(f, 311),
                                   'targets': targets, 'review_in': player.getIntelligenceData(f, 312),
                                   'funding_bp': player.getIntelligenceData(f, 313),
                                   'target_effort_percent': player.getIntelligenceData(f, 314),
                                   'buildup_bp': [player.getIntelligenceData(f, 330 + mode) for mode in range(6)]})
            targets = []
            team = gc.getTeam(player.getTeam())
            fields = [('access_percent', 2), ('trade_routes', 3), ('embassy', 4),
                      ('full_output_effective_rate', 5), ('defense', 9), ('resistance_percent', 13),
                      ('resentment_penalty', 8), ('research_contribution', 14),
                      ('technology_stock', 57), ('technology_influence_bp', 58),
                      ('combat_bonus_bp', 6), ('infiltration_chance_bp', 7),
                      ('troop_coverage_bp', 30), ('military_stock', 31),
                      ('dynastic_stage', 33), ('dynastic_stock', 34), ('dynastic_chance_bp', 35),
                      ('dynastic_eligible', 36), ('dynastic_relations', 37), ('dynastic_union_eligible', 39),
                      ('political_stock', 46), ('political_influence_bp', 47),
                      ('civic_chance_bp', 48), ('client_chance_bp', 49),
                      ('political_relations', 50), ('culture_budget_hundredths', 51),
                      ('economic_stock', 52), ('economic_influence_bp', 53),
                      ('gold_request_hundredths', 54), ('food_share_bp', 55), ('art_chance_bp', 56),
                      ('cooperation_agreement', 62), ('cooperation_influence_bp', 63),
                      ('cooperation_contribution', 64), ('cooperation_stock', 65)]
            for target in sorted(assigned):
                rival = gc.getPlayer(target)
                data = {'player': target, 'civilization': gc.getCivilizationInfo(rival.getCivilizationType()).getType(),
                        'team': rival.getTeam(), 'at_war': team.isAtWar(rival.getTeam()),
                        'attitude': player.AI_getAttitude(target), 'reverse_attitude': rival.AI_getAttitude(i),
                        'human': rival.isHuman(), 'base_output': rival.getCommerceRate(self.espionage_commerce),
                        'research_output': rival.getCommerceRate(self.research_commerce),
                        'population': rival.getTotalPopulation(), 'military_units': rival.getNumMilitaryUnits(),
                        'stability_penalty': rival.getIntelligenceData(-1, 20)}
                for name, field in fields:
                    data[name] = player.getIntelligenceData(target, field)
                data['discovery_chance_bp'] = [player.getIntelligenceData(target, 200 + mode) for mode in range(6)]
                targets.append(data)
            project = player.getIntelligenceData(-1, 21)
            progress = 0
            cost = 0
            stolen = 0
            if project >= 0:
                progress = team.getResearchProgress(project)
                cost = team.getResearchCost(project)
            if operating:
                stolen = player.getIntelligenceData(-1, 23)
            players.append({'id': i, 'civilization': gc.getCivilizationInfo(player.getCivilizationType()).getType(),
                            'alive': player.isAlive(), 'operating': operating, 'human': player.isHuman(), 'era': player.getCurrentEra(),
                            'base_output': player.getCommerceRate(self.espionage_commerce),
                            'effective_output': player.getIntelligenceData(-1, 59),
                            'slider_percent': player.getCommercePercent(self.espionage_commerce),
                            'cooperation_bonus': player.getIntelligenceData(-1, 60),
                            'cooperation_stability': player.getIntelligenceData(-1, 61),
                            'stability_penalty': player.getIntelligenceData(-1, 20),
                            'research_project': project,
                            'research_progress': progress,
                            'research_cost': cost,
                            'current_research_rate': player.getIntelligenceData(-1, 22),
                            'research_stolen': stolen,
                            'gold_transfer_turn': turn - 1, 'gold_received': gold_received, 'gold_lost': gold_lost,
                            'dynastic': player.getIntelligenceData(-1, 32), 'forces': forces, 'targets': targets})
        self.write({'kind': 'espionage', 'version': 2, 'turn': turn,
                    'year': self.game.getGameTurnYear(), 'elapsed_turns': self.turns, 'players': players})

    def end_turn(self, args):
        if not self.enabled or not self.started:
            return
        try:
            self.turns += 1
            if self.autosave_interval > 0 and self.turns % self.autosave_interval == 0:
                self.save_game('autosave')
            if self.mode == 'performance':
                now = time.clock()
                self.performance_recent_turns.append(now - self.performance_boundary)
                if len(self.performance_recent_turns) > 10:
                    del self.performance_recent_turns[0]
                self.write({'kind': 'performance', 'turn': self.game.getGameTurn(),
                            'elapsed_turns': self.turns,
                            'boundary_seconds': now - self.performance_boundary,
                            'calculations': self.performance})
                self.performance = {}
                self.performance_boundary = time.clock()
                self.status('heartbeat', {'turns_recorded': self.turns, 'turn': self.game.getGameTurn()})
                if self.turns >= self.limit:
                    self.restore_camera()
                    self.game.setObserverAutoPlay(False)
                    self.status('complete', {'turns': self.turns, 'errors': self.error_count,
                                            'elapsed_seconds': time.clock() - self.start_time})
                    self.enabled = False
                return
            self.observe_players(True)
            self.observe_administration()
            self.observe_espionage()
            self.observe_arabian_army()
            if self.turns % self.record_interval == 0 or self.turns >= self.limit:
                self.snapshot('turn')
                if self.naval_trace:
                    self.observe_naval_campaigns()
            if self.checkpoint_interval > 0 and self.turns % self.checkpoint_interval == 0:
                self.checkpoint('periodic')
            self.status('heartbeat', {'turns_recorded': self.turns, 'turn': self.game.getGameTurn()})
            if self.turns >= self.limit:
                self.checkpoint('final')
                self.restore_camera()
                self.status('complete', {'turns': self.turns, 'errors': self.error_count,
                                        'elapsed_seconds': time.clock() - self.start_time})
                self.enabled = False
                if self.autoplay:
                    self.game.setObserverAutoPlay(False)
        except:
            self.fail('end_turn')

    def checkpoint(self, label):
        if self.mode == 'performance' or self.checkpoint_interval <= 0:
            return
        self.save_game(label)

    def save_game(self, label):
        folder = os.path.join(self.output, 'saves')
        if not os.path.isdir(folder):
            os.makedirs(folder)
        path = os.path.join(folder, '%s-%04d.CivBeyondSwordSave' % (label, self.game.getGameTurn()))
        self.game.saveObserverCheckpoint(path)

    def exception(self, event):
        if not self.enabled:
            return
        try:
            self.write({'kind': 'python_exception', 'event': event, 'turn': self.game.getGameTurn(),
                        'traceback': traceback.format_exc()})
            self.error_count += 1
        except:
            self.fail('exception_recording')

    def event(self, event, args):
        if not self.enabled or not self.started:
            return
        if self.mode == 'performance':
            return
        try:
            item = {'event': event, 'turn': self.game.getGameTurn(), 'year': self.game.getGameTurnYear()}
            if event in ('cityBuilt', 'cityRazed', 'cityAcquired'):
                city = args[0]
                if event == 'cityAcquired':
                    city = args[2]
                if city.isNone():
                    return
                item.update({'name': city.getName(), 'owner': city.getOwner(), 'x': city.getX(), 'y': city.getY()})
                if event == 'cityAcquired':
                    item.update({'old_owner': args[0], 'new_owner': args[1], 'conquest': bool(args[3])})
                elif event == 'cityRazed':
                    # The city still belongs to its victim for direct bear
                    # destruction; the event's second argument is the razer.
                    item['razer'] = args[1]
                for role in ('owner', 'old_owner', 'new_owner', 'razer'):
                    if role in item:
                        iPlayer = item[role]
                        civilization = None
                        if 0 <= iPlayer < self.gc.getMAX_PLAYERS():
                            iCivilization = self.gc.getPlayer(iPlayer).getCivilizationType()
                            if iCivilization >= 0:
                                civilization = self.gc.getCivilizationInfo(iCivilization).getType()
                        item[role + '_civilization'] = civilization
            elif event == 'religionSpread':
                item.update({'religion': args[0], 'player': args[1], 'city': args[2].getID(),
                             'x': args[2].getX(), 'y': args[2].getY()})
            elif event in ('techAcquired', 'changeWar', 'religionFounded', 'victory', 'setPlayerAlive'):
                item['args'] = list(args)
            elif event == 'unitBuilt' and self.naval_trace:
                import Consts
                city, unit = args[:2]
                if unit.getOwner() != Consts.iRome:
                    return
                item.update({'owner': unit.getOwner(), 'type': unit.getUnitType(),
                             'role': unit.getUnitAIType(), 'settler': unit.isFound(),
                             'x': city.getX(), 'y': city.getY()})
            elif event == 'combatResult':
                if self.naval_trace:
                    import Consts
                    from CvPythonExtensions import DomainTypes
                    fleet = [unit for unit in args[:2] if unit.getOwner() in (Consts.iRome, Consts.iCarthage)
                             and unit.getDomainType() == DomainTypes.DOMAIN_SEA]
                    if fleet:
                        item['naval_units'] = [(unit.getOwner(), unit.getID(), unit.getX(), unit.getY(), unit.getCargo())
                                               for unit in fleet]
                    if Consts.iRome in (args[0].getOwner(), args[1].getOwner()):
                        item['roman_combat'] = (args[1].getX(), args[1].getY())
                if (self.mode != 'diagnostics' and 'naval_units' not in item and
                    'roman_combat' not in item):
                    return
                item['winner'] = [args[0].getOwner(), args[0].getUnitType()]
                item['loser'] = [args[1].getOwner(), args[1].getUnitType()]
            else:
                return
            self.events.append(item)
        except:
            self.fail('event_' + event)
