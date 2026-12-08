
import pygame
import sys
import random

# --------------- Config ---------------
WIDTH, HEIGHT = 480, 720
FPS = 60

ROAD_MARGIN = 60
LANE_COUNT = 3
LANE_MARKER_HEIGHT = 40
LANE_MARKER_GAP = 30

BASE_TRAFFIC_SPEED = 3.0
BASE_SPAWN_INTERVAL = 900
DIFFICULTY_RAMP = 0.00012
BASE_TRAFFIC_SPEED_LIMIT = 20.0

PLAYER_SPEED = 280.0
PLAYER_WIDTH, PLAYER_HEIGHT = 50, 90

# Wider traffic cars
TRAFFIC_WIDTH, TRAFFIC_HEIGHT = 70, 90

# Colors
BG = (30, 30, 30)
ROAD = (50, 50, 50)
GRASS = (20, 90, 20)
LANE = (220, 220, 220)
PLAYER_COLOR = (70, 160, 255)
TRAFFIC_COLOR = (255, 90, 90)
HUD = (245, 245, 245)
HUD_DIM = (200, 200, 200)


# --------------- Helpers ---------------
def lane_x(lane_index):
    road_width = WIDTH - ROAD_MARGIN * 2
    lane_width = road_width / LANE_COUNT
    return ROAD_MARGIN + lane_width * (lane_index + 0.5)


def clamp(n, a, b):
    return max(a, min(b, n))


# --------------- Entities ---------------
class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(
            0, 0, PLAYER_WIDTH, PLAYER_HEIGHT
        )
        self.rect.centerx = x
        self.rect.centery = y

    def update(self, dt, keys, road_left, road_right):
        dx = dy = 0.0

        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= PLAYER_SPEED * dt
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += PLAYER_SPEED * dt
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= PLAYER_SPEED * dt
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += PLAYER_SPEED * dt

        self.rect.x += int(dx)
        self.rect.y += int(dy)

        self.rect.left = clamp(
            self.rect.left,
            road_left + 6,
            road_right - self.rect.width - 6
        )

        self.rect.top = clamp(
            self.rect.top,
            100,
            HEIGHT - self.rect.height - 20
        )

    def draw(self, surf):
        pygame.draw.rect(
            surf, PLAYER_COLOR, self.rect, border_radius=6
        )

        # Windshield
        w = self.rect.copy()
        w.height = int(self.rect.height * 0.25)
        w.y = self.rect.y + int(self.rect.height * 0.1)

        pygame.draw.rect(
            surf, (230, 230, 250), w, border_radius=6
        )


class TrafficCar:
    def __init__(self, lane_idx, y, speed):
        self.rect = pygame.Rect(
            0, 0, TRAFFIC_WIDTH, TRAFFIC_HEIGHT
        )
        self.rect.centerx = int(lane_x(lane_idx))
        self.rect.y = y
        self.speed = speed
        self.color = TRAFFIC_COLOR

    def update(self, dt):
        self.rect.y += int(self.speed * dt * 100)

    def draw(self, surf):
        pygame.draw.rect(
            surf, self.color, self.rect, border_radius=6
        )

        # Tail lights
        tl = pygame.Rect(
            self.rect.x + 6,
            self.rect.bottom - 12,
            12, 8
        )

        tr = pygame.Rect(
            self.rect.right - 18,
            self.rect.bottom - 12,
            12, 8
        )

        pygame.draw.rect(
            surf, (255, 40, 40), tl, border_radius=2
        )
        pygame.draw.rect(
            surf, (255, 40, 40), tr, border_radius=2
        )


