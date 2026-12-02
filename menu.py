
from pygame import *
import math

WIDTH, HEIGHT = 800, 600

init()
screen = display.set_mode((WIDTH, HEIGHT))
display.set_caption("NEON PONG ONLINE")
clock = time.Clock()

BLACK = (8, 10, 25)
WHITE = (240, 245, 255)
CYAN = (0, 230, 255)
PINK = (255, 40, 180)
PURPLE = (130, 50, 255)

title_font = font.Font(None, 90)
main_font = font.Font(None, 42)
small_font = font.Font(None, 27)

ip = "127.0.0.1"
port = "8080"

active = None
message = ""
running = True
particles = []

for i in range(50):
    particles.append([
        math.floor(i * 37 % WIDTH),
        math.floor(i * 83 % HEIGHT),
        (i % 3) + 1
    ])

def draw_background():
    screen.fill(BLACK)

    for x in range(0, WIDTH, 50):
        draw.line(screen, (17, 22, 45), (x, 0), (x, HEIGHT))

    for y in range(0, HEIGHT, 50):
        draw.line(screen, (17, 22, 45), (0, y), (WIDTH, y))

    for p in particles:
        draw.circle(screen, (30, 100, 140),
                    (p[0], p[1]), p[2])

def button(rect, text_value, color):
    mouse_pos = mouse.get_pos()
    hover = rect.collidepoint(mouse_pos)

    current = WHITE if hover else color

    draw.rect(screen, current, rect, 2, border_radius=12)

    txt = main_font.render(text_value, True, current)
    screen.blit(txt, txt.get_rect(center=rect.center))

def input_box(rect, value, label, selected):
    draw.rect(screen, (15, 22, 45), rect, border_radius=8)

    color = CYAN if selected else PURPLE

    draw.rect(screen, color, rect, 2, border_radius=8)

    label_text = small_font.render(label, True, WHITE)
    screen.blit(label_text, (rect.x, rect.y - 28))

    value_text = main_font.render(value, True, WHITE)
    screen.blit(value_text, (rect.x + 12, rect.y + 8))

def menu():
    global ip, port, active, message, running

    while running:
        draw_background()

        title = title_font.render("NEON PONG", True, CYAN)
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 100)))

        subtitle = small_font.render(
            "ONLINE MULTIPLAYER", True, PINK
        )
        screen.blit(subtitle,
                    subtitle.get_rect(center=(WIDTH // 2, 145)))

        input_box(Rect(250, 220, 300, 45), ip, "IP СЕРВЕРА",
                  active == "ip")

        input_box(Rect(250, 310, 300, 45), port, "ПОРТ СЕРВЕРА",
                  active == "port")

        play_rect = Rect(250, 400, 300, 65)
        exit_rect = Rect(250, 490, 300, 55)

        button(play_rect, "ГРАТИ ONLINE", CYAN)
        button(exit_rect, "ВИХІД", PINK)

        if message:
            msg = small_font.render(message, True, PINK)
            screen.blit(msg, msg.get_rect(center=(400, 570)))

        display.update()

        for e in event.get():
            if e.type == QUIT:
                running = False
                return None

            if e.type == MOUSEBUTTONDOWN:
                if Rect(250, 220, 300, 45).collidepoint(e.pos):
                    active = "ip"
                elif Rect(250, 310, 300, 45).collidepoint(e.pos):
                    active = "port"
                elif play_rect.collidepoint(e.pos):
                    if not ip or not port.isdigit():
                        message = "Перевір IP та порт!"
                    elif not 1 <= int(port) <= 65535:
                        message = "Неправильний порт!"
                    else:
                        return ip, int(port)
                elif exit_rect.collidepoint(e.pos):
                    running = False
                    return None
                else:
                    active = None

            if e.type == KEYDOWN:
                if active == "ip":
                    if e.key == K_BACKSPACE:
                        ip = ip[:-1]
                    elif e.unicode and len(ip) < 45:
                        ip += e.unicode

                elif active == "port":
                    if e.key == K_BACKSPACE:
                        port = port[:-1]
                    elif e.unicode.isdigit() and len(port) < 5:
                        port += e.unicode

        clock.tick(60)

    return None

if __name__ == "__main__":
    print(menu())
    quit()
