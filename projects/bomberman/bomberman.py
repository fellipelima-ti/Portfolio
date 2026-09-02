"""
Bomberman Mini - uma pequena réplica do clássico Bomberman feita em Python/Pygame.

Controles:
    Setas / WASD - mover
    Espaço       - plantar bomba
    R            - reiniciar (após vitória ou derrota)
    ESC          - sair
"""

import random
import sys

import pygame

# ----------------------------------------------------------------------------
# Configurações gerais
# ----------------------------------------------------------------------------
TILE = 40
COLS = 15
ROWS = 13
HUD_HEIGHT = 56
WIDTH = COLS * TILE
HEIGHT = ROWS * TILE + HUD_HEIGHT
FPS = 60

PLAYER_SPEED = 3
ENEMY_SPEED = 1.4

BOMB_TIMER_MS = 2000
EXPLOSION_MS = 400
RESPAWN_INVULN_MS = 1500

BLOCK_DENSITY = 0.65
POWERUP_CHANCE = 0.25

EMPTY, WALL, BLOCK = "empty", "wall", "block"

COLOR_BG = (24, 26, 38)
COLOR_FLOOR = (40, 43, 61)
COLOR_WALL = (70, 74, 96)
COLOR_BLOCK = (140, 96, 60)
COLOR_PLAYER = (72, 199, 142)
COLOR_ENEMY = (214, 69, 90)
COLOR_BOMB = (30, 30, 34)
COLOR_FUSE = (240, 200, 60)
COLOR_FIRE = (255, 140, 40)
COLOR_HUD_BG = (16, 17, 26)
COLOR_TEXT = (235, 235, 240)
COLOR_POWER_RANGE = (250, 210, 60)
COLOR_POWER_BOMB = (90, 170, 250)


def grid_to_px(row, col):
    return col * TILE, row * TILE + HUD_HEIGHT


