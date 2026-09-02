"""
Bomberman Mini - uma pequena réplica do clássico Bomberman feita em Python/Pygame.

Controles:
    Setas / WASD - mover
    Espaço       - plantar bomba
    R            - reiniciar (após vitória ou derrota)
    ESC          - sair
"""

import math
import random
import sys

import pygame

# ----------------------------------------------------------------------------
# Configurações gerais
# ----------------------------------------------------------------------------
TILE = 44
COLS = 15
ROWS = 13
HUD_HEIGHT = 64
WIDTH = COLS * TILE
HEIGHT = ROWS * TILE + HUD_HEIGHT
FPS = 60

PLAYER_SPEED = 3
PLAYER_MAX_SPEED = 5.5
ENEMY_SPEED = 1.4

BOMB_TIMER_MS = 2000
EXPLOSION_MS = 420
RESPAWN_INVULN_MS = 1500

BLOCK_DENSITY = 0.65
POWERUP_CHANCE = 0.3

EMPTY, WALL, BLOCK = "empty", "wall", "block"

# -- paleta ---------------------------------------------------------------
COLOR_BG = (12, 12, 18)
COLOR_FLOOR = (64, 168, 82)
COLOR_FLOOR_DARK = (54, 150, 72)
COLOR_FLOOR_LIGHT = (78, 184, 96)

COLOR_WALL = (150, 150, 160)
COLOR_WALL_LIGHT = (196, 196, 206)
COLOR_WALL_DARK = (104, 104, 114)

COLOR_BLOCK = (198, 140, 84)
COLOR_BLOCK_DARK = (150, 100, 54)
COLOR_BLOCK_LINE = (120, 78, 42)

COLOR_BOMB = (32, 32, 38)
COLOR_BOMB_HILITE = (120, 120, 132)
COLOR_FUSE = (96, 64, 40)
COLOR_SPARK = (255, 214, 90)

COLOR_FIRE_CORE = (255, 250, 210)
COLOR_FIRE_MID = (255, 190, 60)
COLOR_FIRE_OUTER = (232, 90, 40)

COLOR_HUD_BG = (20, 18, 28)
COLOR_HUD_ACCENT = (208, 58, 68)
COLOR_TEXT = (240, 240, 246)
COLOR_HEART = (224, 64, 82)

COLOR_POWER_RANGE_BG = (235, 90, 60)
COLOR_POWER_BOMB_BG = (40, 44, 58)
COLOR_POWER_SPEED_BG = (60, 150, 210)

PLAYER_BODY = (60, 140, 226)
PLAYER_BODY_DARK = (36, 96, 168)
PLAYER_FACE = (240, 238, 232)
PLAYER_ANTENNA = (230, 70, 70)

ENEMY_PALETTE = [
    ((224, 78, 96), (168, 46, 62)),   # vermelho
    ((240, 150, 48), (184, 104, 24)),  # laranja
    ((176, 96, 224), (120, 56, 168)),  # roxo
    ((96, 196, 128), (52, 140, 82)),   # verde
]


def grid_to_px(row, col):
    return col * TILE, row * TILE + HUD_HEIGHT


