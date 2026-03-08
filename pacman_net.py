import pygame as pg
import socket
import pickle
import sys
import random
import time
import math

# Ініціалізація
pg.init()
WIDTH, HEIGHT = 800, 600
screen = pg.display.set_mode((WIDTH, HEIGHT))
pg.display.set_caption("Pac-Man Battle Royale")
clock = pg.time.Clock()

# Константи та Кольори
TILE_SIZE = 40
YELLOW, RED, BLUE, WHITE, BLACK = (255,255,0), (255,0,0), (0,0,255), (255,255,255), (0,0,0)
RAINBOW_COLORS = [(255,0,0), (0,255,0), (0,0,255), (255,255,0), (255,0,255), (0,255,255)]

# Карта
MAP = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,0,0,0,0,1,0,0,0,0,0,0,1,0,0,0,0,0,0,1],
    [1,0,1,1,0,0,0,1,1,1,1,0,0,0,1,1,1,1,0,1],
    [1,0,0,0,0,1,0,0,0,0,0,0,1,0,0,0,0,0,0,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
]

def get_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(('8.8.8.8', 80)); ip = s.getsockname()[0]; s.close()
    except: ip = '127.0.0.1'
    return ip

# Мережевий вибір
print("1 - Сервер (Пакмен), 2 - Клієнт (Привид)")
choice = input("Твій вибір: ")
PORT = 5555

if choice == '1':
    my_ip = get_ip()
    print(f"Твій IP: {my_ip}. Чекаємо підключення...")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('0.0.0.0', PORT))
    s.listen(1)
    conn, addr = s.accept()
    role = "server"
else:
    ip = input("Введи IP Сервера: ")
    conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    conn.connect((ip, PORT))
    role = "client"

# Стан гри (Server Authority)
game_state = {
    "p": [60, 60], "g": [700, 100], "dots": [],
    "rainbow": None, "effect": None, "timer": 0,
    "bullets": [], "skeleton": None
}

# Генерація точок
for r in range(len(MAP)):
    for c in range(len(MAP[r])):
        if MAP[r][c] == 0: game_state["dots"].append([c*40+20, r*40+20])

last_rainbow = time.time()

while True:
    now = time.time()
    screen.fill(BLACK)
    
    # --- МЕРЕЖЕВА СИНХРОНІЗАЦІЯ ---
    if role == "server":
        # Логіка появи сфери
        if now - last_rainbow > 20 and not game_state["rainbow"]:
            game_state["rainbow"] = [random.randint(2,17)*40+20, random.randint(1,3)*40+20]
        
        # Перевірка підбору сфери
        if game_state["rainbow"]:
            d_p = math.hypot(game_state["p"][0]-game_state["rainbow"][0], game_state["p"][1]-game_state["rainbow"][1])
            d_g = math.hypot(game_state["g"][0]-game_state["rainbow"][0], game_state["g"][1]-game_state["rainbow"][1])
            if d_p < 30 or d_g < 30:
                game_state["effect"] = random.choice(["HYPER", "DARK", "GHOST_HAVOC", "BABY"])
                game_state["timer"] = now + 15
                game_state["rainbow"] = None
                last_rainbow = now

        if game_state["timer"] < now: game_state["effect"] = None

        conn.send(pickle.dumps(game_state))
        try: client_data = pickle.loads(conn.recv(4096)); game_state["g"] = client_data["g"]
        except: break
    else:
        conn.send(pickle.dumps({"g": game_state["g"]}))
        try: server_data = pickle.loads(conn.recv(4096)); game_state = server_data
        except: break

    # --- РУХ ---
    speed = 4
    if game_state["effect"] == "HYPER": speed = 12
    if game_state["effect"] == "BABY": speed = 8
    
    keys = pg.key.get_pressed()
    my_pos = game_state["p"] if role == "server" else game_state["g"]
    
    dx, dy = 0, 0
    if role == "server": # Arrows
        if keys[pg.K_UP]: dy = -speed
        if keys[pg.K_DOWN]: dy = speed
        if keys[pg.K_LEFT]: dx = -speed
        if keys[pg.K_RIGHT]: dx = speed
    else: # WASD
        if keys[pg.K_w]: dy = -speed
        if keys[pg.K_s]: dy = speed
        if keys[pg.K_a]: dx = -speed
        if keys[pg.K_d]: dx = speed

    # Колізії (Ghost Havoc дозволяє проходити крізь стіни)
    new_x, new_y = my_pos[0] + dx, my_pos[1] + dy
    if game_state["effect"] == "GHOST_HAVOC":
        my_pos[0], my_pos[1] = new_x, new_y
    else:
        if MAP[int(new_y//40)][int(new_x//40)] == 0:
            my_pos[0], my_pos[1] = new_x, new_y

    # --- МАЛЮВАННЯ ---
    if game_state["effect"] == "DARK":
        # Малюємо тільки коло світла навколо поточного гравця
        light_surf = pg.Surface((WIDTH, HEIGHT))
        light_surf.fill((10, 10, 10))
        pg.draw.circle(light_surf, (255,255,255), (int(my_pos[0]), int(my_pos[1])), 100)
        screen.set_clip(pg.Rect(int(my_pos[0]-100), int(my_pos[1]-100), 200, 200))
        # (Тут малюється карта всередині світла)
    
    for r in range(len(MAP)):
        for c in range(len(MAP[r])):
            if MAP[r][c] == 1: pg.draw.rect(screen, BLUE, (c*40, r*40, 40, 40), 2)
    
    for d in game_state["dots"]: pg.draw.circle(screen, WHITE, (d[0], d[1]), 4)
    
    if game_state["rainbow"]:
        pg.draw.circle(screen, random.choice(RAINBOW_COLORS), game_state["rainbow"], 15)

    # Персонажі (Збільшені хітбокси)
    p_size = 22 if game_state["effect"] != "BABY" else 10
    pg.draw.circle(screen, YELLOW, (int(game_state["p"][0]), int(game_state["p"][1])), p_size)
    pg.draw.rect(screen, RED, (int(game_state["g"][0])-p_size, int(game_state["g"][1])-p_size, p_size*2, p_size*2))

    # Перевірка зіткнення гравців
    if math.hypot(game_state["p"][0]-game_state["g"][0], game_state["p"][1]-game_state["g"][1]) < (p_size*2):
        print("ЗЛОВИВ! КІНЕЦЬ ГРИ.")
        break

    pg.display.flip()
    for e in pg.event.get():
        if e.type == pg.QUIT: pg.quit(); sys.exit()
    clock.tick(60)
pg.quit()