def px_to_grid(x, y):
    return int((y - HUD_HEIGHT) // TILE), int(x // TILE)


class Grid:
    """Mapa do jogo: paredes fixas nas bordas/pilares e blocos destrutíveis aleatórios."""

    def __init__(self, safe_corners):
        self.cells = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
        self._build_walls()
        self._build_blocks(safe_corners)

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
                rect = pygame.Rect(x, y, TILE, TILE)
                pygame.draw.rect(surface, COLOR_FLOOR, rect)
                cell = self.cells[r][c]
                if cell == WALL:
                    pygame.draw.rect(surface, COLOR_WALL, rect)
                elif cell == BLOCK:
                    inner = rect.inflate(-4, -4)
                    pygame.draw.rect(surface, COLOR_BLOCK, inner, border_radius=4)


class Entity:
    """Base para Player/Enemy: posição em pixels + colisão contra o grid."""

    def __init__(self, row, col, radius, speed):
        self.x, self.y = grid_to_px(row, col)
        self.radius = radius
        self.speed = speed
        self.alive = True

    @property
    def rect(self):
        size = TILE - 10
        return pygame.Rect(self.x + 5, self.y + 5, size, size)

    def grid_pos(self):
        cx = self.x + TILE / 2
        cy = self.y + TILE / 2
        return px_to_grid(cx, cy)

    def try_move(self, dx, dy, grid, bombs):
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
                return False
            for bomb in bombs:
                if bomb.armed and bomb.row == row and bomb.col == col:
                    return False
        self.x, self.y = new_x, new_y
        return True


class Player(Entity):
    def __init__(self, row, col):
        super().__init__(row, col, TILE // 2 - 5, PLAYER_SPEED)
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
        pygame.draw.circle(surface, COLOR_PLAYER, (cx, cy), self.radius)
        pygame.draw.circle(surface, (20, 90, 60), (cx, cy), self.radius, 2)


class Enemy(Entity):
    def __init__(self, row, col):
        super().__init__(row, col, TILE // 2 - 8, ENEMY_SPEED)
        self.dir = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)])
        self.change_dir_at = 0

    def update(self, grid, bombs):
        now = pygame.time.get_ticks()
        if now >= self.change_dir_at:
            self.dir = random.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (0, 0)])
            self.change_dir_at = now + random.randint(400, 1200)

        dx, dy = self.dir
        moved = self.try_move(dx * self.speed, dy * self.speed, grid, bombs)
        if not moved:
            self.change_dir_at = 0

    def draw(self, surface):
        cx = int(self.x + TILE / 2)
        cy = int(self.y + TILE / 2)
        pygame.draw.circle(surface, COLOR_ENEMY, (cx, cy), self.radius)
        pygame.draw.circle(surface, (90, 20, 30), (cx, cy), self.radius, 2)
        eye_off = 5
        pygame.draw.circle(surface, (255, 255, 255), (cx - eye_off, cy - 2), 3)
        pygame.draw.circle(surface, (255, 255, 255), (cx + eye_off, cy - 2), 3)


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
        x, y = grid_to_px(self.row, self.col)
        cx, cy = x + TILE // 2, y + TILE // 2
        pulse = 3 if (pygame.time.get_ticks() // 200) % 2 == 0 else 0
        pygame.draw.circle(surface, COLOR_BOMB, (cx, cy), TILE // 2 - 8 + pulse)
        pygame.draw.line(surface, COLOR_FUSE, (cx, cy - TILE // 2 + 6), (cx + 4, cy - TILE // 2 - 2), 2)


class Explosion:
    def __init__(self, tiles):
        self.tiles = tiles
        self.created_at = pygame.time.get_ticks()

    def is_done(self):
        return pygame.time.get_ticks() - self.created_at >= EXPLOSION_MS

    def draw(self, surface):
        for (r, c) in self.tiles:
            x, y = grid_to_px(r, c)
            rect = pygame.Rect(x + 3, y + 3, TILE - 6, TILE - 6)
            pygame.draw.rect(surface, COLOR_FIRE, rect, border_radius=6)


class PowerUp:
    KIND_RANGE = "range"
    KIND_BOMB = "bomb"

    def __init__(self, row, col, kind):
        self.row = row
        self.col = col
        self.kind = kind

    def draw(self, surface):
        x, y = grid_to_px(self.row, self.col)
        cx, cy = x + TILE // 2, y + TILE // 2
        color = COLOR_POWER_RANGE if self.kind == self.KIND_RANGE else COLOR_POWER_BOMB
        pygame.draw.circle(surface, color, (cx, cy), TILE // 2 - 12)
        pygame.draw.circle(surface, (10, 10, 10), (cx, cy), TILE // 2 - 12, 2)


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Bomberman Mini")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 22, bold=True)
        self.big_font = pygame.font.SysFont("consolas", 44, bold=True)
        self.reset()

    def reset(self):
        corners = [(1, 1), (1, COLS - 2), (ROWS - 2, 1), (ROWS - 2, COLS - 2)]
        self.grid = Grid(corners)
        self.player = Player(1, 1)
        self.enemies = [Enemy(r, c) for (r, c) in corners[1:]]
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
        tiles = [(bomb.row, bomb.col)]
        for (dr, dc) in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            for step in range(1, bomb.range + 1):
                r, c = bomb.row + dr * step, bomb.col + dc * step
                if r < 0 or c < 0 or r >= ROWS or c >= COLS:
                    break
                if self.grid.cells[r][c] == WALL:
                    break
                tiles.append((r, c))
                if self.grid.cells[r][c] == BLOCK:
                    self.grid.destroy_block(r, c)
                    if random.random() < POWERUP_CHANCE:
                        kind = random.choice([PowerUp.KIND_RANGE, PowerUp.KIND_BOMB])
                        self.powerups.append(PowerUp(r, c, kind))
                    break

        self.explosions.append(Explosion(tiles))
        bomb.owner.active_bombs = max(0, bomb.owner.active_bombs - 1)

        # reação em cadeia: outras bombas na área explodem também
        for other in list(self.bombs):
            if other is bomb:
                continue
            if (other.row, other.col) in tiles and other in self.bombs:
                self.bombs.remove(other)
                self.explode_bomb(other)

    def update_bombs(self):
        for bomb in list(self.bombs):
            prow, pcol = self.player.grid_pos()
            if not bomb.armed and (prow, pcol) != (bomb.row, bomb.col):
                bomb.armed = True
            if bomb.should_explode():
                self.bombs.remove(bomb)
                self.explode_bomb(bomb)

        self.explosions = [e for e in self.explosions if not e.is_done()]

    def burning_tiles(self):
        tiles = set()
        for explosion in self.explosions:
            tiles.update(explosion.tiles)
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

        if dx or dy:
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
                else:
                    self.player.max_bombs += 1
                self.powerups.remove(powerup)

    def player_hit(self):
        self.player.lives -= 1
        if self.player.lives > 0:
            self.player.respawn()

    # -- desenho -------------------------------------------------------
    def draw_hud(self):
        pygame.draw.rect(self.screen, COLOR_HUD_BG, (0, 0, WIDTH, HUD_HEIGHT))
        lives_txt = self.font.render(f"Vidas: {self.player.lives}", True, COLOR_TEXT)
        score_txt = self.font.render(f"Pontos: {self.player.score}", True, COLOR_TEXT)
        enemies_txt = self.font.render(f"Inimigos: {len(self.enemies)}", True, COLOR_TEXT)
        self.screen.blit(lives_txt, (12, 16))
        self.screen.blit(score_txt, (150, 16))
        self.screen.blit(enemies_txt, (320, 16))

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
