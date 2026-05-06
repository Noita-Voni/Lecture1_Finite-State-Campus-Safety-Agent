# Condition-action table — the entire "brain" of a Simple Reflex Agent
RULES = {
    'motion_detected':   'investigate',
    'suspicious_noise':  'investigate',
    'hazard_nearby':     'avoid',
    'low_battery':       'recharge',
    'safe_zone_reached': 'report',
}


class SimpleReflexAgent:
    """
    Version 1 — Simple Reflex Agent
    Reacts only to the current percept.
    No memory. No internal state. Pure stimulus → response.
    """

    def select_action(self, percept):
        return RULES.get(percept, 'patrol')