# --------------- Game ---------------
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Pygame 2D Racing")

        self.screen = pygame.display.set_mode(
            (WIDTH, HEIGHT)
        )

        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 22)
        self.big_font = pygame.font.SysFont(
            "consolas", 42, bold=True
        )

        self.reset()

    def reset(self):
        self.road_left = ROAD_MARGIN
        self.road_right = WIDTH - ROAD_MARGIN

        self.player = Player(
            x=int(lane_x(LANE_COUNT // 2)),
            y=HEIGHT - 160
        )

        self.traffic = []

        self.running = True
        self.paused = False
        self.game_over = False

        self.score = 0.0
        self.elapsed_ms = 0
        self.spawn_timer = 0
        self.spawn_interval = BASE_SPAWN_INTERVAL
        self.base_speed = BASE_TRAFFIC_SPEED

    def spawn_traffic(self):
        lanes = list(range(LANE_COUNT))
        random.shuffle(lanes)

        for ln in lanes:
            lane_center = lane_x(ln)
            too_close = False

            for car in self.traffic:
                if (
                    abs(car.rect.centerx - lane_center) < 2
                    and car.rect.y < 120
                ):
                    too_close = True
                    break

            if not too_close:
                speed = self.base_speed + random.uniform(0.2, 1.4)

                car = TrafficCar(
                    ln,
                    y=-TRAFFIC_HEIGHT - random.randint(0, 40),
                    speed=speed
                )

                self.traffic.append(car)
                return

    def update(self, dt):
        if self.paused or self.game_over:
            return

        # Difficulty ramp
        elapsed = dt * 1000
        self.elapsed_ms += elapsed

        difficulty = 1.0 + self.elapsed_ms * DIFFICULTY_RAMP

        self.base_speed = min(
            BASE_TRAFFIC_SPEED * difficulty,
            BASE_TRAFFIC_SPEED_LIMIT
        )

        self.spawn_interval = max(
            300,
            int(BASE_SPAWN_INTERVAL / difficulty)
        )

        # Score
        self.score += (
            self.base_speed * 0.9
        ) * dt * 10

        # Player
        keys = pygame.key.get_pressed()

        self.player.update(
            dt,
            keys,
            self.road_left,
            self.road_right
        )

        # Traffic
        for car in self.traffic:
            car.update(dt)

        # Remove off-screen cars
        self.traffic = [
            car for car in self.traffic
            if car.rect.top < HEIGHT + 40
        ]

        # Spawn traffic
        self.spawn_timer += elapsed

        if self.spawn_timer >= self.spawn_interval:
            self.spawn_timer = 0
            self.spawn_traffic()

        # Collision detection with wider hitboxes
        player_hitbox = self.player.rect.inflate(-5, -5)

        for car in self.traffic:
            traffic_hitbox = car.rect.inflate(10, 0)

            if player_hitbox.colliderect(traffic_hitbox):
                self.game_over = True
                break

    def draw_road(self, surf):
        # Grass
        pygame.draw.rect(
            surf, GRASS,
            (0, 0, self.road_left, HEIGHT)
        )

        pygame.draw.rect(
            surf, GRASS,
            (
                self.road_right, 0,
                WIDTH - self.road_right, HEIGHT
            )
        )

        # Road
        pygame.draw.rect(
            surf, ROAD,
            (
                self.road_left, 0,
                self.road_right - self.road_left,
                HEIGHT
            )
        )

        # Lane markers
        offset = (
            pygame.time.get_ticks() // 10
        ) % (LANE_MARKER_HEIGHT + LANE_MARKER_GAP)

        road_width = self.road_right - self.road_left
        lane_width = road_width / LANE_COUNT

        for i in range(1, LANE_COUNT):
            x = int(self.road_left + lane_width * i)
            y = -offset

            while y < HEIGHT:
                pygame.draw.rect(
                    surf,
                    LANE,
                    (
                        x - 3, y,
                        6, LANE_MARKER_HEIGHT
                    ),
                    border_radius=3
                )

                y += LANE_MARKER_HEIGHT + LANE_MARKER_GAP

    def draw_hud(self, surf):
        # Score
        score_text = f"Score: {int(self.score):04d}"

        t = self.font.render(
            score_text, True, HUD
        )

        surf.blit(t, (16, 16))

        # Speed
        speed_text = f"Traffic speed: {self.base_speed:.1f}"

        d = self.font.render(
            speed_text, True, HUD_DIM
        )

        surf.blit(d, (16, 44))

        # Pause
        if self.paused:
            p = self.big_font.render(
                "PAUSED", True, (255, 255, 160)
            )

            surf.blit(
                p,
                (
                    WIDTH // 2 - p.get_width() // 2,
                    HEIGHT // 2 - p.get_height() // 2
                )
            )

        # Game over
        if self.game_over:
            go = self.big_font.render(
                "CRASHED!", True, (255, 150, 150)
            )

            info = self.font.render(
                "Press R to restart - Esc to quit",
                True, HUD
            )

            surf.blit(
                go,
                (
                    WIDTH // 2 - go.get_width() // 2,
                    HEIGHT // 2 - go.get_height() // 2
                )
            )

            surf.blit(
                info,
                (
                    WIDTH // 2 - info.get_width() // 2,
                    HEIGHT // 2 + 30
                )
            )

    def draw(self):
        self.screen.fill(BG)

        self.draw_road(self.screen)

        # Traffic
        for car in self.traffic:
            car.draw(self.screen)

        # Player
        self.player.draw(self.screen)

        # HUD
        self.draw_hud(self.screen)

        pygame.display.flip()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False

                elif (
                    event.key == pygame.K_p
                    and not self.game_over
                ):
                    self.paused = not self.paused

                elif (
                    event.key == pygame.K_r
                    and self.game_over
                ):
                    self.reset()

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0

            self.handle_events()
            self.update(dt)
            self.draw()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
