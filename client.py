
from pygame import *
import socket
import json
import threading
import random
import math
from array import array
from menu import menu

WIDTH, HEIGHT = 800, 600

init()

try:
    mixer.init(frequency=22050, size=-16, channels=1)
except:
    pass

screen = display.set_mode((WIDTH, HEIGHT))
clock = time.Clock()
display.set_caption("NEON PONG ONLINE")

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
        draw.line(screen, (17, 22, 45), (x, 0), (x, HEIGHT))

    for y in range(0, HEIGHT, 50):
        draw.line(screen, (17, 22, 45), (0, y), (WIDTH, y))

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

def draw_button(rect, label, color):
    hover = rect.collidepoint(mouse.get_pos())
    current = WHITE if hover else color

    draw.rect(screen, current, rect, 2, border_radius=12)

    txt = font_main.render(label, True, current)
    screen.blit(txt, txt.get_rect(center=rect.center))

def connect_to_server(host, port):
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(8)
    client.connect((host, port))

    data = b""

    while b"\n" not in data:
        part = client.recv(24)
        if not part:
            raise ConnectionError("Сервер закрив з'єднання")
        data += part

    line, remaining = data.split(b"\n", 1)
    my_id = int(line.decode().strip())

    client.settimeout(None)
    client.setblocking(False)

    return client, my_id, remaining.decode()

def play_game(host, port):
    try:
        client, my_id, buffer = connect_to_server(host, port)
    except Exception as error:
        return "Не вдалося підключитися: " + str(error)

    game_state = {}
    connection_lost = False
    game_finished = False
    ball_trail = []
    last_sound_event = None
    send_timer = 0

    state_lock = threading.Lock()

    def receive():
        nonlocal buffer, connection_lost, game_finished

        while not game_finished:
            try:
                data = client.recv(4096)

                if not data:
                    connection_lost = True
                    break

                buffer += data.decode()

                while "\n" in buffer:
                    packet, buffer = buffer.split("\n", 1)

                    if packet.strip():
                        state = json.loads(packet)

                        with state_lock:
                            game_state.clear()
                            game_state.update(state)

            except BlockingIOError:
                time.sleep(0.005)
            except Exception:
                connection_lost = True
                break

    threading.Thread(target=receive, daemon=True).start()

    while True:
        dt = clock.tick(60)
        send_timer += dt

        for e in event.get():
            if e.type == QUIT:
                game_finished = True
                client.close()
                return "exit"

            if e.type == KEYDOWN and e.key == K_ESCAPE:
                game_finished = True
                client.close()
                return "menu"

        if connection_lost:
            game_finished = True
            client.close()
            return "З'єднання із сервером втрачено!"

        keys = key.get_pressed()

        # Керування відповідно до номера гравця

        command = None

        if my_id == 0:
            if keys[K_w] or keys[K_UP]:
                command = "UP"
            elif keys[K_s] or keys[K_DOWN]:
                command = "DOWN"
        else:
            if keys[K_UP] or keys[K_w]:
                command = "UP"
            elif keys[K_DOWN] or keys[K_s]:
                command = "DOWN"

        if command and send_timer >= 15:
            try:
                client.sendall(command.encode())
            except:
                connection_lost = True

            send_timer = 0

        draw_background()

        with state_lock:
            state = game_state.copy()

        if not state:
            waiting = font_main.render(
                "ОЧІКУВАННЯ СТАНУ ГРИ...", True, CYAN
            )
            screen.blit(waiting,
                        waiting.get_rect(center=(400, 300)))

            display.update()
            continue

        # Відлік

        countdown = state.get("countdown", 0)

        if countdown > 0:
            title = font_main.render("NEON PONG ONLINE", True, PINK)
            screen.blit(title, title.get_rect(center=(400, 150)))

            countdown_text = font_win.render(
                str(countdown), True, CYAN
            )

            draw_glow(400, 300, CYAN, 35)
            screen.blit(countdown_text,
                        countdown_text.get_rect(center=(400, 300)))

            display.update()
            continue

        # Перемога

        winner = state.get("winner")

        if winner is not None:
            if winner == my_id:
                text_value = "ТИ ПЕРЕМІГ!"
                color = CYAN
            else:
                text_value = "ТИ ПРОГРАВ!"
                color = PINK

            draw_glow(400, 240, color, 50)

            result = font_win.render(text_value, True, color)
            screen.blit(result, result.get_rect(center=(400, 240)))

            score = state.get("scores", [0, 0])
            score_text = font_main.render(
                f"{score[0]} : {score[1]}", True, WHITE
            )
            screen.blit(score_text,
                        score_text.get_rect(center=(400, 315)))

            restart = font_small.render(
                "ESC - повернутися в меню", True, WHITE
            )
            screen.blit(restart,
                        restart.get_rect(center=(400, 390)))

            display.update()
            continue

        paddles = state["paddles"]
        ball = state["ball"]

        # Слід м'яча

        ball_trail.append((int(ball["x"]), int(ball["y"])))

        if len(ball_trail) > 10:
            ball_trail.pop(0)

        for i, pos in enumerate(ball_trail):
            draw.circle(
                screen,
                (0, 80 + i * 12, 150 + i * 10),
                pos,
                3 + i
            )

        # Платформи

        draw_glow(30, paddles["0"] + 50, CYAN, 22)
        draw_glow(770, paddles["1"] + 50, PINK, 22)

        draw.rect(screen, CYAN,
                  (20, int(paddles["0"]), 20, 100),
                  border_radius=8)

        draw.rect(screen, PINK,
                  (760, int(paddles["1"]), 20, 100),
                  border_radius=8)

        # М'яч

        draw_glow(ball["x"], ball["y"], WHITE, 14)

        draw.circle(screen, WHITE,
                    (int(ball["x"]), int(ball["y"])), 10)

        # Рахунок

        score0 = font_score.render(
            str(state["scores"][0]), True, CYAN
        )
        score1 = font_score.render(
            str(state["scores"][1]), True, PINK
        )

        screen.blit(score0, (300, 25))
        screen.blit(score1, (460, 25))

        # Звуки

        sound_event = state.get("sound_event")

        if sound_event and sound_event != last_sound_event:
            if sound_event == "wall_hit" and wall_sound:
                wall_sound.play()
            elif sound_event == "platform_hit" and platform_sound:
                platform_sound.play()

        last_sound_event = sound_event

        # Інформація

        title = font_small.render(
            f"NEON PONG ONLINE | PLAYER {my_id + 1}",
            True, WHITE
        )
        screen.blit(title, (15, 15))

        controls = "W/S" if my_id == 0 else "СТРІЛКИ"
        info = font_small.render(
            controls + " - рух | ESC - меню",
            True, (120, 140, 170)
        )

        screen.blit(info,
                    info.get_rect(center=(400, 575)))

        display.update()

def main():
    while True:
        result = menu()

        if result is None:
            break

        host, port = result

        message = play_game(host, port)

        if message == "exit":
            break

        if message == "menu":
            continue

        # Показуємо помилку підключення

        while True:
            for e in event.get():
                if e.type == QUIT:
                    return

                if e.type == KEYDOWN:
                    if e.key == K_ESCAPE or e.key == K_RETURN:
                        break
            else:
                screen.fill(BLACK)

                error = font_main.render(
                    message, True, PINK
                )
                screen.blit(error,
                    error.get_rect(center=(400, 270)))

                back = font_small.render(
                    "ENTER - повернутися в меню",
                    True, CYAN
                )
                screen.blit(back,
                    back.get_rect(center=(400, 340)))

                display.update()
                clock.tick(60)
                continue

            break

main()
quit()

