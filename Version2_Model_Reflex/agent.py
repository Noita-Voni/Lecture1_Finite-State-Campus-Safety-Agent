class ModelBasedReflexAgent:
    """
    Version 2 — Model-Based Reflex Agent
    Maintains an internal model of the world updated each step.
    Decisions use both the current percept AND remembered state.

    Key improvements over v1:
    - Continues investigating even after the event timer ends.
    - Only reports at the safe zone if a real threat was detected.
    - Tracks recharge need so it doesn't get confused mid-recharge.
    """

    def __init__(self):
        self.state = {
            'last_percept':      None,
            'threat_seen':       False,   # a threat percept arrived recently
            'investigating':     False,   # currently chasing an event
            'consecutive_clear': 0,       # steps with no threat percept
            'recharge_needed':   False,   # battery was critically low
        }

    # ── internal model update ──────────────────────────────────────
    def _update_state(self, percept):
        s = self.state

        if percept in ('motion_detected', 'suspicious_noise'):
            s['threat_seen']       = True
            s['investigating']     = True
            s['consecutive_clear'] = 0

        elif percept == 'low_battery':
            s['recharge_needed'] = True

        elif percept is None:
            s['consecutive_clear'] += 1
            # Threat has likely resolved after 8 clear steps
            if s['consecutive_clear'] >= 8:
                s['investigating'] = False
                s['threat_seen']   = False

        if percept == 'safe_zone_reached' and s['threat_seen']:
            # We've reported; clear the threat flag
            s['threat_seen']   = False
            s['investigating'] = False

        # Battery recovered: cancel recharge obligation
        if s['recharge_needed'] and percept not in ('low_battery', None):
            s['recharge_needed'] = False

        s['last_percept'] = percept

    # ── action selection ───────────────────────────────────────────
    def select_action(self, percept):
        self._update_state(percept)
        s = self.state

        # Immediate safety overrides
        if percept == 'low_battery' or s['recharge_needed']:
            return 'recharge'
        if percept == 'hazard_nearby':
            return 'avoid'

        # Safe zone: only report if we actually detected a threat
        if percept == 'safe_zone_reached':
            return 'report' if s['threat_seen'] else 'patrol'

        # Active threat percept
        if percept in ('motion_detected', 'suspicious_noise'):
            return 'investigate'

        # Continue investigating based on remembered state
        if s['investigating']:
            return 'investigate'

        return 'patrol'
