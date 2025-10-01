


import pygame
import sys
import random

# ----------------------- Paramètres généraux -----------------------
WIDTH, HEIGHT = 420, 680
FPS = 60

# Oiseau
BIRD_X = 90
BIRD_RADIUS = 16
GRAVITY = 0.45
FLAP_VELOCITY = -7.0           # un peu plus doux pour éviter de heurter le tuyau du haut
MAX_DESCENT_SPEED = 10.0

# Tuyaux
PIPE_WIDTH = 70
GAP_MIN = 150                   # ouverture confortable
GAP_MAX = 190
PIPE_SPEED = 3.0
SPAWN_EVERY_MS = 1400

# Contrôleur Auto (réglages fins)
AUTO_AIM_LEAD = 0               # 0 = vise le centre exact du trou
AUTO_BUFFER = 6                 # marge autour du centre avant de battre
AUTO_MAX_FLAP_RATE = 130        # ms minimum entre deux battements

# Couleurs
BG = (20, 25, 35)
BIRD_COLOR = (255, 220, 90)
PIPE_COLOR = (64, 200, 120)
GROUND = (30, 35, 45)
TEXT = (230, 235, 240)
ACCENT = (120, 180, 255)

# ----------------------- Utilitaires -----------------------
def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v

# ----------------------- Classes -----------------------
class Bird:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vy = 0.0
        self.alive = True
        self.last_flap_ms = -9999

    def update(self):
        if not self.alive:
            return
        self.vy = clamp(self.vy + GRAVITY, -999, MAX_DESCENT_SPEED)
        self.y += self.vy

        # Limites écran
        if self.y < BIRD_RADIUS:
            self.y = BIRD_RADIUS
            self.vy = 0.0
        if self.y > HEIGHT - 120 - BIRD_RADIUS:  # sol visuel à 120px
            self.y = HEIGHT - 120 - BIRD_RADIUS
            self.alive = False

    def flap(self, now_ms):
        # Anti-spam pour lisser le contrôle auto
        if now_ms - self.last_flap_ms >= AUTO_MAX_FLAP_RATE:
            self.vy = FLAP_VELOCITY
            self.last_flap_ms = now_ms

    def manual_flap(self):
        self.vy = FLAP_VELOCITY

    def draw(self, surf):
        pygame.draw.circle(surf, BIRD_COLOR, (int(self.x), int(self.y)), BIRD_RADIUS)
        # petit bec
        pygame.draw.polygon(surf, (255, 170, 20), [
            (self.x + BIRD_RADIUS, self.y - 4),
            (self.x + BIRD_RADIUS + 10, self.y),
            (self.x + BIRD_RADIUS, self.y + 4)
        ])

