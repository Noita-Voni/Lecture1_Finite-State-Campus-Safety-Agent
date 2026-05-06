import sys
import pygame

from environment import (CampusEnvironment,
                         EMPTY, WALL, CHARGING, HAZARD, SAFE,
                         GRID_W, GRID_H, PATROL_WAYPOINTS)
from agent import UtilityAgent

# ── display constants ──────────────────────────────────────────────
CELL    = 30
GRID_X  = 10
GRID_Y  = 10
PANEL_H = 175
WIN_W   = GRID_W * CELL + 20
WIN_H   = GRID_H * CELL + 20 + PANEL_H

TILE_COLOR = {
    EMPTY:    (185, 210, 180),
    WALL:     ( 60,  60,  80),
    CHARGING: ( 35, 115, 255),
    HAZARD:   (220,  50,  50),
    SAFE:     ( 50, 185,  70),
}
ACTION_COLOR = {
    'patrol':      (100, 200, 255),
    'investigate': (255, 210,  50),
    'avoid':       (255,  85,  85),
    'recharge':    ( 75, 255, 200),
    'report':      (210, 110, 255),
}
BG    = (28,  28,  38)
PANEL = (38,  42,  58)
WHITE = (230, 230, 230)
GREY  = (148, 148, 162)
GOLD  = (255, 200,   0)


# ── drawing helpers ────────────────────────────────────────────────
def draw_grid(surf, env):
    for y in range(GRID_H):
        for x in range(GRID_W):
            pygame.draw.rect(surf, TILE_COLOR[env.grid[y][x]],
                             (GRID_X + x * CELL, GRID_Y + y * CELL, CELL - 1, CELL - 1))
    for wx, wy in PATROL_WAYPOINTS:
        cx = GRID_X + wx * CELL + CELL // 2
        cy = GRID_Y + wy * CELL + CELL // 2
        pygame.draw.circle(surf, (200, 200, 75), (cx, cy), 4)
    if env._event_target:
        tx, ty = env._event_target
        cx = GRID_X + tx * CELL + CELL // 2
        cy = GRID_Y + ty * CELL + CELL // 2
        pygame.draw.circle(surf, (255, 140, 0), (cx, cy), 7, 2)


def draw_agent(surf, pos):
    x, y = pos
    cx = GRID_X + x * CELL + CELL // 2
    cy = GRID_Y + y * CELL + CELL // 2
    r  = CELL // 2 - 3
    pygame.draw.circle(surf, GOLD, (cx, cy), r)
    pygame.draw.circle(surf, (0, 0, 0), (cx - 4, cy - 3), 3)
    pygame.draw.circle(surf, (0, 0, 0), (cx + 4, cy - 3), 3)


def draw_utility_bar(surf, font, x, y, label, score, is_chosen, bar_w=110):
    """Draw a labelled utility bar."""
    color = ACTION_COLOR.get(label, WHITE)
    if not is_chosen:
        color = tuple(max(0, c - 80) for c in color)

    fill = int(bar_w * score)
    pygame.draw.rect(surf, (55, 58, 72), (x, y, bar_w, 13))
    pygame.draw.rect(surf, color,        (x, y, fill,   13))
    if is_chosen:
        pygame.draw.rect(surf, (255, 255, 255), (x, y, bar_w, 13), 1)

    tag = font.render(f"{label:<11} {score:.2f}", True, color if is_chosen else GREY)
    surf.blit(tag, (x + bar_w + 6, y - 1))


def draw_panel(surf, font, big_font, percept, action, battery, steps, utilities, paused):
    py = GRID_Y + GRID_H * CELL + 10
    pygame.draw.rect(surf, PANEL, (0, py, WIN_W, PANEL_H))

    # Title
    title = big_font.render("Campus Patrol  |  v3: Utility-Based Agent", True, (180, 180, 255))
    surf.blit(title, (10, py + 6))

    # Percept & action
    p_str = percept if percept else "none"
    surf.blit(font.render(f"Percept : {p_str}", True, WHITE), (10, py + 32))
    surf.blit(font.render(f"Action  : {action}  ← highest utility",
                          True, ACTION_COLOR.get(action, WHITE)), (10, py + 52))

    # Battery bar
    bx, by, bw, bh = WIN_W - 225, py + 32, 205, 17
    pygame.draw.rect(surf, (55, 58, 72), (bx, by, bw, bh))
    fill = int(bw * battery / 100)
    bc   = (75, 220, 75) if battery > 50 else (255, 200, 50) if battery > 20 else (255, 65, 65)
    pygame.draw.rect(surf, bc, (bx, by, fill, bh))
    surf.blit(font.render(f"Battery  {battery:.0f}%", True, WHITE), (bx, by - 20))

    # Utility scores (the key feature of v3)
    surf.blit(font.render("Utility Scores:", True, (180, 180, 255)), (10, py + 78))

    actions_ordered = ['patrol', 'investigate', 'avoid', 'recharge', 'report']
    col_w = WIN_W // 2 - 10
    for i, act in enumerate(actions_ordered):
        score    = utilities.get(act, 0.0)
        chosen   = (act == action)
        col      = i % 2
        row      = i // 2
        bx_u     = 10 + col * col_w
        by_u     = py + 97 + row * 22
        draw_utility_bar(surf, font, bx_u, by_u, act, score, chosen)

    surf.blit(font.render(
        f"Steps: {steps}   {'[PAUSED]' if paused else 'SPACE=pause  ESC=quit'}",
        True, GREY), (10, py + 152))


# ── main loop ─────────────────────────────────────────────────────
def main():
    pygame.init()
    screen   = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("Campus Safety – v3  Utility-Based Agent")
    font     = pygame.font.SysFont("consolas", 16)
    big_font = pygame.font.SysFont("consolas", 18, bold=True)
    clock    = pygame.time.Clock()

    env     = CampusEnvironment()
    agent   = UtilityAgent()
    percept = None
    action  = "patrol"
    paused  = False

    while True:
        for evt in pygame.event.get():
            if evt.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if evt.type == pygame.KEYDOWN:
                if evt.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()
                if evt.key == pygame.K_SPACE:
                    paused = not paused

        if not paused:
            percept = env.get_percept()
            action  = agent.select_action(percept, env.battery)
            env.apply_action(action)

        screen.fill(BG)
        draw_grid(screen, env)
        draw_agent(screen, env.agent_pos)
        draw_panel(screen, font, big_font, percept, action,
                   env.battery, env.steps, agent.last_utilities, paused)
        pygame.display.flip()
        clock.tick(5)


if __name__ == "__main__":
    main()
