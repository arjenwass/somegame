#!/usr/bin/env python3
"""Frogger – a Python/Pygame remake of the classic arcade game.

Controls
--------
Arrow keys / WASD  – move frog one grid cell at a time
R                  – restart (after Game Over or Level Complete)
ESC / Q            – quit

Objective
---------
Guide the frog from the bottom of the screen to one of the five homes at the
top.  Cross the road without being hit by a car, then ride logs and turtles
across the river.  Fill all five homes to advance to the next level.
"""

import sys
import random

import pygame

# ── Window & grid ─────────────────────────────────────────────────────────────
CELL = 50        # pixels per grid cell
COLS = 14        # grid columns  → 700 px wide
ROWS = 13        # grid rows     → 650 px tall  (row 0 = goal, row 12 = start)
HEADER = 60      # score panel height above the grid

WIDTH = COLS * CELL           # 700
HEIGHT = ROWS * CELL + HEADER  # 710

FPS = 60

# ── Row indices ───────────────────────────────────────────────────────────────
GOAL_ROW = 0
RIVER_ROWS = range(1, 6)   # 1 – 5  (river)
SAFE_MID = 6
ROAD_ROWS = range(7, 12)   # 7 – 11 (road)
START_ROW = 12

# Five home slots on the goal row (column indices)
HOME_COLS = [1, 3, 7, 10, 12]

# ── Colours ───────────────────────────────────────────────────────────────────
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRASS = (56, 118, 29)
DARK_GRASS = (20, 50, 10)
ROAD_C = (60, 60, 60)
ROAD_LINE = (220, 220, 20)
WATER = (20, 70, 200)
LOG_LIGHT = (160, 100, 40)
LOG_DARK = (100, 60, 20)
TURTLE_C = (30, 160, 70)
TURTLE_DARK = (20, 110, 50)
FROG_GREEN = (50, 205, 50)
FROG_DARK = (30, 140, 30)
EYE_WHITE = (255, 255, 255)
EYE_BLACK = (0, 0, 0)
HOME_EMPTY = (10, 80, 10)
HOME_FILLED = (255, 215, 0)
PANEL_BG = (15, 15, 15)
HEART_RED = (220, 20, 40)
OVERLAY_C = (0, 0, 0)

CAR_COLOURS = [
    (220, 40, 40),    # red
    (40, 40, 220),    # blue
    (255, 200, 0),    # yellow
    (200, 200, 200),  # silver
    (200, 80, 220),   # purple
]

# ── Utility ───────────────────────────────────────────────────────────────────

def grid_rect(col: float, row: int) -> pygame.Rect:
    """Return the screen Rect for a grid position."""
    return pygame.Rect(int(col * CELL), HEADER + row * CELL, CELL, CELL)


def draw_text(surface: pygame.Surface, text: str, size: int,
              colour: tuple, cx: int, cy: int, bold: bool = False) -> None:
    font = pygame.font.SysFont("Arial", size, bold=bold)
    surf = font.render(text, True, colour)
    surface.blit(surf, surf.get_rect(center=(cx, cy)))


# ── Background drawing ────────────────────────────────────────────────────────

def draw_background(surface: pygame.Surface) -> None:
    """Draw the static background (grass, road, river, homes)."""
    surface.fill(PANEL_BG, (0, 0, WIDTH, HEADER))

    for row in range(ROWS):
        y = HEADER + row * CELL
        if row == GOAL_ROW:
            # Goal strip – dark grass with home slots drawn later
            pygame.draw.rect(surface, DARK_GRASS, (0, y, WIDTH, CELL))
            for hc in HOME_COLS:
                pygame.draw.rect(surface, HOME_EMPTY,
                                 (hc * CELL + 4, y + 4, CELL - 8, CELL - 8),
                                 border_radius=6)
        elif row in RIVER_ROWS:
            pygame.draw.rect(surface, WATER, (0, y, WIDTH, CELL))
        elif row == SAFE_MID:
            pygame.draw.rect(surface, GRASS, (0, y, WIDTH, CELL))
        elif row in ROAD_ROWS:
            pygame.draw.rect(surface, ROAD_C, (0, y, WIDTH, CELL))
            # Dashed centre line between every pair of road lanes
            if row % 2 == 0:
                line_y = y + CELL - 2
                for x in range(0, WIDTH, 24):
                    pygame.draw.rect(surface, ROAD_LINE, (x, line_y, 14, 4))
        else:  # START_ROW
            pygame.draw.rect(surface, GRASS, (0, y, WIDTH, CELL))

    # Thin grid lines for visual clarity
    for r in range(ROWS + 1):
        pygame.draw.line(surface, (0, 0, 0, 60),
                         (0, HEADER + r * CELL), (WIDTH, HEADER + r * CELL), 1)


