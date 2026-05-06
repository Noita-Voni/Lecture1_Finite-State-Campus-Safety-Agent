# Campus Safety Agent Rational Agent Design

This project demonstrates rational agency using a 2D campus patrol simulation. A guard
robot moves through a campus environment, receives percepts from its surroundings, and
selects actions based on those percepts. Three progressively smarter agent architectures
are implemented in the same environment so their behaviours can be directly compared.

---

## The Environment

The campus is a **20 × 20 grid** containing buildings, open patrol areas, a charging
station, hazard zones, and a safe zone. The agent navigates the grid at 5 steps per
second. Press `SPACE` to pause or `ESC` to quit any simulation.

```
 ┌──────────────────────────────────────────┐
 │ C  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  · │  ◎ = patrol waypoint
 │ ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  · │
 │ ·  ◎  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ◎ │ ← top waypoints
 │ ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  · │
 │ ·  ·  ·  ■  ■  ■  ■  ■  ·  ·  ·  ·  · │
 │ ·  ·  ·  ■              ■  ·  ·  ·  · │  ■ = building (wall)
 │ ·  ·  ·  ■              □  ·  ·  ·  · │  □ = door
 │ ·  ·  ·  ■  ■  ■  ■  ■  ·  ·  ·  ·  · │
 │ ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  · │
 │ ·  ·  ·  ·  ·  ·  ·  ·  H  H  ·  ·  · │  H = hazard zone
 │ ·  ·  ·  ·  ·  ·  ·  ·  H  H  ·  ·  · │
 │ ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  · │
 │ ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  · │
 │ ·  ◎  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  · │ ← bottom waypoints
 │ ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ◎ │
 │ ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  S  S │  S = safe zone
 │ ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  S  S │
 │ ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  ·  · │
 └──────────────────────────────────────────┘
       C  = charging station (top-left)
       
  Patrol route:  (2,2) ──► (17,2)
                   ▲           │
                 (2,17) ◄── (17,16) ← safe zone corner
```

### Tile Legend

| Colour | Tile | Triggered percept |
|--------|------|-------------------|
| Blue | Charging station | `low_battery` clears here |
| Red | Hazard zone | `hazard_nearby` within 1 cell |
| Green | Safe zone | `safe_zone_reached` on arrival |
| Yellow dot | Patrol waypoint | — |
| Orange ring | Investigation target | — |

---

## Percepts & Actions

The agent receives one percept per step from the environment.

| Percept | Trigger |
|---------|---------|
| `motion_detected` | Random event — something moved nearby |
| `suspicious_noise` | Random event — possible threat |
| `hazard_nearby` | Agent is within 1 cell of a hazard tile |
| `low_battery` | Battery drops below 20 % |
| `safe_zone_reached` | Agent arrives at the safe zone |
| *(none)* | No event — default condition |

The agent selects one action per step.

| Action | Behaviour |
|--------|-----------|
| `patrol` | Move along the waypoint loop |
| `investigate` | Move toward the event source |
| `avoid` | Flee toward the top-left safe area |
| `recharge` | Move to the charging station; battery refills on arrival |
| `report` | Move to the safe zone and stay briefly |

---

## Agent Architectures

### Version 1 — Simple Reflex Agent

> *"If the percept is X, do Y. That's all."*

The entire decision engine is a single lookup table. The agent has no memory and no
awareness of past events. Each step is completely independent of the last.

```
Percept ──► [ Rules Table ] ──► Action

  motion_detected   ──► investigate
  suspicious_noise  ──► investigate
  hazard_nearby     ──► avoid
  low_battery       ──► recharge
  safe_zone_reached ──► report
  (none)            ──► patrol
```

```python
# The complete agent — 2 lines of logic
def select_action(self, percept):
    return RULES.get(percept, 'patrol')
```

**Limitation demonstrated:** when a `motion_detected` event ends, the agent immediately
stops investigating and resumes patrol — even if it never reached the target. It has no
way to remember it was in the middle of something.

---

### Version 2 — Model-Based Reflex Agent

> *"What do I know? What has changed? Now what should I do?"*

The agent maintains an internal model updated every step. It tracks whether a threat was
recently detected, whether it is actively investigating, and how many steps have passed
without a threat percept.

```
                    ┌───────────────────────────── ┐
                    │       Internal State         │
Percept ──► Update ─┤  threat_seen = True/False    ├─► Decision Rules ──► Action
                    │  investigating = True/False  │
                    │  consecutive_clear = 0..N    │
                    │  recharge_needed = True/False│
                    └───────────────────────────── ┘
```