def px_to_grid(x, y):
    return int((y - HUD_HEIGHT) // TILE), int(x // TILE)


# ----------------------------------------------------------------------------
# Tiles pré-renderizados (grama / parede / bloco), estilo retrô em blocos
# ----------------------------------------------------------------------------
def _make_floor_variant(seed):
    surf = pygame.Surface((TILE, TILE))
    surf.fill(COLOR_FLOOR)
    rng = random.Random(seed)
    for _ in range(7):
        x = rng.randint(3, TILE - 5)
        y = rng.randint(3, TILE - 5)
        shade = COLOR_FLOOR_DARK if rng.random() < 0.65 else COLOR_FLOOR_LIGHT
        pygame.draw.line(surf, shade, (x, y), (x, y - rng.randint(2, 4)), 1)
    pygame.draw.line(surf, COLOR_FLOOR_DARK, (0, TILE - 1), (TILE, TILE - 1), 1)
    pygame.draw.line(surf, COLOR_FLOOR_DARK, (TILE - 1, 0), (TILE - 1, TILE), 1)
    return surf


def _make_wall_tile():
    surf = pygame.Surface((TILE, TILE))
    surf.fill(COLOR_WALL)
    b = 4
    pygame.draw.rect(surf, COLOR_WALL_LIGHT, (0, 0, TILE, b))
    pygame.draw.rect(surf, COLOR_WALL_LIGHT, (0, 0, b, TILE))
    pygame.draw.rect(surf, COLOR_WALL_DARK, (0, TILE - b, TILE, b))
    pygame.draw.rect(surf, COLOR_WALL_DARK, (TILE - b, 0, b, TILE))
    for (x, y) in [(10, 10), (TILE - 10, 10), (10, TILE - 10), (TILE - 10, TILE - 10)]:
        pygame.draw.circle(surf, COLOR_WALL_DARK, (x, y), 2)
    return surf


def _make_block_tile():
    surf = pygame.Surface((TILE, TILE))
    surf.fill(COLOR_BLOCK)
    half = TILE // 2
    quarter = TILE // 4
    pygame.draw.line(surf, COLOR_BLOCK_LINE, (0, half), (TILE, half), 2)
    pygame.draw.line(surf, COLOR_BLOCK_LINE, (half, 0), (half, half), 2)
    pygame.draw.line(surf, COLOR_BLOCK_LINE, (quarter, half), (quarter, TILE), 2)
    pygame.draw.line(surf, COLOR_BLOCK_LINE, (half + quarter, half), (half + quarter, TILE), 2)
    pygame.draw.rect(surf, COLOR_BLOCK_DARK, surf.get_rect(), 2)
    pygame.draw.line(surf, (220, 170, 116), (2, 2), (TILE - 3, 2), 1)
    return surf


class TileArt:
    """Cache dos tiles pré-renderizados do mapa (gerado uma vez por partida)."""

    def __init__(self):
        self.floor_variants = [_make_floor_variant(i) for i in range(5)]
        self.wall = _make_wall_tile()
        self.block = _make_block_tile()


class Grid:
    """Mapa do jogo: paredes fixas nas bordas/pilares e blocos destrutíveis aleatórios."""

    def __init__(self, safe_corners):
        self.cells = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
        self._build_walls()
        self._build_blocks(safe_corners)
        self.art = TileArt()
        self.floor_index = [
            [random.randrange(len(self.art.floor_variants)) for _ in range(COLS)]
            for _ in range(ROWS)
        ]

    def _build_walls(self):
        for r in range(ROWS):
            for c in range(COLS):
                if r == 0 or c == 0 or r == ROWS - 1 or c == COLS - 1:
                    self.cells[r][c] = WALL
                elif r % 2 == 0 and c % 2 == 0:
                    self.cells[r][c] = WALL

    def _build_blocks(self, safe_corners):
        safe = set()
        for (sr, sc) in safe_corners:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    safe.add((sr + dr, sc + dc))

        for r in range(1, ROWS - 1):
            for c in range(1, COLS - 1):
                if self.cells[r][c] != EMPTY:
                    continue
                if (r, c) in safe:
                    continue
                if random.random() < BLOCK_DENSITY:
                    self.cells[r][c] = BLOCK

    def is_solid(self, row, col):
        if row < 0 or col < 0 or row >= ROWS or col >= COLS:
            return True
        return self.cells[row][col] != EMPTY

    def destroy_block(self, row, col):
        if self.cells[row][col] == BLOCK:
            self.cells[row][col] = EMPTY
            return True
        return False

    def draw(self, surface):
        for r in range(ROWS):
            for c in range(COLS):
                x, y = grid_to_px(r, c)
                surface.blit(self.art.floor_variants[self.floor_index[r][c]], (x, y))
                cell = self.cells[r][c]
                if cell == WALL:
                    surface.blit(self.art.wall, (x, y))
                elif cell == BLOCK:
                    surface.blit(self.art.block, (x, y))


class Entity:
    """Base para Player/Enemy: posição em pixels + colisão contra o grid."""

    def __init__(self, row, col, speed):
        self.x, self.y = grid_to_px(row, col)
        self.speed = speed
        self.alive = True
        self.facing = (0, 1)
        self.moving = False
        self.walk_phase = 0.0

    @property
    def rect(self):
        size = TILE - 10
        return pygame.Rect(self.x + 5, self.y + 5, size, size)

    def grid_pos(self):
        cx = self.x + TILE / 2
        cy = self.y + TILE / 2
        return px_to_grid(cx, cy)

    def try_move(self, dx, dy, grid, bombs):
        if dx or dy:
            fx = 1 if dx > 0 else -1 if dx < 0 else 0
            fy = 1 if dy > 0 else -1 if dy < 0 else 0
            self.facing = (fx, fy)

        new_x = self.x + dx
        new_y = self.y + dy
        test_rect = pygame.Rect(new_x + 5, new_y + 5, TILE - 10, TILE - 10)

        corners = [
            (test_rect.left, test_rect.top),
            (test_rect.right - 1, test_rect.top),
            (test_rect.left, test_rect.bottom - 1),
            (test_rect.right - 1, test_rect.bottom - 1),
        ]
        for (px, py) in corners:
            row, col = px_to_grid(px, py)
            if grid.is_solid(row, col):
                self.moving = False
                return False
            for bomb in bombs:
                if bomb.armed and bomb.row == row and bomb.col == col:
                    self.moving = False
                    return False

        self.x, self.y = new_x, new_y
        if dx or dy:
            self.moving = True
            self.walk_phase += 0.35
        else:
            self.moving = False
        return True


def _draw_bomber(surface, cx, cy, facing, walk_phase, moving, body, body_dark, antenna):
    """Desenha um personagem 'bomber' arredondado (jogador), estilo retrô."""
    r = TILE // 2 - 3
    bob = 1 if (moving and int(walk_phase * 2) % 2 == 0) else 0
    cy -= bob

    # sombra
    shadow = pygame.Surface((r * 2, r // 2), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
    surface.blit(shadow, (cx - r, cy + r - 2))

    fx, fy = facing
    step = math.sin(walk_phase) * 3 if moving else 0

    # pés
    foot_r = 4
    pygame.draw.ellipse(surface, body_dark, (cx - r + 4, cy + r - 6 + step, foot_r * 2, foot_r))
    pygame.draw.ellipse(surface, body_dark, (cx + r - 4 - foot_r * 2, cy + r - 6 - step, foot_r * 2, foot_r))

    # antena
    pygame.draw.line(surface, body_dark, (cx, cy - r + 2), (cx, cy - r - 6), 2)
    pygame.draw.circle(surface, antenna, (cx, cy - r - 7), 3)

    # corpo
    pygame.draw.circle(surface, body_dark, (cx, cy), r)
    pygame.draw.circle(surface, body, (cx, cy), r - 2)

    # mãos
    pygame.draw.circle(surface, PLAYER_FACE, (cx - r + 2, cy + 2), 4)
    pygame.draw.circle(surface, PLAYER_FACE, (cx + r - 2, cy + 2), 4)

    # rosto
    face_rect = pygame.Rect(0, 0, r * 1.5, r * 1.1)
    face_rect.center = (cx, cy + 1)
    pygame.draw.ellipse(surface, PLAYER_FACE, face_rect)

    eye_dx = 3 * fx
    eye_dy = 2 * fy
    eye_y = cy - 1 + eye_dy
    pygame.draw.circle(surface, (30, 30, 34), (cx - 5 + eye_dx, eye_y), 2)
    pygame.draw.circle(surface, (30, 30, 34), (cx + 5 + eye_dx, eye_y), 2)


class Player(Entity):
    def __init__(self, row, col):
        super().__init__(row, col, PLAYER_SPEED)
        self.lives = 3
        self.score = 0
        self.bomb_range = 2
        self.max_bombs = 1
        self.active_bombs = 0
        self.invuln_until = 0
        self.spawn = (row, col)

    def respawn(self):
        self.x, self.y = grid_to_px(*self.spawn)
        self.invuln_until = pygame.time.get_ticks() + RESPAWN_INVULN_MS

    def invulnerable(self):
        return pygame.time.get_ticks() < self.invuln_until

    def draw(self, surface):
        if self.invulnerable() and (pygame.time.get_ticks() // 100) % 2 == 0:
            return
        cx = int(self.x + TILE / 2)
        cy = int(self.y + TILE / 2)
        _draw_bomber(
            surface, cx, cy, self.facing, self.walk_phase, self.moving,
            PLAYER_BODY, PLAYER_BODY_DARK, PLAYER_ANTENNA,
        )


class Enemy(Entity):
    def __init__(self, row, col, palette_index=0):
        super().__init__(row, col, ENEMY_SPEED)
        self.dir = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        self.change_dir_at = 0
        self.body, self.body_dark = ENEMY_PALETTE[palette_index % len(ENEMY_PALETTE)]
        self.horned = palette_index % 2 == 1

    def update(self, grid, bombs):
        now = pygame.time.get_ticks()
        if now >= self.change_dir_at:
            self.dir = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (0, 0)])
            self.change_dir_at = now + random.randint(400, 1200)

        dx, dy = self.dir
        moved = self.try_move(dx * self.speed, dy * self.speed, grid, bombs)
        if not moved:
            self.change_dir_at = 0
        if dx or dy:
            self.walk_phase += 0.3

    def draw(self, surface):
        cx = int(self.x + TILE / 2)
        cy = int(self.y + TILE / 2)
        r = TILE // 2 - 6
        bob = abs(math.sin(self.walk_phase)) * 2

        shadow = pygame.Surface((r * 2, r // 2), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
        surface.blit(shadow, (cx - r, cy + r - 1))

        body_rect = pygame.Rect(0, 0, r * 2, r * 1.7)
        body_rect.center = (cx, cy - bob)

        if self.horned:
            pygame.draw.polygon(surface, self.body_dark, [
                (cx - r + 4, body_rect.top + 4), (cx - r + 2, body_rect.top - 6), (cx - r + 9, body_rect.top + 2),
            ])
            pygame.draw.polygon(surface, self.body_dark, [
                (cx + r - 4, body_rect.top + 4), (cx + r - 2, body_rect.top - 6), (cx + r - 9, body_rect.top + 2),
            ])

        pygame.draw.ellipse(surface, self.body_dark, body_rect.inflate(4, 4))
        pygame.draw.ellipse(surface, self.body, body_rect)

        # pezinhos
        foot_y = body_rect.bottom - 4
        pygame.draw.ellipse(surface, self.body_dark, (cx - r + 3, foot_y, 8, 5))
        pygame.draw.ellipse(surface, self.body_dark, (cx + r - 11, foot_y, 8, 5))

        # olhos
        eye_y = body_rect.centery - 2
        for ex in (cx - 6, cx + 6):
            pygame.draw.circle(surface, (250, 250, 250), (ex, eye_y), 5)
            pygame.draw.circle(surface, (20, 20, 20), (ex, eye_y), 2)


class Bomb:
    def __init__(self, row, col, bomb_range, owner):
        self.row = row
        self.col = col
        self.range = bomb_range
        self.owner = owner
        self.placed_at = pygame.time.get_ticks()
        self.armed = False

    def should_explode(self):
        return pygame.time.get_ticks() - self.placed_at >= BOMB_TIMER_MS

    def draw(self, surface):
        now = pygame.time.get_ticks()
        elapsed = now - self.placed_at
        frac = min(1.0, elapsed / BOMB_TIMER_MS)
        period = max(60, 220 - int(160 * frac))
        phase = (now % period) / period
        scale = 1 + 0.1 * math.sin(phase * 2 * math.pi)

        x, y = grid_to_px(self.row, self.col)
        cx, cy = x + TILE // 2, y + TILE // 2
        base_r = TILE // 2 - 9
        r = int(base_r * scale)

        color = COLOR_BOMB
        if frac > 0.7:
            color = (60, 24, 24) if int(phase * 2) % 2 == 0 else COLOR_BOMB

        pygame.draw.circle(surface, color, (cx, cy), r)
        pygame.draw.circle(surface, COLOR_BOMB_HILITE, (cx - r // 3, cy - r // 3), max(2, r // 4))

        fuse_top = (cx + 2, cy - base_r)
        fuse_end = (cx + 6, cy - base_r - 8)
        pygame.draw.line(surface, COLOR_FUSE, fuse_top, fuse_end, 2)
        spark_r = 3 + (1 if int(now / 90) % 2 == 0 else 0)
        pygame.draw.circle(surface, COLOR_SPARK, fuse_end, spark_r)


class Explosion:
    """Guarda as células afetadas com um 'tipo' (centro/meio/ponta) para desenhar como cruz de fogo."""

    def __init__(self, tiles):
        self.tiles = tiles  # lista de (row, col, kind)
        self.created_at = pygame.time.get_ticks()

    def coords(self):
        return {(r, c) for (r, c, _kind) in self.tiles}

    def is_done(self):
        return pygame.time.get_ticks() - self.created_at >= EXPLOSION_MS

    def draw(self, surface):
        pulse = 1 + 0.06 * math.sin(pygame.time.get_ticks() / 45)
        for (r, c, kind) in self.tiles:
            x, y = grid_to_px(r, c)
            rect = pygame.Rect(x, y, TILE, TILE)
            self._draw_tile(surface, rect, kind, pulse)

    @staticmethod
    def _draw_tile(surface, rect, kind, pulse):
        cx, cy = rect.center
        w = int(rect.width * pulse)

        if kind == "center":
            bar_th = int(w * 0.55)
            horiz = pygame.Rect(0, 0, w, bar_th)
            horiz.center = (cx, cy)
            vert = pygame.Rect(0, 0, bar_th, w)
            vert.center = (cx, cy)
            pygame.draw.rect(surface, COLOR_FIRE_OUTER, horiz, border_radius=bar_th // 2)
            pygame.draw.rect(surface, COLOR_FIRE_OUTER, vert, border_radius=bar_th // 2)
            pygame.draw.circle(surface, COLOR_FIRE_MID, (cx, cy), int(w * 0.32))
            pygame.draw.circle(surface, COLOR_FIRE_CORE, (cx, cy), int(w * 0.16))
            return

        vertical = kind.endswith("up") or kind.endswith("down")
        is_end = kind.startswith("end")
        bar_th = int(w * 0.5)

        if vertical:
            bar = pygame.Rect(0, 0, bar_th, w)
        else:
            bar = pygame.Rect(0, 0, w, bar_th)
        bar.center = (cx, cy)
        pygame.draw.rect(surface, COLOR_FIRE_OUTER, bar, border_radius=bar_th // 2)

        inner_th = int(bar_th * 0.55)
        if vertical:
            inner = pygame.Rect(0, 0, inner_th, w)
        else:
            inner = pygame.Rect(0, 0, w, inner_th)
        inner.center = (cx, cy)
        pygame.draw.rect(surface, COLOR_FIRE_MID, inner, border_radius=inner_th // 2)

        if is_end:
            tip_offset = bar_th * 0.35
            tips = {
                "end-up": (cx, rect.top + tip_offset),
                "end-down": (cx, rect.bottom - tip_offset),
                "end-left": (rect.left + tip_offset, cy),
                "end-right": (rect.right - tip_offset, cy),
            }
            tip = tips[kind]
            pygame.draw.circle(surface, COLOR_FIRE_CORE, (int(tip[0]), int(tip[1])), int(bar_th * 0.38))


class PowerUp:
    KIND_RANGE = "range"
    KIND_BOMB = "bomb"
    KIND_SPEED = "speed"

    def __init__(self, row, col, kind):
        self.row = row
        self.col = col
        self.kind = kind

    def draw(self, surface):
        x, y = grid_to_px(self.row, self.col)
        cx, cy = x + TILE // 2, y + TILE // 2
        bob = math.sin(pygame.time.get_ticks() / 220 + self.col) * 2
        cy = int(cy + bob)

        badge = pygame.Rect(0, 0, TILE - 12, TILE - 12)
        badge.center = (cx, cy)

        if self.kind == self.KIND_RANGE:
            bg, border = COLOR_POWER_RANGE_BG, (255, 220, 150)
        elif self.kind == self.KIND_SPEED:
            bg, border = COLOR_POWER_SPEED_BG, (210, 240, 255)
        else:
            bg, border = COLOR_POWER_BOMB_BG, (200, 200, 210)

        pygame.draw.rect(surface, bg, badge, border_radius=6)
        pygame.draw.rect(surface, border, badge, 2, border_radius=6)

        if self.kind == self.KIND_RANGE:
            pygame.draw.polygon(surface, COLOR_FIRE_CORE, [
                (cx, cy - 7), (cx - 5, cy + 2), (cx - 2, cy + 2),
                (cx - 4, cy + 7), (cx + 5, cy - 1), (cx + 1, cy - 1),
            ])
        elif self.kind == self.KIND_SPEED:
            pygame.draw.polygon(surface, (255, 240, 120), [
                (cx - 2, cy - 8), (cx + 4, cy - 1), (cx, cy - 1),
                (cx + 3, cy + 8), (cx - 5, cy + 1), (cx - 1, cy + 1),
            ])
        else:
            pygame.draw.circle(surface, COLOR_BOMB, (cx, cy + 2), 6)
            pygame.draw.circle(surface, COLOR_BOMB_HILITE, (cx - 2, cy), 2)
            pygame.draw.line(surface, COLOR_FUSE, (cx + 2, cy - 4), (cx + 5, cy - 8), 2)


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Bomberman Mini")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 20, bold=True)
        self.big_font = pygame.font.SysFont("consolas", 44, bold=True)
        self.reset()

    def reset(self):
        corners = [(1, 1), (1, COLS - 2), (ROWS - 2, 1), (ROWS - 2, COLS - 2)]
        self.grid = Grid(corners)
        self.player = Player(1, 1)
        self.enemies = [Enemy(r, c, i) for i, (r, c) in enumerate(corners[1:])]
        self.bombs = []
        self.explosions = []
        self.powerups = []
        self.state = "playing"

    # -- bombas / explosões ---------------------------------------------
    def place_bomb(self):
        row, col = self.player.grid_pos()
        if any(b.row == row and b.col == col for b in self.bombs):
            return
        if self.player.active_bombs >= self.player.max_bombs:
            return
        bomb = Bomb(row, col, self.player.bomb_range, self.player)
        self.bombs.append(bomb)
        self.player.active_bombs += 1

    def explode_bomb(self, bomb):
        tiles = [(bomb.row, bomb.col, "center")]
        directions = [(-1, 0, "up"), (1, 0, "down"), (0, -1, "left"), (0, 1, "right")]

        for (dr, dc, name) in directions:
            for step in range(1, bomb.range + 1):
                r, c = bomb.row + dr * step, bomb.col + dc * step
                if r < 0 or c < 0 or r >= ROWS or c >= COLS:
                    break
                if self.grid.cells[r][c] == WALL:
                    break

                is_last = step == bomb.range
                if self.grid.cells[r][c] == BLOCK:
                    self.grid.destroy_block(r, c)
                    if random.random() < POWERUP_CHANCE:
                        kind = random.choice([PowerUp.KIND_RANGE, PowerUp.KIND_BOMB, PowerUp.KIND_SPEED])
                        self.powerups.append(PowerUp(r, c, kind))
                    is_last = True

                kind = f"end-{name}" if is_last else f"mid-{name}"
                tiles.append((r, c, kind))
                if is_last:
                    break

        self.explosions.append(Explosion(tiles))
        bomb.owner.active_bombs = max(0, bomb.owner.active_bombs - 1)

        # reação em cadeia: outras bombas na área explodem também
        affected = {(r, c) for (r, c, _k) in tiles}
        for other in list(self.bombs):
            if other is bomb:
                continue
            if (other.row, other.col) in affected and other in self.bombs:
                self.bombs.remove(other)
                self.explode_bomb(other)

    def update_bombs(self):
        for bomb in list(self.bombs):
            if not bomb.armed:
                bomb_rect = pygame.Rect(*grid_to_px(bomb.row, bomb.col), TILE, TILE)
                if not bomb_rect.colliderect(self.player.rect):
                    bomb.armed = True
            if bomb.should_explode():
                self.bombs.remove(bomb)
                self.explode_bomb(bomb)

        self.explosions = [e for e in self.explosions if not e.is_done()]

    def burning_tiles(self):
        tiles = set()
        for explosion in self.explosions:
            tiles.update(explosion.coords())
        return tiles

    # -- update principal --------------------------------------------------
    def handle_input(self, keys):
        dx = dy = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx = -self.player.speed
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx = self.player.speed
        elif keys[pygame.K_UP] or keys[pygame.K_w]:
            dy = -self.player.speed
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy = self.player.speed

        self.player.try_move(dx, dy, self.grid, self.bombs)

    def update(self):
        if self.state != "playing":
            return

        self.update_bombs()

        for enemy in self.enemies:
            enemy.update(self.grid, self.bombs)

        burning = self.burning_tiles()

        if not self.player.invulnerable():
            prow, pcol = self.player.grid_pos()
            if (prow, pcol) in burning:
                self.player_hit()

        for enemy in list(self.enemies):
            erow, ecol = enemy.grid_pos()
            if (erow, ecol) in burning:
                self.enemies.remove(enemy)
                self.player.score += 100

        self._collect_powerups()

        if not self.enemies:
            self.state = "win"
        elif self.player.lives <= 0:
            self.state = "lose"

    def _collect_powerups(self):
        prow, pcol = self.player.grid_pos()
        for powerup in list(self.powerups):
            if powerup.row == prow and powerup.col == pcol:
                if powerup.kind == PowerUp.KIND_RANGE:
                    self.player.bomb_range += 1
                elif powerup.kind == PowerUp.KIND_SPEED:
                    self.player.speed = min(PLAYER_MAX_SPEED, self.player.speed + 0.6)
                else:
                    self.player.max_bombs += 1
                self.powerups.remove(powerup)

    def player_hit(self):
        self.player.lives -= 1
        if self.player.lives > 0:
            self.player.respawn()

    # -- desenho -------------------------------------------------------
    def _draw_heart(self, x, y, size, filled):
        color = COLOR_HEART if filled else (70, 60, 66)
        r = size // 4
        pygame.draw.circle(self.screen, color, (x - r, y), r)
        pygame.draw.circle(self.screen, color, (x + r, y), r)
        pygame.draw.polygon(self.screen, color, [
            (x - size // 2, y), (x + size // 2, y), (x, y + size // 2 + 1),
        ])

    def draw_hud(self):
        pygame.draw.rect(self.screen, COLOR_HUD_BG, (0, 0, WIDTH, HUD_HEIGHT))
        pygame.draw.rect(self.screen, COLOR_HUD_ACCENT, (0, HUD_HEIGHT - 3, WIDTH, 3))

        for i in range(3):
            self._draw_heart(24 + i * 24, HUD_HEIGHT // 2 - 4, 16, i < self.player.lives)

        score_txt = self.font.render(f"{self.player.score:05d}", True, COLOR_TEXT)
        self.screen.blit(score_txt, (WIDTH // 2 - score_txt.get_width() // 2, 12))

        enemies_txt = self.font.render(f"x{len(self.enemies)}", True, COLOR_TEXT)
        self.screen.blit(enemies_txt, (WIDTH - enemies_txt.get_width() - 44, 20))
        pygame.draw.circle(self.screen, ENEMY_PALETTE[0][0], (WIDTH - 56, 30), 8)
        pygame.draw.circle(self.screen, (250, 250, 250), (WIDTH - 59, 28), 2)
        pygame.draw.circle(self.screen, (250, 250, 250), (WIDTH - 53, 28), 2)

    def draw_center_message(self, title, subtitle):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        self.screen.blit(overlay, (0, 0))

        title_surf = self.big_font.render(title, True, COLOR_TEXT)
        subtitle_surf = self.font.render(subtitle, True, COLOR_TEXT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20)))
        self.screen.blit(subtitle_surf, subtitle_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 30)))

    def draw(self):
        self.screen.fill(COLOR_BG)
        self.grid.draw(self.screen)

        for powerup in self.powerups:
            powerup.draw(self.screen)
        for bomb in self.bombs:
            bomb.draw(self.screen)
        for explosion in self.explosions:
            explosion.draw(self.screen)
        for enemy in self.enemies:
            enemy.draw(self.screen)
        self.player.draw(self.screen)

        self.draw_hud()

        if self.state == "win":
            self.draw_center_message("VOCE VENCEU!", "Pressione R para jogar novamente")
        elif self.state == "lose":
            self.draw_center_message("GAME OVER", "Pressione R para tentar novamente")

        pygame.display.flip()

    # -- loop principal --------------------------------------------------
    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()
                    if event.key == pygame.K_SPACE and self.state == "playing":
                        self.place_bomb()
                    if event.key == pygame.K_r and self.state != "playing":
                        self.reset()

            if self.state == "playing":
                keys = pygame.key.get_pressed()
                self.handle_input(keys)

            self.update()
            self.draw()
            self.clock.tick(FPS)


if __name__ == "__main__":
    Game().run()
