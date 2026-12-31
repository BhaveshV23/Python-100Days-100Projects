import random
import sys
import pygame

WIDTH, HEIGHT = 800, 600
FPS = 60

BG_COLOR = (12, 14, 24)
PLAYER_COLOR = (74, 222, 128)
LASER_COLOR = (250, 204, 21)
ENEMY_LASER_COLOR = (248, 113, 113)
SHIELD_COLOR = (56, 189, 248)
TEXT_COLOR = (243, 244, 246)

ENEMY_COLORS = [
    (244, 114, 182),  # Top row (highest points)
    (167, 139, 250),  # Middle rows
    (52, 211, 153),   # Bottom rows
]


class Bullet:
    def __init__(self, x: float, y: float, speed: float, color: tuple[int, int, int]):
        self.rect = pygame.Rect(x - 2, y, 5, 14)
        self.speed = speed
        self.color = color

    def update(self) -> None:
        self.rect.y += self.speed

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, self.color, self.rect)


class ShieldBlock:
    def __init__(self, x: int, y: int, size: int = 8):
        self.rect = pygame.Rect(x, y, size, size)
        self.alive = True


def create_shields() -> list[ShieldBlock]:
    blocks: list[ShieldBlock] = []
    bunker_xs = [120, 285, 450, 615]
    top_y = HEIGHT - 140
    # 5x4 grid per bunker with a small bottom arch cutout
    for bx in bunker_xs:
        for row in range(4):
            for col in range(6):
                if row == 3 and col in (2, 3):
                    continue
                blocks.append(ShieldBlock(bx + col * 10, top_y + row * 10, size=10))
    return blocks


