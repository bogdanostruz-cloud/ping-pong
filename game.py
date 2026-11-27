
from pygame import *
import random
import math
from array import array

WIDTH, HEIGHT = 800, 600

init()

try:
    mixer.init(frequency=22050, size=-16, channels=1)
except:
    pass

screen = display.set_mode((WIDTH, HEIGHT))
display.set_caption("NEON PONG - SOLO")
clock = time.Clock()

BLACK = (8, 10, 25)
WHITE = (240, 245, 255)
CYAN = (0, 230, 255)
PINK = (255, 40, 180)
PURPLE = (130, 50, 255)
YELLOW = (255, 220, 50)

font_win = font.Font(None, 65)
font_main = font.Font(None, 38)
font_small = font.Font(None, 25)
font_score = font.Font(None, 75)

def create_sound(freq, duration, volume=0.2):
    try:
        samples = array('h')
        rate = 22050

        for i in range(int(rate * duration)):
            t = i / rate
            wave = math.sin(2 * math.pi * freq * t)
            fade = min(1, i / 300, (rate * duration - i) / 500)
            samples.append(int(32767 * volume * wave * max(0, fade)))

        return mixer.Sound(buffer=samples.tobytes())
    except:
        return None

# Музика

try:
    notes = [220, 277, 330, 277, 196, 247, 294, 247]
    music_data = array('h')
    rate = 22050

    for note in notes:
        for i in range(int(rate * 0.5)):
            t = i / rate
            wave = math.sin(2 * math.pi * note * t)
            fade = min(1, i / 500, (rate * 0.5 - i) / 500)
            music_data.append(int(32767 * 0.06 * wave * max(0, fade)))

    music = mixer.Sound(buffer=music_data.tobytes())
    music.set_volume(0.3)
    music.play(-1)
except:
    pass

wall_sound = create_sound(500, 0.09)
platform_sound = create_sound(850, 0.12)
score_sound = create_sound(300, 0.3)

# Частинки фону

particles = []

for i in range(55):
    particles.append([
        random.randint(0, WIDTH),
        random.randint(0, HEIGHT),
        random.uniform(0.3, 1.2),
        random.randint(1, 3)
    ])