# ── Car ───────────────────────────────────────────────────────────────────────

class Car:
    """A vehicle that moves along a road lane."""

    def __init__(self, row: int, x: float, direction: int,
                 speed: float, length: int, colour: tuple) -> None:
        self.row = row
        self.x = float(x)        # pixel x of left edge
        self.direction = direction  # +1 = right, -1 = left
        self.speed = speed        # pixels per frame
        self.length = length      # width in pixels
        self.colour = colour

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x),
                           HEADER + self.row * CELL + 6,
                           self.length,
                           CELL - 12)

    def update(self) -> None:
        self.x += self.direction * self.speed
        if self.direction == 1 and self.x > WIDTH:
            self.x = -self.length
        elif self.direction == -1 and self.x + self.length < 0:
            self.x = WIDTH

    def draw(self, surface: pygame.Surface) -> None:
        r = self.rect
        # Body
        pygame.draw.rect(surface, self.colour, r, border_radius=6)
        # Dark window strip
        win_w = max(self.length // 3, 10)
        win_x = r.x + (self.length - win_w) // 2
        pygame.draw.rect(surface, (30, 30, 50),
                         (win_x, r.y + 4, win_w, r.height - 8),
                         border_radius=4)
        # Wheels (dark circles at four corners)
        for wx in (r.x + 6, r.right - 10):
            for wy in (r.y - 2, r.bottom - 4):
                pygame.draw.circle(surface, (20, 20, 20), (wx, wy), 5)


# ── Platform (log / turtle) ───────────────────────────────────────────────────

class Platform:
    """A floating platform (log or turtle group) in the river."""

    def __init__(self, row: int, x: float, direction: int,
                 speed: float, length: int, kind: str) -> None:
        self.row = row
        self.x = float(x)
        self.direction = direction
        self.speed = speed
        self.length = length
        self.kind = kind   # 'log' or 'turtle'

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x),
                           HEADER + self.row * CELL + 4,
                           self.length,
                           CELL - 8)

    def update(self) -> None:
        self.x += self.direction * self.speed
        if self.direction == 1 and self.x > WIDTH:
            self.x = float(-self.length)
        elif self.direction == -1 and self.x + self.length < 0:
            self.x = float(WIDTH)

    def draw(self, surface: pygame.Surface) -> None:
        r = self.rect
        if self.kind == "log":
            pygame.draw.rect(surface, LOG_LIGHT, r, border_radius=8)
            # Wood-grain lines
            for i in range(1, self.length // 20):
                lx = r.x + i * 20
                pygame.draw.line(surface, LOG_DARK,
                                 (lx, r.y + 2), (lx, r.bottom - 2), 2)
            pygame.draw.rect(surface, LOG_DARK, r, 2, border_radius=8)
        else:  # turtle
            n = max(self.length // (CELL - 4), 1)
            tw = self.length // n
            for i in range(n):
                tx = r.x + i * tw + 4
                ty = r.y + 2
                pygame.draw.ellipse(surface, TURTLE_C,
                                    (tx, ty, tw - 8, r.height - 4))
                # Shell pattern
                pygame.draw.ellipse(surface, TURTLE_DARK,
                                    (tx + 4, ty + 4, tw - 16, r.height - 12), 2)
                # Head
                pygame.draw.circle(surface, TURTLE_C,
                                   (tx + (tw - 8) // 2, ty - 2), 4)


# ── Frog ──────────────────────────────────────────────────────────────────────

class Frog:
    """The player-controlled frog."""

    START_COL = COLS // 2

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.col = float(self.START_COL)  # pixel-column (can be fractional)
        self.row = START_ROW
        self.alive = True
        self.on_platform = False
        self.facing = "up"         # 'up', 'down', 'left', 'right'
        self._px_offset = 0.0      # sub-cell pixel offset for smooth riding

    def move(self, dx: int, dy: int) -> None:
        """Attempt to move one cell in the given direction."""
        new_col = self.col + dx
        new_row = self.row + dy
        if 0 <= new_col <= COLS - 1 and 0 <= new_row <= ROWS - 1:
            self.col = float(new_col)
            self.row = new_row
        if dx > 0:
            self.facing = "right"
        elif dx < 0:
            self.facing = "left"
        elif dy < 0:
            self.facing = "up"
        elif dy > 0:
            self.facing = "down"

    def ride(self, dx: float) -> None:
        """Move with a platform (continuous pixel motion)."""
        self.col += dx / CELL
        # Keep frog within screen
        self.col = max(0.0, min(float(COLS - 1), self.col))

    @property
    def screen_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.col * CELL),
                           HEADER + self.row * CELL,
                           CELL, CELL)

    @property
    def center(self) -> tuple:
        r = self.screen_rect
        return r.centerx, r.centery

    def draw(self, surface: pygame.Surface) -> None:
        cx, cy = self.center
        r = CELL // 2 - 4

        # Body
        pygame.draw.circle(surface, FROG_DARK, (cx, cy), r + 2)
        pygame.draw.circle(surface, FROG_GREEN, (cx, cy), r)

        # Eyes (offset by facing direction)
        offsets = {
            "up": [(-r // 2, -r // 2 + 2), (r // 2, -r // 2 + 2)],
            "down": [(-r // 2, r // 2 - 2), (r // 2, r // 2 - 2)],
            "left": [(-r // 2 - 2, -r // 3), (-r // 2 - 2, r // 3)],
            "right": [(r // 2 + 2, -r // 3), (r // 2 + 2, r // 3)],
        }
        for ex, ey in offsets.get(self.facing, offsets["up"]):
            pygame.draw.circle(surface, EYE_WHITE, (cx + ex, cy + ey), 4)
            pygame.draw.circle(surface, EYE_BLACK, (cx + ex, cy + ey), 2)

        # Legs
        leg_colour = FROG_DARK
        if self.facing in ("up", "down"):
            for sign in (-1, 1):
                pygame.draw.line(surface, leg_colour,
                                 (cx + sign * (r - 2), cy),
                                 (cx + sign * (r + 6), cy + 8), 3)
        else:
            for sign in (-1, 1):
                pygame.draw.line(surface, leg_colour,
                                 (cx, cy + sign * (r - 2)),
                                 (cx + 8, cy + sign * (r + 6)), 3)


# ── Game ──────────────────────────────────────────────────────────────────────

# Game states
STATE_PLAYING = "playing"
STATE_DYING = "dying"
STATE_GAME_OVER = "game_over"
STATE_LEVEL_DONE = "level_done"

# Base speeds (pixels per frame at FPS=60)
_BASE_CAR_SPEEDS = [2.2, 1.6, 1.0, 2.8, 1.8]
_BASE_PLATFORM_SPEEDS = [1.0, 1.5, 0.7, 2.0, 1.2]


def _build_obstacles(level: int) -> tuple:
    """Construct cars and platforms for the given level (1-based)."""
    speed_mul = 1.0 + (level - 1) * 0.15

    cars = []
    # Road rows 7–11: alternating directions
    road_config = [
        # (direction, speed_index, car_count, car_length_cells)
        (-1, 0, 3, 2),
        (1, 1, 4, 1),
        (-1, 2, 2, 3),
        (1, 3, 4, 1),
        (-1, 4, 3, 2),
    ]
    for i, (direction, si, count, length_cells) in enumerate(road_config):
        row = 7 + i
        length = length_cells * CELL - 8
        speed = _BASE_CAR_SPEEDS[si] * speed_mul
        colour = CAR_COLOURS[i % len(CAR_COLOURS)]
        spacing = WIDTH // count
        for j in range(count):
            x = j * spacing + random.randint(0, spacing // 3)
            cars.append(Car(row, x, direction, speed, length, colour))

    platforms = []
    # River rows 1–5
    river_config = [
        # (direction, speed_index, count, length_cells, kind)
        (1, 0, 3, 3, "log"),
        (-1, 1, 4, 2, "turtle"),
        (1, 2, 2, 4, "log"),
        (-1, 3, 3, 2, "turtle"),
        (1, 4, 3, 3, "log"),
    ]
    for i, (direction, si, count, length_cells, kind) in enumerate(river_config):
        row = 1 + i
        length = length_cells * CELL - 6
        speed = _BASE_PLATFORM_SPEEDS[si] * speed_mul
        spacing = WIDTH // count
        for j in range(count):
            x = j * spacing + random.randint(0, spacing // 4)
            platforms.append(Platform(row, x, direction, speed, length, kind))

    return cars, platforms


class Game:
    """Main game controller."""

    MAX_LIVES = 3
    TIME_LIMIT = 30  # seconds per frog
    DEATH_ANIM_FRAMES = 60

    def __init__(self, surface: pygame.Surface) -> None:
        self.surface = surface
        self.clock = pygame.time.Clock()
        self._reset_game()

    # ── Initialisation ────────────────────────────────────────────────────────

    def _reset_game(self) -> None:
        self.level = 1
        self.score = 0
        self.lives = self.MAX_LIVES
        self.homes_filled: list[bool] = [False] * 5
        self._start_level()

    def _start_level(self) -> None:
        self.cars, self.platforms = _build_obstacles(self.level)
        self.frog = Frog()
        self.state = STATE_PLAYING
        self.timer = self.TIME_LIMIT * FPS   # frames remaining
        self._death_timer = 0
        self._high_row = START_ROW           # highest row reached this life

    def _next_level(self) -> None:
        self.level += 1
        self.homes_filled = [False] * 5
        self.score += 500
        self.state = STATE_LEVEL_DONE

    # ── Input ─────────────────────────────────────────────────────────────────

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if self.state == STATE_PLAYING:
                if event.key in (pygame.K_UP, pygame.K_w):
                    self.frog.move(0, -1)
                    self._on_frog_moved()
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    self.frog.move(0, 1)
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    self.frog.move(-1, 0)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self.frog.move(1, 0)
            elif self.state in (STATE_GAME_OVER, STATE_LEVEL_DONE):
                if event.key == pygame.K_r:
                    if self.state == STATE_GAME_OVER:
                        self._reset_game()
                    else:
                        self._start_level()

    def _on_frog_moved(self) -> None:
        """Award points for advancing to a new highest row."""
        if self.frog.row < self._high_row:
            self._high_row = self.frog.row
            self.score += 10

    # ── Update ────────────────────────────────────────────────────────────────

    def update(self) -> None:
        if self.state == STATE_DYING:
            self._death_timer -= 1
            if self._death_timer <= 0:
                self._after_death()
            return

        if self.state != STATE_PLAYING:
            return

        # Move obstacles
        for car in self.cars:
            car.update()
        for plat in self.platforms:
            plat.update()

        # Count down timer
        self.timer -= 1
        if self.timer <= 0:
            self._kill_frog()
            return

        self._check_collisions()

    def _check_collisions(self) -> None:
        frog = self.frog
        row = frog.row
        frog_rect = frog.screen_rect

        if row in ROAD_ROWS:
            frog.on_platform = False
            for car in self.cars:
                if car.row == row and frog_rect.colliderect(car.rect):
                    self._kill_frog()
                    return

        elif row in RIVER_ROWS:
            # Frog must be on a platform
            on_any = False
            for plat in self.platforms:
                if plat.row == row and frog_rect.colliderect(plat.rect):
                    on_any = True
                    # Ride the platform
                    frog.ride(plat.direction * plat.speed)
                    break
            frog.on_platform = on_any
            if not on_any:
                self._kill_frog()
                return
            # Frog drifted off screen?
            frog_px = frog.col * CELL
            if frog_px < 0 or frog_px >= WIDTH:
                self._kill_frog()
                return

        elif row == GOAL_ROW:
            self._check_home()

    def _check_home(self) -> None:
        frog = self.frog
        frog_col = int(round(frog.col))
        if frog_col in HOME_COLS:
            idx = HOME_COLS.index(frog_col)
            if self.homes_filled[idx]:
                # Already filled – this counts as a death in classic frogger
                self._kill_frog()
            else:
                self.homes_filled[idx] = True
                self.score += 200 + max(0, self.timer // FPS) * 10
                if all(self.homes_filled):
                    self._next_level()
                else:
                    # Send frog back to start
                    self.frog.reset()
                    self.timer = self.TIME_LIMIT * FPS
                    self._high_row = START_ROW
        else:
            # Landed between homes
            self._kill_frog()

    def _kill_frog(self) -> None:
        self.state = STATE_DYING
        self._death_timer = self.DEATH_ANIM_FRAMES
        self.lives -= 1
        if self.lives <= 0:
            pass  # handled in _after_death

    def _after_death(self) -> None:
        if self.lives <= 0:
            self.state = STATE_GAME_OVER
        else:
            self.frog.reset()
            self.timer = self.TIME_LIMIT * FPS
            self._high_row = START_ROW
            self.state = STATE_PLAYING

    # ── Drawing ───────────────────────────────────────────────────────────────

    def draw(self) -> None:
        draw_background(self.surface)
        self._draw_homes()
        for plat in self.platforms:
            plat.draw(self.surface)
        for car in self.cars:
            car.draw(self.surface)

        if self.state == STATE_DYING:
            self._draw_death_anim()
        else:
            self.frog.draw(self.surface)

        self._draw_hud()

        if self.state == STATE_GAME_OVER:
            self._draw_overlay("GAME  OVER", "Press  R  to  restart")
        elif self.state == STATE_LEVEL_DONE:
            self._draw_overlay(f"LEVEL  {self.level - 1}  COMPLETE!",
                               "Press  R  for  next  level")

    def _draw_homes(self) -> None:
        y = HEADER + GOAL_ROW * CELL
        for i, hc in enumerate(HOME_COLS):
            colour = HOME_FILLED if self.homes_filled[i] else HOME_EMPTY
            pygame.draw.rect(self.surface, colour,
                             (hc * CELL + 4, y + 4, CELL - 8, CELL - 8),
                             border_radius=6)
            if self.homes_filled[i]:
                # Mini frog icon
                cx = hc * CELL + CELL // 2
                cy = y + CELL // 2
                pygame.draw.circle(self.surface, FROG_GREEN, (cx, cy), 10)
                pygame.draw.circle(self.surface, EYE_WHITE, (cx - 4, cy - 3), 3)
                pygame.draw.circle(self.surface, EYE_WHITE, (cx + 4, cy - 3), 3)
                pygame.draw.circle(self.surface, EYE_BLACK, (cx - 4, cy - 3), 1)
                pygame.draw.circle(self.surface, EYE_BLACK, (cx + 4, cy - 3), 1)

    def _draw_death_anim(self) -> None:
        """Flashing red circle where the frog died."""
        if self._death_timer % 10 < 5:
            cx, cy = self.frog.center
            r = int((self.DEATH_ANIM_FRAMES - self._death_timer) * 0.4) + 6
            pygame.draw.circle(self.surface, (220, 20, 20), (cx, cy), r, 3)

    def _draw_hud(self) -> None:
        """Draw score, lives, level and timer in the header panel."""
        s = self.surface

        # Lives (hearts)
        for i in range(self.MAX_LIVES):
            colour = HEART_RED if i < self.lives else (60, 60, 60)
            hx = 12 + i * 26
            hy = HEADER // 2
            # Simple heart using two circles + polygon
            pygame.draw.circle(s, colour, (hx + 5, hy - 3), 5)
            pygame.draw.circle(s, colour, (hx + 13, hy - 3), 5)
            pygame.draw.polygon(s, colour,
                                [(hx, hy - 1), (hx + 9, hy + 10),
                                 (hx + 18, hy - 1)])

        # Score
        draw_text(s, f"SCORE  {self.score:06d}", 20, WHITE, WIDTH // 2, HEADER // 2)

        # Level
        draw_text(s, f"LEVEL {self.level}", 20, WHITE, WIDTH - 60, HEADER // 2)

        # Timer bar
        bar_w = int((self.timer / (self.TIME_LIMIT * FPS)) * (WIDTH - 20))
        bar_colour = (
            (60, 200, 60) if self.timer > self.TIME_LIMIT * FPS * 0.5
            else (255, 165, 0) if self.timer > self.TIME_LIMIT * FPS * 0.2
            else (220, 20, 20)
        )
        pygame.draw.rect(s, (50, 50, 50), (10, HEADER - 8, WIDTH - 20, 5))
        if bar_w > 0:
            pygame.draw.rect(s, bar_colour, (10, HEADER - 8, bar_w, 5))

    def _draw_overlay(self, title: str, subtitle: str) -> None:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.surface.blit(overlay, (0, 0))
        draw_text(self.surface, title, 52, WHITE, WIDTH // 2, HEIGHT // 2 - 30, bold=True)
        draw_text(self.surface, subtitle, 28, (200, 200, 200), WIDTH // 2, HEIGHT // 2 + 30)

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run(self) -> None:
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_q):
                        pygame.quit()
                        sys.exit()
                self.handle_event(event)

            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(FPS)


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Frogger")
    Game(screen).run()


if __name__ == "__main__":
    main()
