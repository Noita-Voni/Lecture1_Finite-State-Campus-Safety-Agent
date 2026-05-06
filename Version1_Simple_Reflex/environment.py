import random

EMPTY, WALL, CHARGING, HAZARD, SAFE = 0, 1, 2, 3, 4
GRID_W, GRID_H = 20, 20

CHARGING_POS    = (1, 1)
HAZARD_CELLS    = [(11, 9), (12, 9), (11, 10), (12, 10)]
SAFE_CELLS      = [(17, 16), (18, 16), (17, 17), (18, 17)]
PATROL_WAYPOINTS = [(2, 2), (17, 2), (17, 16), (2, 17)]


class CampusEnvironment:
    def __init__(self):
        self.grid          = self._build_grid()
        self.agent_pos     = (2, 2)
        self.battery       = 100.0
        self.steps         = 0
        self.patrol_idx    = 0
        self._event_type   = None
        self._event_timer  = 0
        self._event_target = None
        self._safe_cd      = 0          # cooldown: prevents safe_zone_reached looping

    # ── campus map ─────────────────────────────────────────────────
    def _build_grid(self):
        g = [[EMPTY] * GRID_W for _ in range(GRID_H)]
        for x in range(GRID_W):
            g[0][x] = g[GRID_H - 1][x] = WALL
        for y in range(GRID_H):
            g[y][0] = g[y][GRID_W - 1] = WALL
        # Interior building (cols 4-8, rows 4-7) with door at (8,6)
        for y in range(4, 8):
            for x in range(4, 9):
                g[y][x] = WALL
        g[6][8] = EMPTY
        # Special tiles
        g[CHARGING_POS[1]][CHARGING_POS[0]] = CHARGING
        for cx, cy in HAZARD_CELLS:
            g[cy][cx] = HAZARD
        for sx, sy in SAFE_CELLS:
            g[sy][sx] = SAFE
        return g

    # ── helpers ────────────────────────────────────────────────────
    def is_walkable(self, x, y):
        return 0 <= x < GRID_W and 0 <= y < GRID_H and self.grid[y][x] != WALL

    def _rand_open_pos(self):
        while True:
            x = random.randint(1, GRID_W - 2)
            y = random.randint(1, GRID_H - 2)
            if self.grid[y][x] == EMPTY:
                return (x, y)

    # ── percept generation ─────────────────────────────────────────
    def get_percept(self):
        x, y = self.agent_pos

        if self.battery < 20:
            return 'low_battery'

        for hx, hy in HAZARD_CELLS:
            if abs(x - hx) <= 1 and abs(y - hy) <= 1:
                return 'hazard_nearby'

        if self._safe_cd == 0 and (x, y) in SAFE_CELLS:
            self._safe_cd = 15
            return 'safe_zone_reached'
        if self._safe_cd > 0:
            self._safe_cd -= 1

        if self._event_timer > 0:
            self._event_timer -= 1
            return self._event_type
        else:
            self._event_type   = None
            self._event_target = None

        r = random.random()
        if r < 0.07:
            self._event_type   = 'motion_detected'
            self._event_timer  = 10
            self._event_target = self._rand_open_pos()
        elif r < 0.13:
            self._event_type   = 'suspicious_noise'
            self._event_timer  = 10
            self._event_target = self._rand_open_pos()

        return self._event_type   # None means nothing to react to

    # ── action execution ───────────────────────────────────────────
    def apply_action(self, action):
        self.steps   += 1
        self.battery  = max(0.0, self.battery - 0.3)

        if action == 'patrol':
            target = PATROL_WAYPOINTS[self.patrol_idx]
            if self.agent_pos == target:
                self.patrol_idx = (self.patrol_idx + 1) % len(PATROL_WAYPOINTS)
                target = PATROL_WAYPOINTS[self.patrol_idx]
            self._move_toward(target)

        elif action == 'investigate':
            if self._event_target:
                self._move_toward(self._event_target)

        elif action == 'avoid':
            self._move_toward((2, 2))

        elif action == 'recharge':
            self._move_toward(CHARGING_POS)
            if self.agent_pos == CHARGING_POS:
                self.battery = min(100.0, self.battery + 5.0)

        elif action == 'report':
            if self.agent_pos not in SAFE_CELLS:
                self._move_toward(SAFE_CELLS[0])

    # ── greedy movement ────────────────────────────────────────────
    def _move_toward(self, target):
        x, y = self.agent_pos
        tx, ty = target
        if (x, y) == (tx, ty):
            return

        def sgn(n):
            return 1 if n > 0 else (-1 if n < 0 else 0)

        dx, dy = tx - x, ty - y
        if abs(dx) >= abs(dy):
            candidates = [(x + sgn(dx), y), (x, y + sgn(dy)),
                          (x, y - sgn(dy)), (x - sgn(dx), y)]
        else:
            candidates = [(x, y + sgn(dy)), (x + sgn(dx), y),
                          (x - sgn(dx), y), (x, y - sgn(dy))]

        for nx, ny in candidates:
            if self.is_walkable(nx, ny):
                self.agent_pos = (nx, ny)
                return
