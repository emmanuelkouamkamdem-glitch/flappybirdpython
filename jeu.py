import math
import random
import sys
from dataclasses import dataclass
from typing import List, Tuple

import pygame

# ---------------------------
# Config
# ---------------------------
WIDTH, HEIGHT = 420, 640
FPS = 60
GROUND_H = 90

PIPE_WIDTH = 70
PIPE_GAP = 170
PIPE_MIN_Y = 90
PIPE_SPAWN_MS = 1350

GRAVITY = 0.38
FLAP_VELOCITY = -7.5
MAX_FALL_SPEED = 12.0

BIRD_X = 100
BIRD_RADIUS = 16

# Colors
SKY = (140, 200, 250)
GRASS = (90, 200, 120)
DIRT = (180, 120, 80)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
PIPE_GREEN = (60, 200, 90)
PIPE_DARK = (35, 120, 60)
YELLOW = (255, 215, 0)
ORANGE = (255, 165, 0)

# ---------------------------
# Data models
# ---------------------------
@dataclass
class Pipe:
    x: float
    gap_y: float  # y-center of the gap
    passed: bool = False

    def rects(self) -> Tuple[pygame.Rect, pygame.Rect]:
        top_rect = pygame.Rect(self.x, 0, PIPE_WIDTH, max(0, int(self.gap_y - PIPE_GAP / 2)))
        bottom_rect = pygame.Rect(self.x, int(self.gap_y + PIPE_GAP / 2), PIPE_WIDTH, HEIGHT - GROUND_H - int(self.gap_y + PIPE_GAP / 2))
        return top_rect, bottom_rect


@dataclass
class Bird:
    x: float = BIRD_X
    y: float = HEIGHT / 2
    vy: float = 0.0

    def flap(self):
        self.vy = FLAP_VELOCITY

    def update(self):
        self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
        self.y += self.vy

    def circle(self) -> Tuple[int, int, int]:
        return int(self.x), int(self.y), BIRD_RADIUS


# ---------------------------
# Utility
# ---------------------------
def circle_rect_collision(cx: float, cy: float, radius: float, rect: pygame.Rect) -> bool:
    """Circle-rectangle collision."""
    closest_x = max(rect.left, min(cx, rect.right))
    closest_y = max(rect.top, min(cy, rect.bottom))
    dx = cx - closest_x
    dy = cy - closest_y
    return dx * dx + dy * dy <= radius * radius


def draw_text(surface, text, size, x, y, color=WHITE, center=True, font_name=None):
    font = pygame.font.SysFont(font_name, size, bold=True)
    render = font.render(text, True, color)
    rect = render.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    surface.blit(render, rect)