```python
# Key improvement: agent continues investigating from memory
if s['investigating'] and percept is None:
    return 'investigate'   # keeps going even after the event timer ends

# Key improvement: only report if a threat was actually seen
if percept == 'safe_zone_reached':
    return 'report' if s['threat_seen'] else 'patrol'
```

**Improvement over v1:** the agent finishes what it started. After a `motion_detected`
event ends, it continues moving toward the last known target for up to 8 more steps
before deciding the threat has resolved.

---

### Version 3 — Utility-Based Agent

> *"Score every option. Pick the best one."*

No hard-coded priority rules. The agent computes a utility score (0.0 – 1.0) for every
possible action given the current percept and battery level, then picks the highest.

```
Percept ──┐
          ├──► utility('patrol')      = 0.55  ──┐
Battery ──┤    utility('investigate') = 0.85  ──┤
          │    utility('avoid')       = 0.00  ──┼──► max ──► investigate
          └──► utility('recharge')    = 0.20  ──┤
               utility('report')      = 0.05  ──┘
```

```python
# The utility function — scores emerge, not rules
def _utility(self, action, percept, battery):
    if action == 'recharge':
        return max(0.0, (40.0 - battery) / 40.0)   # urgency rises as battery falls
    if action == 'investigate':
        return 0.85 if percept in ('motion_detected', 'suspicious_noise') else 0.10
    if action == 'avoid':
        return 1.0  if percept == 'hazard_nearby' else 0.0
    if action == 'report':
        return 0.90 if percept == 'safe_zone_reached' else 0.05
    if action == 'patrol':
        return 0.0  if percept in ('low_battery', 'hazard_nearby') else 0.55
```

**Improvement over v2:** trade-offs are handled gracefully. If the battery is at 35 %
and a threat is detected, the agent weighs `recharge` (0.13) against `investigate`
(0.85) and correctly prioritises the threat. At 10 % battery, `recharge` scores 0.75
and overtakes `investigate` — no hard-coded override needed.

---

## Architecture Comparison

| Feature | v1 Simple Reflex | v2 Model-Based | v3 Utility |
|---------|:---:|:---:|:---:|
| Uses current percept | ✓ | ✓ | ✓ |
| Remembers past percepts | ✗ | ✓ | ✗ |
| Continues interrupted tasks | ✗ | ✓ | ✗ |
| Handles trade-offs | ✗ | ✗ | ✓ |
| Uses live battery value | ✗ | ✗ | ✓ |
| Reports only on real threats | ✗ | ✓ | partial |
| Decision mechanism | lookup table | rules + state | utility scores |
| Lines of agent logic | ~5 | ~35 | ~25 |

---

## How to Run

Install the dependency once:

```powershell
pip install pygame
```

Then run each version from its own folder:

```powershell
# Version 1 — Simple Reflex Agent
cd Version1_Simple_Reflex
python main.py

# Version 2 — Model-Based Reflex Agent
cd Version2_Model_Reflex
python main.py

# Version 3 — Utility-Based Agent
cd Version3_Utility
python main.py
```

Or run directly from the project root:

```powershell
python Version1_Simple_Reflex/main.py
python Version2_Model_Reflex/main.py
python Version3_Utility/main.py
```

**Controls:** `SPACE` — pause / resume &nbsp;&nbsp; `ESC` — quit

---

## What to Observe

Run each version and watch for these behavioural differences:

- **v1:** When `motion_detected` appears, the agent starts investigating. The moment the
  event ends, it snaps back to `patrol` mid-journey. It reports at the safe zone every
  time it passes through, even with no threat.

- **v2:** After `motion_detected` ends, the agent keeps moving toward the target for
  several more steps. At the safe zone it only reports if `threat_seen=True` in its
  internal model.

- **v3:** Watch the utility bar panel. When `low_battery` fires, the `recharge` bar
  jumps and overrides everything else. When a threat percept arrives, `investigate`
  dominates. The selected action always matches the tallest bar.

---

## Project Structure

```
L1_Finite-State Campus Safety Agent/
│
├── requirements.txt
│
├── Version1_Simple_Reflex/
│   ├── agent.py          ← condition-action table (5 lines of logic)
│   ├── environment.py    ← campus grid, percept engine, movement
│   └── main.py           ← pygame window + status panel
│
├── Version2_Model_Reflex/
│   ├── agent.py          ← internal state dict + richer decision rules
│   ├── environment.py
│   └── main.py           ← shows live internal model in panel
│
└── Version3_Utility/
    ├── agent.py          ← utility scoring function per action
    ├── environment.py
    └── main.py           ← shows all 5 utility bars live in panel
```
