class UtilityAgent:
    """
    Version 3 — Utility-Based Agent
    Scores every possible action with a utility function, then picks the highest.
    No hard-coded if/else rules — decisions emerge from weighted scoring.

    Key improvements over v2:
    - Handles trade-offs smoothly (e.g. low battery vs. active threat).
    - Battery level feeds directly into the utility calculation.
    - Easy to retune: just change the weights or utility formula.
    """

    ACTIONS = ('patrol', 'investigate', 'avoid', 'recharge', 'report')

    def __init__(self):
        self.last_utilities: dict[str, float] = {}

    # ── utility function ───────────────────────────────────────────
    def _utility(self, action: str, percept, battery: float) -> float:
        """Return a [0.0, 1.0] score for `action` given current situation."""

        if action == 'recharge':
            # Urgency rises steeply below 40 % battery; zero above 40 %
            return max(0.0, (40.0 - battery) / 40.0)

        if action == 'avoid':
            # Only worthwhile when a hazard is actually nearby
            return 1.0 if percept == 'hazard_nearby' else 0.0

        if action == 'investigate':
            if percept in ('motion_detected', 'suspicious_noise'):
                return 0.85
            return 0.10   # small residual — keep the option open

        if action == 'report':
            # Full value only when standing in the safe zone
            return 0.90 if percept == 'safe_zone_reached' else 0.05

        if action == 'patrol':
            # Worthless in an emergency; moderate baseline otherwise
            if percept in ('low_battery', 'hazard_nearby'):
                return 0.0
            return 0.55

        return 0.0

    # ── action selection ───────────────────────────────────────────
    def select_action(self, percept, battery: float) -> str:
        utilities = {a: self._utility(a, percept, battery) for a in self.ACTIONS}
        self.last_utilities = utilities
        return max(utilities, key=utilities.get)