def create_enemies(wave: int) -> list[dict]:
    enemies: list[dict] = []
    rows, cols = 5, 10
    start_x, start_y = 95, 75
    gap_x, gap_y = 60, 44
    base_points = [30, 20, 20, 10, 10]

    for r in range(rows):
        color = ENEMY_COLORS[0] if r == 0 else (ENEMY_COLORS[1] if r < 3 else ENEMY_COLORS[2])
        for c in range(cols):
            rect = pygame.Rect(start_x + c * gap_x, start_y + r * gap_y, 38, 26)
            enemies.append(
                {
                    "rect": rect,
                    "color": color,
                    "points": base_points[r] * wave,
                }
            )
    return enemies


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Space Invaders")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 22)
    big_font = pygame.font.SysFont("consolas", 48, bold=True)

    def reset_game():
        player = pygame.Rect(WIDTH // 2 - 24, HEIGHT - 58, 48, 22)
        return {
            "player": player,
            "lives": 3,
            "score": 0,
            "wave": 1,
            "player_bullets": [],
            "enemy_bullets": [],
            "enemies": create_enemies(1),
            "enemy_dir": 1,
            "enemy_speed": 1.1,
            "shields": create_shields(),
            "shoot_cooldown": 0,
            "enemy_fire_timer": 45,
            "game_over": False,
        }

    state = reset_game()

    while True:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and state["game_over"]:
                if event.key == pygame.K_r:
                    state = reset_game()

        keys = pygame.key.get_pressed()

        if not state["game_over"]:
            # Player movement
            player = state["player"]
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                player.x -= 6
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                player.x += 6
            player.clamp_ip(pygame.Rect(16, 0, WIDTH - 32, HEIGHT))

            # Player shooting
            if state["shoot_cooldown"] > 0:
                state["shoot_cooldown"] -= 1
            if (keys[pygame.K_SPACE] or keys[pygame.K_UP]) and state["shoot_cooldown"] == 0:
                state["player_bullets"].append(Bullet(player.centerx, player.top - 10, -9.5, LASER_COLOR))
                state["shoot_cooldown"] = 18

            # Update player bullets
            for b in state["player_bullets"][:]:
                b.update()
                if b.rect.bottom < 0:
                    state["player_bullets"].remove(b)
                    continue

                # Hit shield
                hit_shield = False
                for block in state["shields"]:
                    if block.alive and b.rect.colliderect(block.rect):
                        block.alive = False
                        hit_shield = True
                        break
                if hit_shield:
                    state["player_bullets"].remove(b)
                    continue

                # Hit enemy
                for enemy in state["enemies"][:]:
                    if b.rect.colliderect(enemy["rect"]):
                        state["enemies"].remove(enemy)
                        state["player_bullets"].remove(b)
                        state["score"] += enemy["points"]
                        break

            # Advance wave if all enemies cleared
            if not state["enemies"]:
                state["wave"] += 1
                state["enemies"] = create_enemies(state["wave"])
                state["enemy_bullets"].clear()
                state["enemy_speed"] = min(4.2, 1.1 + (state["wave"] - 1) * 0.45)

            # Enemy formation movement
            edge_hit = False
            speed = state["enemy_speed"] * state["enemy_dir"]
            for enemy in state["enemies"]:
                enemy["rect"].x += speed
                if enemy["rect"].right >= WIDTH - 16 or enemy["rect"].left <= 16:
                    edge_hit = True

            if edge_hit:
                state["enemy_dir"] *= -1
                for enemy in state["enemies"]:
                    enemy["rect"].y += 18
                    if enemy["rect"].bottom >= player.top - 8:
                        state["game_over"] = True

            # Enemy firing
            state["enemy_fire_timer"] -= 1
            if state["enemy_fire_timer"] <= 0 and state["enemies"]:
                shooter = random.choice(state["enemies"])
                state["enemy_bullets"].append(
                    Bullet(shooter["rect"].centerx, shooter["rect"].bottom + 4, 5.2 + state["wave"] * 0.35, ENEMY_LASER_COLOR)
                )
                state["enemy_fire_timer"] = max(22, 65 - state["wave"] * 6)

            # Update enemy bullets
            for b in state["enemy_bullets"][:]:
                b.update()
                if b.rect.top > HEIGHT:
                    state["enemy_bullets"].remove(b)
                    continue

                hit_shield = False
                for block in state["shields"]:
                    if block.alive and b.rect.colliderect(block.rect):
                        block.alive = False
                        hit_shield = True
                        break
                if hit_shield:
                    state["enemy_bullets"].remove(b)
                    continue

                if b.rect.colliderect(player):
                    state["enemy_bullets"].remove(b)
                    state["lives"] -= 1
                    player.centerx = WIDTH // 2
                    if state["lives"] <= 0:
                        state["game_over"] = True

        # --- Render ---
        screen.fill(BG_COLOR)

        # HUD
        hud = font.render(
            f"SCORE: {state['score']}   WAVE: {state['wave']}   LIVES: {state['lives']}",
            True,
            TEXT_COLOR,
        )
        screen.blit(hud, (18, 16))

        # Shields
        for block in state["shields"]:
            if block.alive:
                pygame.draw.rect(screen, SHIELD_COLOR, block.rect)

        # Player cannon
        p = state["player"]
        pygame.draw.rect(screen, PLAYER_COLOR, pygame.Rect(p.x, p.y + 8, p.width, p.height - 8))
        pygame.draw.rect(screen, PLAYER_COLOR, pygame.Rect(p.centerx - 5, p.y, 10, 10))

        # Enemies
        for enemy in state["enemies"]:
            r = enemy["rect"]
            pygame.draw.rect(screen, enemy["color"], r, border_radius=4)
            pygame.draw.rect(screen, BG_COLOR, pygame.Rect(r.x + 8, r.y + 8, 6, 6))
            pygame.draw.rect(screen, BG_COLOR, pygame.Rect(r.right - 14, r.y + 8, 6, 6))

        # Bullets
        for b in state["player_bullets"]:
            b.draw(screen)
        for b in state["enemy_bullets"]:
            b.draw(screen)

        if state["game_over"]:
            overlay = big_font.render("GAME OVER", True, (248, 113, 113))
            sub = font.render(f"Final Score: {state['score']}  —  Press R to Restart", True, TEXT_COLOR)
            screen.blit(overlay, overlay.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 24)))
            screen.blit(sub, sub.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 28)))

        pygame.display.flip()


if __name__ == "__main__":
    main()