class Pipe:
    def __init__(self, x):
        self.x = x
        gap = random.randint(GAP_MIN, GAP_MAX)
        margin = 80
        self.gap_center = random.randint(margin + gap//2, HEIGHT - 120 - margin - gap//2)
        self.gap = gap
        self.passed = False

    def update(self):
        self.x -= PIPE_SPEED

    def is_offscreen(self):
        return self.x + PIPE_WIDTH < 0

    def rects(self):
        top_rect = pygame.Rect(self.x, 0, PIPE_WIDTH, self.gap_center - self.gap//2)
        bot_rect = pygame.Rect(self.x, self.gap_center + self.gap//2, PIPE_WIDTH,
                               HEIGHT - 120 - (self.gap_center + self.gap//2))
        return top_rect, bot_rect

    def draw(self, surf):
        top_rect, bot_rect = self.rects()
        pygame.draw.rect(surf, PIPE_COLOR, top_rect, border_radius=6)
        pygame.draw.rect(surf, PIPE_COLOR, bot_rect, border_radius=6)

# ----------------------- Contrôleur automatique -----------------------
def auto_controller(bird: Bird, pipes, now_ms):
    """
    Stratégie :
      - Trouver le prochain tuyau à passer
      - Viser son centre (avec un éventuel 'lead')
      - Si l'oiseau est trop bas -> battre des ailes
    """
    target_y = HEIGHT * 0.5  # défaut si aucun tuyau
    next_pipe = None
    for p in pipes:
        if p.x + PIPE_WIDTH >= BIRD_X - 4:
            next_pipe = p
            break
    if next_pipe:
        target_y = next_pipe.gap_center - AUTO_AIM_LEAD

    lower_bound = target_y + AUTO_BUFFER
    if bird.y > lower_bound:
        bird.flap(now_ms)
    # sinon la gravité suffit

# ----------------------- Collision -----------------------
def check_collisions(bird: Bird, pipes):
    if not bird.alive:
        return True
    for p in pipes:
        top_rect, bot_rect = p.rects()
        point = pygame.Rect(0,0,1,1)
        point.center = (bird.x, bird.y)
        if top_rect.colliderect(point) or bot_rect.colliderect(point):
            bird.alive = False
            return True
    return False

# ----------------------- Rendu UI -----------------------
def draw_ground(screen):
    pygame.draw.rect(screen, GROUND, (0, HEIGHT-120, WIDTH, 120))
    pygame.draw.rect(screen, (40, 46, 58), (0, HEIGHT-120, WIDTH, 6))

def draw_text_center(screen, font, msg, y):
    surf = font.render(msg, True, TEXT)
    rect = surf.get_rect(center=(WIDTH//2, y))
    screen.blit(surf, rect)

# ----------------------- Boucle principale -----------------------
def main():
    pygame.init()
    pygame.display.set_caption("Flappy Bird - Auto / Manuel")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Montserrat,Arial", 26, bold=True)
    big = pygame.font.SysFont("Montserrat,Arial", 34, bold=True)
    small = pygame.font.SysFont("Montserrat,Arial", 18)

    # États
    mode = ""            # "auto" ou "manuel"
    in_menu = True
    score = 0
    best = 0

    bird = Bird(BIRD_X, HEIGHT//2)
    pipes = []

    SPAWN = pygame.USEREVENT + 1
    pygame.time.set_timer(SPAWN, SPAWN_EVERY_MS)

    running = True
    while running:
        dt = clock.tick(FPS)
        now = pygame.time.get_ticks()

        # ---- Events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

                if in_menu:
                    if event.key == pygame.K_a:
                        mode = "auto"
                    elif event.key == pygame.K_m:
                        mode = "manuel"
                    elif event.key == pygame.K_RETURN and mode:
                        # démarrer le jeu
                        in_menu = False
                        bird = Bird(BIRD_X, HEIGHT//2)
                        pipes.clear()
                        score = 0
                else:
                    # En jeu
                    if event.key == pygame.K_r:
                        # reset en gardant le mode
                        bird = Bird(BIRD_X, HEIGHT//2)
                        pipes.clear()
                        score = 0
                    elif event.key == pygame.K_SPACE and mode == "manuel" and bird.alive:
                        bird.manual_flap()

            elif event.type == SPAWN and not in_menu and bird.alive:
                pipes.append(Pipe(WIDTH + 40))

        # ---- Update
        if not in_menu:
            if bird.alive:
                if mode == "auto":
                    auto_controller(bird, pipes, now)
                bird.update()
                for p in list(pipes):
                    p.update()
                    if p.x + PIPE_WIDTH < bird.x and not p.passed:
                        p.passed = True
                        score += 1
                    if p.is_offscreen():
                        pipes.remove(p)
                check_collisions(bird, pipes)
            else:
                best = max(best, score)
                # redémarrage auto après que le premier tuyau sorte bien de l'écran
                if len(pipes) == 0 or (pipes and pipes[0].x < -PIPE_WIDTH*1.5):
                    bird = Bird(BIRD_X, HEIGHT//2)
                    pipes.clear()
                    score = 0

        # ---- Draw
        screen.fill(BG)

        if in_menu:
            draw_text_center(screen, big, "Flappy Bird", 140)
            draw_text_center(screen, font, "Choisis le mode :", 220)
            draw_text_center(screen, font, "A  Auto", 270)
            draw_text_center(screen, font, "M  Manuel", 310)
            draw_text_center(screen, small, "Entrée pour démarrer", 360)
            if mode:
                pick = f"Mode sélectionné : {mode.upper()}"
                draw_text_center(screen, small, pick, 400)
        else:
            draw_ground(screen)
            for p in pipes:
                p.draw(screen)
            bird.draw(screen)

            # HUD
            s = font.render(f"Score: {score}", True, TEXT)
            screen.blit(s, (16, 14))
            b = small.render(f"Meilleur: {best}", True, TEXT)
            screen.blit(b, (18, 48))
            mode_txt = small.render(f"Mode: {mode.upper()}  |  R: Reset  ESC: Quitter", True, ACCENT)
            screen.blit(mode_txt, (16, HEIGHT - 30))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()