def draw_background():
    screen.fill(BLACK)

    for x in range(0, WIDTH, 50):
        draw.line(screen, (17, 22, 45), (x, 0), (x, HEIGHT), 1)

    for y in range(0, HEIGHT, 50):
        draw.line(screen, (17, 22, 45), (0, y), (WIDTH, y), 1)

    for p in particles:
        p[1] -= p[2]

        if p[1] < 0:
            p[1] = HEIGHT
            p[0] = random.randint(0, WIDTH)

        draw.circle(screen, (35, 100, 130),
                    (int(p[0]), int(p[1])), p[3])

    for y in range(0, HEIGHT, 30):
        draw.rect(screen, (50, 70, 110),
                  (WIDTH // 2 - 2, y, 4, 13))


def draw_glow(x, y, color, radius):
    glow = Surface((radius * 6, radius * 6), SRCALPHA)

    for r in range(radius * 3, 0, -radius // 2 or -1):
        alpha = max(5, int(100 * (1 - r / (radius * 3))))
        draw.circle(glow, (*color, alpha),
                    (radius * 3, radius * 3), r)

    screen.blit(glow, (int(x - radius * 3),
                       int(y - radius * 3)))


# Початкові значення

def reset_ball(direction=None):
    global ball_x, ball_y, ball_dx, ball_dy

    ball_x = WIDTH // 2
    ball_y = HEIGHT // 2

    if direction is None:
        direction = random.choice([-1, 1])

    ball_dx = 5 * direction
    ball_dy = random.choice([-4, -3, 3, 4])


def reset_game():
    global player_y, enemy_y, player_score, enemy_score
    global game_over, winner, ball_trail

    player_y = HEIGHT // 2 - 50
    enemy_y = HEIGHT // 2 - 50

    player_score = 0
    enemy_score = 0

    game_over = False
    winner = None
    ball_trail = []

    reset_ball()


reset_game()

# Основний цикл

running = True

while running:

    dt = clock.tick(60)

    for e in event.get():

        if e.type == QUIT:
            running = False

        if e.type == KEYDOWN:
            if e.key == K_ESCAPE:
                running = False

            if e.key == K_r and game_over:
                reset_game()

    draw_background()

    if not game_over:

        keys = key.get_pressed()

        # Рух гравця

        if keys[K_w] or keys[K_UP]:
            player_y -= 7

        if keys[K_s] or keys[K_DOWN]:
            player_y += 7

        player_y = max(0, min(HEIGHT - 100, player_y))

        # Комп'ютер

        enemy_center = enemy_y + 50

        if enemy_center < ball_y - 10:
            enemy_y += 4.5

        elif enemy_center > ball_y + 10:
            enemy_y -= 4.5

        enemy_y = max(0, min(HEIGHT - 100, enemy_y))

        # Рух м'яча

        ball_x += ball_dx
        ball_y += ball_dy

        # Слід м'яча

        ball_trail.append((int(ball_x), int(ball_y)))

        if len(ball_trail) > 10:
            ball_trail.pop(0)

        for i, pos in enumerate(ball_trail):
            draw.circle(
                screen,
                (0, 80 + i * 12, 150 + i * 10),
                pos,
                3 + i
            )

        # Відбиття від стін

        if ball_y <= 10 or ball_y >= HEIGHT - 10:
            ball_dy *= -1

            if wall_sound:
                wall_sound.play()

        # Відбиття від платформи гравця

        if (ball_dx < 0 and
            20 <= ball_x <= 40 and
            player_y <= ball_y <= player_y + 100):

            ball_dx = abs(ball_dx) + 0.3
            ball_dy += (ball_y - (player_y + 50)) * 0.08

            if platform_sound:
                platform_sound.play()

        # Відбиття від платформи комп'ютера

        if (ball_dx > 0 and
            WIDTH - 40 <= ball_x <= WIDTH - 20 and
            enemy_y <= ball_y <= enemy_y + 100):

            ball_dx = -abs(ball_dx) - 0.3
            ball_dy += (ball_y - (enemy_y + 50)) * 0.08

            if platform_sound:
                platform_sound.play()

        # Перевірка голів

        if ball_x < 0:
            enemy_score += 1

            if score_sound:
                score_sound.play()

            reset_ball(1)

        if ball_x > WIDTH:
            player_score += 1

            if score_sound:
                score_sound.play()

            reset_ball(-1)

        # Перевірка перемоги

        if player_score >= 5:
            game_over = True
            winner = "Ти переміг!"

        if enemy_score >= 5:
            game_over = True
            winner = "Комп'ютер переміг!"

    # Малювання платформ

    draw_glow(30, player_y + 50, CYAN, 22)

    draw.rect(
        screen, CYAN,
        (20, int(player_y), 20, 100),
        border_radius=8
    )

    draw_glow(WIDTH - 30, enemy_y + 50, PINK, 22)

    draw.rect(
        screen, PINK,
        (WIDTH - 40, int(enemy_y), 20, 100),
        border_radius=8
    )

    # Малювання м'яча

    draw_glow(ball_x, ball_y, WHITE, 14)

    draw.circle(
        screen, WHITE,
        (int(ball_x), int(ball_y)), 10
    )

    # Рахунок

    score0 = font_score.render(str(player_score), True, CYAN)
    score1 = font_score.render(str(enemy_score), True, PINK)

    screen.blit(score0, (WIDTH // 2 - 100, 25))
    screen.blit(score1, (WIDTH // 2 + 45, 25))

    # Написи

    title = font_small.render("NEON PONG SOLO", True, WHITE)
    screen.blit(title, (15, 15))

    controls = font_small.render(
        "W/S або стрілки - рух", True, (120, 140, 170)
    )

    screen.blit(
        controls,
        controls.get_rect(center=(WIDTH // 2, HEIGHT - 25))
    )

    # Екран завершення

    if game_over:

        draw.rect(screen, (10, 15, 35),
                  (100, 210, 600, 190),
                  border_radius=20)

        draw.rect(screen, PURPLE,
                  (100, 210, 600, 190), 2,
                  border_radius=20)

        result = font_win.render(winner, True, YELLOW)

        screen.blit(
            result,
            result.get_rect(center=(WIDTH // 2, 270))
        )

        restart = font_main.render(
            "R - зіграти ще раз", True, CYAN
        )

        screen.blit(
            restart,
            restart.get_rect(center=(WIDTH // 2, 340))
        )

    display.update()

quit()