# ---------------------------
# Game
# ---------------------------
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Flappy Bird — Pygame (No Assets)")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.reset()

        self.spawn_event = pygame.USEREVENT + 1
        pygame.time.set_timer(self.spawn_event, PIPE_SPAWN_MS)

    def reset(self):
        self.bird = Bird()
        self.pipes: List[Pipe] = []
        self.scroll = 0.0
        self.score = 0
        self.best = getattr(self, "best", 0)
        self.game_over = False
        self.started = False

    def spawn_pipe(self):
        gap_center = random.randint(PIPE_MIN_Y + PIPE_GAP // 2, HEIGHT - GROUND_H - PIPE_MIN_Y - PIPE_GAP // 2)
        self.pipes.append(Pipe(x=WIDTH + 20, gap_y=gap_center))

    def handle_input(self, event):
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()
            if event.key in (pygame.K_SPACE, pygame.K_UP):
                if not self.game_over:
                    self.started = True
                    self.bird.flap()
                else:
                    # Space to restart too
                    self.reset()
            if event.key == pygame.K_r and self.game_over:
                self.reset()

        if event.type == pygame.MOUSEBUTTONDOWN:
            if not self.game_over:
                self.started = True
                self.bird.flap()
            else:
                self.reset()

        if event.type == self.spawn_event and not self.game_over and self.started:
            self.spawn_pipe()

    def update(self):
        if self.game_over or not self.started:
            return

        # Update bird
        self.bird.update()

        # Scroll pipes
        for p in self.pipes:
            p.x -= 2.8

        # Remove off-screen pipes
        self.pipes = [p for p in self.pipes if p.x + PIPE_WIDTH > -40]

        # Score
        for p in self.pipes:
            if not p.passed and p.x + PIPE_WIDTH < self.bird.x:
                p.passed = True
                self.score += 1
                self.best = max(self.best, self.score)

        # Collisions
        bird_x, bird_y, r = self.bird.circle()
        if bird_y - r <= 0:
            self.game_over = True

        if bird_y + r >= HEIGHT - GROUND_H:
            self.game_over = True

        for p in self.pipes:
            top_rect, bottom_rect = p.rects()
            if circle_rect_collision(bird_x, bird_y, r, top_rect) or circle_rect_collision(bird_x, bird_y, r, bottom_rect):
                self.game_over = True
                break

    def draw_background(self):
        # Sky
        self.screen.fill(SKY)

        # Simple parallax "hills"
        for i in range(6):
            hill_x = (i * 140 - (pygame.time.get_ticks() * 0.06) % 140)
            pygame.draw.ellipse(self.screen, (120, 190, 240), (hill_x, HEIGHT - GROUND_H - 80, 220, 90))

    def draw_pipes(self):
        for p in self.pipes:
            top_rect, bottom_rect = p.rects()

            # Pipes
            pygame.draw.rect(self.screen, PIPE_GREEN, top_rect, border_radius=8)
            pygame.draw.rect(self.screen, PIPE_GREEN, bottom_rect, border_radius=8)

            # Pipe lips
            lip_h = 10
            top_lip = pygame.Rect(top_rect.left - 6, top_rect.bottom - lip_h, top_rect.width + 12, lip_h)
            bot_lip = pygame.Rect(bottom_rect.left - 6, bottom_rect.top, bottom_rect.width + 12, lip_h)
            pygame.draw.rect(self.screen, PIPE_DARK, top_lip, border_radius=6)
            pygame.draw.rect(self.screen, PIPE_DARK, bot_lip, border_radius=6)

    def draw_ground(self):
        ground_rect = pygame.Rect(0, HEIGHT - GROUND_H, WIDTH, GROUND_H)
        pygame.draw.rect(self.screen, DIRT, ground_rect)
        # grass strip
        pygame.draw.rect(self.screen, GRASS, (0, HEIGHT - GROUND_H, WIDTH, 20))
        # dashed line
        for x in range(0, WIDTH, 26):
            pygame.draw.rect(self.screen, (255, 255, 255, 160), (x, HEIGHT - 50, 14, 3))

    def draw_bird(self):
        x, y, r = self.bird.circle()

        # Body
        pygame.draw.circle(self.screen, YELLOW, (x, y), r)
        # Belly
        pygame.draw.circle(self.screen, (255, 255, 180), (x - 4, y + 4), int(r * 0.7))

        # Wing (simple flapping animation tied to velocity)
        wing_offset = int(max(-6, min(6, -self.bird.vy * 0.8)))
        wing_rect = pygame.Rect(x - r, y + wing_offset, int(r * 1.2), int(r * 0.5))
        pygame.draw.ellipse(self.screen, ORANGE, wing_rect)

        # Eye
        eye_r = max(3, int(r * 0.22))
        pygame.draw.circle(self.screen, WHITE, (x + 5, y - 4), eye_r + 1)
        pygame.draw.circle(self.screen, BLACK, (x + 5, y - 4), eye_r)

        # Beak
        beak = [(x + r - 2, y - 2), (x + r + 14, y + 2), (x + r - 2, y + 6)]
        pygame.draw.polygon(self.screen, ORANGE, beak)

        # Rotation "tilt" based on vertical velocity
        # (Just a small line to hint angle)
        tilt = max(-25, min(70, -self.bird.vy * 5))
        length = 18
        ang = math.radians(tilt)
        x2 = x + int(math.cos(ang) * length)
        y2 = y - int(math.sin(ang) * length)
        pygame.draw.line(self.screen, BLACK, (x, y), (x2, y2), 2)

    def draw_ui(self):
        # Score
        draw_text(self.screen, str(self.score), 40, WIDTH // 2, 60, color=WHITE)

        if not self.started and not self.game_over:
            draw_text(self.screen, "Press SPACE or Click", 22, WIDTH // 2, HEIGHT // 2 - 8, color=WHITE)
            draw_text(self.screen, "to start & flap", 18, WIDTH // 2, HEIGHT // 2 + 22, color=WHITE)

        if self.game_over:
            s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            s.fill((0, 0, 0, 130))
            self.screen.blit(s, (0, 0))

            draw_text(self.screen, "Game Over", 44, WIDTH // 2, HEIGHT // 2 - 80, color=WHITE)
            draw_text(self.screen, f"Score: {self.score}", 28, WIDTH // 2, HEIGHT // 2 - 30, color=WHITE)
            draw_text(self.screen, f"Best: {self.best}", 22, WIDTH // 2, HEIGHT // 2 + 2, color=WHITE)
            draw_text(self.screen, "Press R or SPACE to restart", 18, WIDTH // 2, HEIGHT // 2 + 46, color=WHITE)

        # Footer
        draw_text(self.screen, "ESC to quit", 14, 10, HEIGHT - 20, color=WHITE, center=False)

    def draw(self):
        self.draw_background()
        self.draw_pipes()
        self.draw_ground()
        self.draw_bird()
        self.draw_ui()

    def run(self):
        while True:
            for event in pygame.event.get():
                self.handle_input(event)

            self.update()
            self.draw()

            pygame.display.flip()
            self.clock.tick(FPS)


if __name__ == "__main__":
    Game().run()