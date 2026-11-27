
from pygame import *
import socket
import json
from threading import Thread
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
clock = time.Clock()
display.set_caption("NEON PONG")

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

# Музика та звуки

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


try:
    notes = [220, 277, 330, 277, 196, 247, 294, 247]
    music_data = array('h')
    rate = 22050

    for note in notes:
        for i in range(int(rate * 0.5)):
            t = i / rate
            wave = math.sin(2 * math.pi * note * t)
            fade = min(1, i / 500, (rate * 0.5 - i) / 500)
            music_data.append(int(32767 * 0.07 * wave * max(0, fade)))

    music = mixer.Sound(buffer=music_data.tobytes())
    music.set_volume(0.35)
    music.play(-1)
except:
    pass

wall_sound = create_sound(500, 0.09, 0.2)
platform_sound = create_sound(850, 0.12, 0.2)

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

    draw.line(screen, (40, 65, 100),
              (WIDTH // 2, 0), (WIDTH // 2, HEIGHT), 2)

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


# Підключення до сервера

def connect_to_server():
    while True:
        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.connect(('localhost', 8080))
            buffer = ""
            game_state = {}
            my_id = int(client.recv(24).decode())
            return my_id, game_state, buffer, client
        except:
            time.delay(1000)


game_over = False
winner = None
you_winner = None

my_id, game_state, buffer, client = connect_to_server()

def receive():
    global buffer, game_state, game_over

    while not game_over:
        try:
            data = client.recv(1024).decode()

            if not data:
                break

            buffer += data

            while "\n" in buffer:
                packet, buffer = buffer.split("\n", 1)

                if packet.strip():
                    game_state = json.loads(packet)

        except:
            game_state["winner"] = -1
            break


Thread(target=receive, daemon=True).start()

ball_trail = []
last_sound_event = None

# Основний цикл

while True:

    for e in event.get():
        if e.type == QUIT:
            game_over = True
            client.close()
            quit()
            exit()

    draw_background()

    # Відлік перед грою

    if "countdown" in game_state and game_state["countdown"] > 0:

        countdown_text = font_win.render(
            str(game_state["countdown"]), True, CYAN
        )

        draw_glow(WIDTH // 2, HEIGHT // 2, CYAN, 35)

        screen.blit(
            countdown_text,
            countdown_text.get_rect(
                center=(WIDTH // 2, HEIGHT // 2)
            )
        )

        title = font_main.render("NEON PONG", True, PINK)
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 120)))

        display.update()
        clock.tick(60)
        continue

    # Перемога

    if "winner" in game_state and game_state["winner"] is not None:

        if you_winner is None:
            you_winner = game_state["winner"] == my_id

        if you_winner:
            text = "Ти переміг!"
            color = CYAN
        else:
            text = "Ти програв!"
            color = PINK

        draw_glow(WIDTH // 2, HEIGHT // 2, color, 50)

        win_text = font_win.render(text, True, color)

        screen.blit(
            win_text,
            win_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30))
        )

        restart_text = font_main.render(
            "K - рестарт", True, WHITE
        )

        screen.blit(
            restart_text,
            restart_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 65))
        )

        display.update()
        clock.tick(60)
        continue

    # Ігрове поле

    if game_state:

        paddles = game_state['paddles']
        ball = game_state['ball']

        # Слід м'яча

        ball_trail.append((ball['x'], ball['y']))

        if len(ball_trail) > 10:
            ball_trail.pop(0)

        for i, pos in enumerate(ball_trail):
            radius = 3 + i
            alpha_color = (0, 80 + i * 12, 150 + i * 10)

            draw.circle(
                screen,
                alpha_color,
                (int(pos[0]), int(pos[1])),
                radius
            )

        # Платформи

        draw_glow(30, paddles['0'] + 50, CYAN, 22)
        draw_glow(WIDTH - 30, paddles['1'] + 50, PINK, 22)

        draw.rect(
            screen, CYAN,
            (20, paddles['0'], 20, 100),
            border_radius=8
        )

        draw.rect(
            screen, PINK,
            (WIDTH - 40, paddles['1'], 20, 100),
            border_radius=8
        )

        # М'яч

        draw_glow(ball['x'], ball['y'], WHITE, 14)

        draw.circle(
            screen, WHITE,
            (int(ball['x']), int(ball['y'])), 10
        )

        # Рахунок

        score0 = font_score.render(
            str(game_state['scores'][0]), True, CYAN
        )

        score1 = font_score.render(
            str(game_state['scores'][1]), True, PINK
        )

        screen.blit(score0, (WIDTH // 2 - 100, 25))
        screen.blit(score1, (WIDTH // 2 + 45, 25))

        # Звуки зіткнень

        sound_event = game_state.get('sound_event')

        if sound_event != last_sound_event:

            if sound_event == 'wall_hit' and wall_sound:
                wall_sound.play()

            elif sound_event == 'platform_hit' and platform_sound:
                platform_sound.play()

        last_sound_event = sound_event

    else:
        waiting = font_main.render(
            "Очікування гравців...", True, CYAN
        )

        screen.blit(
            waiting,
            waiting.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        )

    # Назва гри

    title = font_small.render("NEON PONG", True, (100, 130, 170))
    screen.blit(title, (15, 15))

    display.update()
    clock.tick(60)

    # Керування

    keys = key.get_pressed()

    try:
        if keys[K_w]:
            client.send(b"UP")

        elif keys[K_s]:
            client.send(b"DOWN")
    except:
        pass
