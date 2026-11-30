import pygame
import sys
import random
import math
import json
from array import array
from pathlib import Path

pygame.init()
pygame.mixer.init()

# CINEMATIC GAME SOUND EFFECTS
def create_sfx(kind):
    sample_rate = 44100
    durations = {"laser": 0.34, "explosion": 0.90, "coin": 0.42}
    duration = durations[kind]
    count = int(sample_rate * duration)
    samples = array("h")
    lowpass = 0.0

    for i in range(count):
        t = i / sample_rate
        p = i / max(1, count - 1)
        noise = random.uniform(-1.0, 1.0)

        if kind == "laser":
            # Electric discharge with a falling energy-frequency sweep.
            freq = 1050 * (1 - p) ** 1.65 + 95
            phase = 2 * math.pi * freq * t
            body = math.sin(phase + 2.2 * math.sin(phase * 0.19))
            crack = noise * math.exp(-t * 48) * 0.42
            sub = math.sin(2 * math.pi * 105 * t) * math.exp(-t * 13) * 0.25
            envelope = (1 - p) ** 1.15
            value = (body * 0.48 + crack + sub) * envelope

        elif kind == "coin":
            # Bright metallic resonance, not a two-note ringtone.
            attack = min(1.0, t * 90)
            decay = math.exp(-t * 8.5)
            shimmer = (
                math.sin(2 * math.pi * 1760 * t) * 0.48
                + math.sin(2 * math.pi * 2637 * t) * 0.25
                + math.sin(2 * math.pi * 3525 * t) * 0.14
                + math.sin(2 * math.pi * 4210 * t) * 0.08
            )
            metallic_hit = noise * math.exp(-t * 95) * 0.12
            value = (shimmer * decay + metallic_hit) * attack * 0.72

        else:
            # Filtered noise creates a heavy explosion rather than a beep.
            lowpass += (noise - lowpass) * 0.075
            tail = (1 - p) ** 1.8
            bass_freq = 68 - 30 * p
            bass = math.sin(2 * math.pi * bass_freq * t) * math.exp(-t * 3.2)
            thump = math.sin(2 * math.pi * 46 * t) * math.exp(-t * 17)
            debris = (noise * 0.62 + lowpass * 1.3) * math.exp(-t * 4.8)
            initial_crack = noise * math.exp(-t * 34) * 0.7
            value = (bass * 0.48 + thump * 0.65 + debris * 0.72 + initial_crack) * tail

        samples.append(int(max(-1.0, min(1.0, value)) * 32767))

    try:
        sound = pygame.mixer.Sound(buffer=samples.tobytes())
        volumes = {"laser": 0.24, "explosion": 0.52, "coin": 0.32}
        sound.set_volume(volumes[kind])
        return sound
    except (pygame.error, TypeError):
        return None


def play_sfx(sound):
    if sound is not None:
        try:
            sound.play()
        except pygame.error:
            pass


laser_sound = create_sfx("laser")
explosion_sound = create_sfx("explosion")
coin_sound = create_sfx("coin")


WIDTH, HEIGHT = 1200, 700
FPS = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("NEON SHADOWS | Escape the Cyber Maze")
clock = pygame.time.Clock()

ROOT = Path(__file__).resolve().parent.parent
ASSET = ROOT / "Assets" / "Backgrounds"

WHITE = (240, 245, 255)
CYAN = (0, 225, 255)
PURPLE = (175, 75, 255)
PINK = (255, 75, 190)
DARK = (7, 10, 25)
GREEN = (80, 255, 150)
RED = (255, 75, 90)
MUTED = (145, 160, 190)

font_big = pygame.font.SysFont("arial", 48, bold=True)
font_title = pygame.font.SysFont("arial", 32, bold=True)
font = pygame.font.SysFont("arial", 22, bold=True)
font_small = pygame.font.SysFont("arial", 17)

try:
    menu_image = pygame.image.load(
        str(ASSET / "main_menu_design.png")
    ).convert()
    menu_image = pygame.transform.smoothscale(menu_image, (1200, 675))
except Exception:
    menu_image = pygame.Surface((1200, 675))
    menu_image.fill(DARK)

music_on = True
last_laser_sound = 0
try:
    pygame.mixer.music.load(str(ASSET / "fantasy_music.wav"))
    pygame.mixer.music.set_volume(0.22)
    pygame.mixer.music.play(-1)
except Exception:
    pass

questions = [
    ("What is Computer Graphics?", ["Creating and manipulating images using computers", "Writing computer programs only", "Managing computer networks", "Storing database records"], 0),
    ("What is a pixel?", ["A drawing algorithm", "The smallest addressable element of a digital image", "A type of computer memory", "A geometric transformation"], 1),
    ("What does DDA stand for?", ["Digital Differential Analyzer", "Direct Drawing Algorithm", "Data Display Application", "Digital Design Analysis"], 0),
    ("Which method is used by the DDA line drawing algorithm?", ["Random pixel selection", "Circle approximation", "Incremental calculation of coordinates", "Image compression"], 2),
    ("What is the slope formula of a straight line?", ["(x2-x1)/(y2-y1)", "(y2-y1)/(x2-x1)", "x1+y1", "x2*y2"], 1),
    ("What is the slope of a vertical line?", ["Zero", "One", "Positive", "Undefined"], 3),
    ("Which type of arithmetic is mainly used by Bresenham's line algorithm?", ["Integer arithmetic", "Floating-point division only", "Matrix multiplication only", "Trigonometric calculation only"], 0),
    ("What does translation do in 2D graphics?", ["Changes an object's color", "Rotates an object", "Moves an object from one position to another", "Deletes an object"], 2),
    ("What does scaling do?", ["Changes the position only", "Changes the size of an object", "Changes the background", "Changes the screen resolution"], 1),
    ("What does rotation do in 2D graphics?", ["Moves an object horizontally", "Changes an object's size", "Changes an object's color", "Turns an object around a fixed point"], 3),
]
screen_name = "home"
buttons = []
score = 0
lives = 3
level = 1
PROGRESS_FILE = ROOT / ".neon_shadows_progress.json"

LEVEL_CONFIG = {
    1:  {"name": "Cyber Entry",    "coins": 6,  "speed": 430, "patrol_min": 5, "patrol_max": 13},
    2:  {"name": "Neon Pursuit",   "coins": 7,  "speed": 390, "patrol_min": 5, "patrol_max": 13},
    3:  {"name": "Shadow Trap",    "coins": 8,  "speed": 360, "patrol_min": 5, "patrol_max": 14},
    4:  {"name": "Data Heist",     "coins": 9,  "speed": 340, "patrol_min": 6, "patrol_max": 14},
    5:  {"name": "Firewall Zone",  "coins": 10, "speed": 320, "patrol_min": 6, "patrol_max": 14},
    6:  {"name": "Dark Network",   "coins": 11, "speed": 300, "patrol_min": 6, "patrol_max": 15},
    7:  {"name": "Cyber Hunter",   "coins": 12, "speed": 280, "patrol_min": 7, "patrol_max": 15},
    8:  {"name": "Quantum Maze",   "coins": 13, "speed": 260, "patrol_min": 7, "patrol_max": 15},
    9:  {"name": "Elite Security", "coins": 14, "speed": 240, "patrol_min": 7, "patrol_max": 16},
    10: {"name": "Final Escape",   "coins": 15, "speed": 190, "patrol_min": 8, "patrol_max": 16},
}

try:
    saved_progress = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
    max_unlocked_level = max(1, min(10, int(saved_progress.get("max_unlocked_level", 1))))
except (OSError, ValueError, TypeError, json.JSONDecodeError):
    max_unlocked_level = 1

def save_progress():
    PROGRESS_FILE.write_text(
        json.dumps({"max_unlocked_level": max_unlocked_level}, indent=2),
        encoding="utf-8"
    )

question_number = 0
quiz_active = False
question_start = 0
message = ""
message_until = 0
particles = [[random.randrange(WIDTH), random.randrange(HEIGHT),
              random.uniform(.3, 1.2)] for _ in range(55)]

# Maze geometry: 25 columns x 13 rows
COLS, ROWS = 25, 13
TILE = 40
OX, OY = 100, 95
maze = []
player = [1, 1]
terminal = (3, 1)
exit_cell = (23, 1)
terminal_unlocked = False
exit_unlocked = False
move_cooldown = 0

coins = []
enemy_path = []
enemy_index = 0
enemy_direction = 1
enemy_pos = None
enemy_last_move = 0
enemy_hit_until = 0
collected_coins = 0


def text(value, f, color, center):
    surf = f.render(str(value), True, color)
    screen.blit(surf, surf.get_rect(center=center))


def make_maze():
    global maze, player, terminal_unlocked, exit_unlocked
    global coins, enemy_path, enemy_index, enemy_direction
    global enemy_pos, enemy_last_move, enemy_hit_until

    maze = [[1 for _ in range(COLS)] for _ in range(ROWS)]
    visited = set()

    def carve(cx, cy):
        visited.add((cx, cy))
        gx, gy = 2 * cx + 1, 2 * cy + 1
        maze[gy][gx] = 0
        directions = [(0, -1), (1, 0), (0, 1), (-1, 0)]
        random.shuffle(directions)
        for dx, dy in directions:
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < 12 and 0 <= ny < 6 and (nx, ny) not in visited:
                maze[gy + dy][gx + dx] = 0
                carve(nx, ny)

    carve(0, 0)
    maze[11][23] = 0
    maze[1][23] = 0
    player = [1, 1]
    terminal_unlocked = False
    exit_unlocked = False

    for x in range(1, 24):
        if x % 2 == 1:
            maze[11][x] = 0
            maze[1][x] = 0
    for y in range(1, 12):
        if y % 2 == 1:
            maze[y][23] = 0

    # Find all maze cells reachable from the player.
    start = (1, 1)
    queue = [start]
    previous = {start: None}
    for cell in queue:
        x, y = cell
        for dx, dy in [(0, -1), (1, 0), (0, 1), (-1, 0)]:
            nxt = (x + dx, y + dy)
            if (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS
                    and maze[nxt[1]][nxt[0]] == 0 and nxt not in previous):
                previous[nxt] = cell
                queue.append(nxt)

    reachable = list(previous.keys())

    # Build a short enemy patrol route using connected maze cells.
    enemy_path = []
    candidates = [
        c for c in reachable
        if c not in (start, terminal, exit_cell)
        and abs(c[0] - start[0]) + abs(c[1] - start[1]) >= 3
    ]
    level_settings = LEVEL_CONFIG.get(level, LEVEL_CONFIG[10])
    patrol_min = level_settings["patrol_min"]
    patrol_max = level_settings["patrol_max"]

    for _ in range(35):
        if len(candidates) < 2:
            break
        a, b = random.sample(candidates, 2)
        q = [a]
        came_from = {a: None}
        for cell in q:
            if cell == b:
                break
            x, y = cell
            for dx, dy in [(0, -1), (1, 0), (0, 1), (-1, 0)]:
                nxt = (x + dx, y + dy)
                if (0 <= nxt[0] < COLS and 0 <= nxt[1] < ROWS
                        and maze[nxt[1]][nxt[0]] == 0 and nxt not in came_from):
                    came_from[nxt] = cell
                    q.append(nxt)
        if b in came_from:
            path = []
            cur = b
            while cur is not None:
                path.append(cur)
                cur = came_from[cur]
            path.reverse()
            if patrol_min <= len(path) <= patrol_max and all(abs(p[0] - start[0]) + abs(p[1] - start[1]) >= 2 for p in path):
                enemy_path = path
                break

    enemy_index = 0
    enemy_direction = 1
    enemy_pos = enemy_path[0] if enemy_path else None
    enemy_last_move = pygame.time.get_ticks()
    enemy_hit_until = 0

    # Place six collectibles on reachable cells away from important objects.
    coin_spots = [
        c for c in reachable
        if c not in (start, terminal, exit_cell)
        and c not in enemy_path
    ]
    coin_target = min(LEVEL_CONFIG.get(level, LEVEL_CONFIG[10])["coins"], len(coin_spots))
    coins = random.sample(coin_spots, coin_target)

def start_game(selected_level=None):
    global score, lives, level, question_number, screen_name, collected_coins
    score, lives, question_number = 0, 3, 0
    level = 1 if selected_level is None else selected_level
    collected_coins = 0
    make_maze()
    screen_name = "game"

def draw_menu(mouse):
    screen.fill(DARK)
    screen.blit(menu_image, (0, 12))
    for p in particles:
        p[1] -= p[2]
        if p[1] < 0:
            p[0], p[1] = random.randrange(WIDTH), HEIGHT
        pygame.draw.circle(screen, (75, 150, 220), (int(p[0]), int(p[1])), 1)

    global buttons
    buttons = [
        ("PLAY GAME", pygame.Rect(145, 334, 390, 59)),
        ("LEVEL SELECT", pygame.Rect(168, 397, 347, 43)),
        ("HOW TO PLAY", pygame.Rect(168, 450, 347, 43)),
        ("SETTINGS", pygame.Rect(168, 503, 347, 43)),
        ("EXIT GAME", pygame.Rect(168, 556, 347, 47)),
    ]
    for label, rect in buttons:
        if rect.collidepoint(mouse):
            pygame.draw.rect(screen, (210, 100, 255), rect, 2, border_radius=8)

def panel(title):
    pygame.draw.rect(screen, (8, 13, 34), (75, 55, 1050, 590), border_radius=18)
    pygame.draw.rect(screen, CYAN, (75, 55, 1050, 590), 2, border_radius=18)
    text(title, font_big, CYAN, (600, 100))


def draw_maze():
    now = pygame.time.get_ticks()
    pulse = (math.sin(now * 0.004) + 1) / 2

    screen.fill((4, 8, 19))

    # --------------------------------------------------
    # BACKGROUND - CYBER COMMAND ENVIRONMENT
    # --------------------------------------------------
    for y in range(0, HEIGHT, 4):
        shade = max(0, 13 - int(y / 65))
        pygame.draw.line(
            screen,
            (5, 10 + shade, 23 + shade),
            (0, y), (WIDTH, y)
        )

    # Subtle background grid
    for x in range(20, WIDTH, 40):
        pygame.draw.line(
            screen, (9, 21, 37),
            (x, 100), (x, 565), 1
        )

    for y in range(110, 570, 40):
        pygame.draw.line(
            screen, (9, 21, 37),
            (15, y), (1185, y), 1
        )

    # Decorative background particles
    for i in range(75):
        sx = (i * 173 + 37) % WIDTH
        sy = (i * 97 + 19) % HEIGHT
        pygame.draw.circle(
            screen, (25, 48, 70), (sx, sy), 1
        )

    # --------------------------------------------------
    # HEADER
    # --------------------------------------------------
    pygame.draw.rect(
        screen, (5, 13, 27),
        (0, 0, WIDTH, 94)
    )

    pygame.draw.line(
        screen, (22, 75, 105),
        (25, 93), (1175, 93), 1
    )

    pygame.draw.line(
        screen, (40, 205, 240),
        (25, 92), (180, 92), 2
    )

    text(
        "NEON SHADOWS",
        font_title, (75, 225, 255), (600, 29)
    )

    text(
        "ESCAPE THE CYBER MAZE",
        font_small, (105, 145, 175), (600, 65)
    )

    # Header status indicators
    pygame.draw.circle(
        screen, (50, 240, 145), (1080, 35), 4
    )
    text(
        "SYSTEM ONLINE", font_small,
        (95, 220, 165), (1135, 35)
    )

    # --------------------------------------------------
    # MAZE GEOMETRY
    # --------------------------------------------------
    tile_w, tile_h = 30, 30
    board_x, board_y = 225, 145

    rows, cols = len(maze), len(maze[0])
    board_w = cols * tile_w
    board_h = rows * tile_h

    def cell_center(cell):
        x, y = cell
        return (
            board_x + x * tile_w + tile_w // 2,
            board_y + y * tile_h + tile_h // 2
        )

    # Outer arena shadow
    frame = pygame.Rect(
        board_x - 13, board_y - 13,
        board_w + 26, board_h + 26
    )

    pygame.draw.rect(
        screen, (1, 3, 12),
        frame.inflate(14, 14),
        border_radius=15
    )

    # Main arena body
    pygame.draw.rect(
        screen, (7, 15, 29),
        frame, border_radius=10
    )

    pygame.draw.rect(
        screen, (28, 86, 120),
        frame, 2, border_radius=10
    )

    pygame.draw.rect(
        screen, (13, 30, 48),
        frame.inflate(-7, -7), 1,
        border_radius=7
    )

    # Arena corner accents
    corners = [
        (frame.left + 5, frame.top + 5, 1, 1),
        (frame.right - 5, frame.top + 5, -1, 1),
        (frame.left + 5, frame.bottom - 5, 1, -1),
        (frame.right - 5, frame.bottom - 5, -1, -1)
    ]

    for cx, cy, dx, dy in corners:
        pygame.draw.line(
            screen, (65, 215, 245),
            (cx, cy), (cx + dx * 17, cy), 2
        )
        pygame.draw.line(
            screen, (65, 215, 245),
            (cx, cy), (cx, cy + dy * 17), 2
        )

    # --------------------------------------------------
    # MAZE FLOOR
    # --------------------------------------------------
    for y in range(rows):
        for x in range(cols):
            px = board_x + x * tile_w
            py = board_y + y * tile_h

            rect = pygame.Rect(
                px, py, tile_w, tile_h
            )

            if maze[y][x] == 0:
                pygame.draw.rect(
                    screen, (9, 20, 34), rect
                )

                pygame.draw.rect(
                    screen, (17, 34, 51),
                    rect, 1
                )

                # Floor micro-detail
                pygame.draw.line(
                    screen, (20, 39, 54),
                    (px + 5, py + 25),
                    (px + 11, py + 25), 1
                )

    # --------------------------------------------------
    # MAZE WALLS - ARMORED NEON STRUCTURE
    # --------------------------------------------------
    for y in range(rows):
        for x in range(cols):
            if maze[y][x] != 1:
                continue

            px = board_x + x * tile_w
            py = board_y + y * tile_h

            wall = pygame.Rect(
                px + 2, py + 2, 26, 26
            )

            # Deep shadow
            pygame.draw.rect(
                screen, (2, 5, 14),
                (px + 4, py + 5, 27, 27),
                border_radius=4
            )

            # Wall body
            pygame.draw.rect(
                screen, (15, 35, 53),
                wall, border_radius=4
            )

            # Inner metallic surface
            pygame.draw.rect(
                screen, (20, 46, 64),
                (px + 5, py + 5, 20, 20),
                1, border_radius=3
            )

            # Neon border
            pygame.draw.rect(
                screen, (36, 105, 139),
                wall, 1, border_radius=4
            )

            # Top lighting
            pygame.draw.line(
                screen, (70, 190, 220),
                (px + 6, py + 3),
                (px + 23, py + 3), 2
            )

            # Small surface highlight
            pygame.draw.line(
                screen, (35, 82, 108),
                (px + 5, py + 9),
                (px + 5, py + 19), 1
            )

    # --------------------------------------------------
    # ENERGY COINS
    # --------------------------------------------------
    for coin in coins:
        cx, cy = cell_center(coin)

        phase = now * 0.005 + cx * 0.03
        coin_pulse = (math.sin(phase) + 1) / 2

        radius = 7 + int(coin_pulse * 2)

        # Ambient glow
        pygame.draw.circle(
            screen, (48, 32, 8),
            (cx, cy), 17
        )
        pygame.draw.circle(
            screen, (88, 53, 12),
            (cx, cy), 12
        )

        # Rotating hexagonal frame
        hex_points = []

        for i in range(6):
            a = math.pi / 3 * i + phase * 0.2
            hex_points.append((
                int(cx + 13 * math.cos(a)),
                int(cy + 13 * math.sin(a))
            ))

        pygame.draw.polygon(
            screen, (190, 125, 35),
            hex_points, 1
        )

        # Metallic coin body
        pygame.draw.circle(
            screen, (110, 65, 15),
            (cx, cy + 1), radius + 2
        )

        pygame.draw.circle(
            screen, (245, 165, 38),
            (cx, cy), radius
        )

        pygame.draw.circle(
            screen, (255, 220, 125),
            (cx, cy), radius - 2, 1
        )

        # Energy core
        pygame.draw.polygon(
            screen, (255, 248, 210),
            [
                (cx, cy - 4),
                (cx + 3, cy),
                (cx, cy + 4),
                (cx - 3, cy)
            ]
        )

        pygame.draw.circle(
            screen, (255, 255, 245),
            (cx, cy), 1
        )

        # Floating particles
        for side in (-1, 1):
            particle_x = cx + side * 11
            particle_y = cy + int(
                math.sin(phase + side) * 5
            )

            pygame.draw.circle(
                screen, (255, 210, 120),
                (particle_x, particle_y), 1
            )

    # --------------------------------------------------
    # TERMINAL
    # --------------------------------------------------
    tx, ty = cell_center(terminal)

    terminal_color = (
        (45, 245, 155)
        if terminal_unlocked
        else (195, 100, 255)
    )

    terminal_pulse = 17 + int(pulse * 3)

    pygame.draw.circle(
        screen, (40, 20, 65),
        (tx, ty), terminal_pulse
    )

    pygame.draw.circle(
        screen, terminal_color,
        (tx, ty), 17, 1
    )

    pygame.draw.rect(
        screen, (9, 19, 37),
        (tx - 11, ty - 11, 22, 22),
        border_radius=5
    )

    pygame.draw.rect(
        screen, terminal_color,
        (tx - 11, ty - 11, 22, 22),
        2, border_radius=5
    )

    pygame.draw.line(
        screen, terminal_color,
        (tx - 5, ty), (tx + 5, ty), 2
    )

    pygame.draw.line(
        screen, terminal_color,
        (tx, ty - 5), (tx, ty + 5), 2
    )

    # --------------------------------------------------
    # EXIT GATE
    # --------------------------------------------------
    ex, ey = cell_center(exit_cell)

    exit_color = (
        (45, 255, 155)
        if exit_unlocked
        else (255, 65, 90)
    )

    pygame.draw.circle(
        screen, (55, 12, 28),
        (ex, ey), 19
    )

    pygame.draw.rect(
        screen, (15, 20, 33),
        (ex - 13, ey - 14, 26, 28),
        border_radius=5
    )

    pygame.draw.rect(
        screen, exit_color,
        (ex - 12, ey - 13, 24, 26),
        2, border_radius=5
    )

    pygame.draw.line(
        screen, exit_color,
        (ex - 6, ey - 7),
        (ex - 6, ey + 7), 2
    )

    pygame.draw.line(
        screen, exit_color,
        (ex + 6, ey - 7),
        (ex + 6, ey + 7), 2
    )

    pygame.draw.circle(
        screen, exit_color,
        (ex, ey), 2
    )

    # --------------------------------------------------
    # SECURITY DRONE
    # --------------------------------------------------
    if enemy_pos is not None:
        enemy_x, enemy_y = cell_center(enemy_pos)

        if len(enemy_path) > 1:
            next_index = max(
                0,
                min(
                    len(enemy_path) - 1,
                    enemy_index + enemy_direction
                )
            )

            target_x, target_y = cell_center(
                enemy_path[next_index]
            )

            angle = math.atan2(
                target_y - enemy_y,
                target_x - enemy_x
            )
        else:
            angle = 0

        drone_pulse = (
            math.sin(now * 0.007) + 1
        ) / 2

        rotation = now * 0.0015

        # Vision cone
        cone_surface = pygame.Surface(
            (320, 320), pygame.SRCALPHA
        )

        cone_points = [(160, 160)]

        for i in range(31):
            a = angle - 0.48 + 0.96 * i / 30

            cone_points.append((
                160 + math.cos(a) * 142,
                160 + math.sin(a) * 142
            ))

        pygame.draw.polygon(
            cone_surface,
            (255, 35, 65, 28),
            cone_points
        )

        pygame.draw.lines(
            cone_surface,
            (255, 65, 90, 100),
            False, cone_points[1:], 1
        )

        screen.blit(
            cone_surface,
            (enemy_x - 160, enemy_y - 160)
        )

        # Radar halo
        pygame.draw.circle(
            screen, (55, 8, 25),
            (enemy_x, enemy_y), 20
        )

        pygame.draw.circle(
            screen, (190, 35, 65),
            (enemy_x, enemy_y),
            16 + int(drone_pulse * 2), 1
        )

        # Radar markers
        for i in range(4):
            a = rotation + i * math.pi / 2

            rx = int(enemy_x + math.cos(a) * 18)
            ry = int(enemy_y + math.sin(a) * 18)

            pygame.draw.circle(
                screen, (255, 95, 120),
                (rx, ry), 1
            )

        # Drone shadow
        pygame.draw.ellipse(
            screen, (2, 4, 12),
            (enemy_x - 18, enemy_y + 10, 36, 9)
        )

        # Twin propulsion units
        for side in (-1, 1):
            sx = enemy_x + side * 13

            pygame.draw.circle(
                screen, (25, 12, 27),
                (sx, enemy_y), 7
            )

            pygame.draw.circle(
                screen, (125, 28, 50),
                (sx, enemy_y), 5
            )

            pygame.draw.circle(
                screen, (255, 75, 100),
                (sx, enemy_y), 2
            )

            pygame.draw.line(
                screen, (255, 100, 120),
                (sx, enemy_y + 5),
                (sx, enemy_y + 9 + int(drone_pulse * 2)),
                2
            )

        # Armored chassis
        body_points = []

        for i in range(6):
            a = math.pi / 3 * i

            body_points.append((
                int(enemy_x + math.cos(a) * 12),
                int(enemy_y + math.sin(a) * 12)
            ))

        pygame.draw.polygon(
            screen, (24, 11, 25),
            body_points
        )

        pygame.draw.polygon(
            screen, (145, 32, 58),
            body_points, 2
        )

        # Inner mechanical core
        pygame.draw.circle(
            screen, (48, 15, 30),
            (enemy_x, enemy_y), 8
        )

        pygame.draw.circle(
            screen, (205, 42, 70),
            (enemy_x, enemy_y), 6
        )

        # Scanning eye
        pygame.draw.circle(
            screen, (255, 65, 95),
            (enemy_x, enemy_y), 4
        )

        pygame.draw.circle(
            screen, (255, 230, 235),
            (enemy_x, enemy_y), 2
        )

        # Direction sensor
        sensor_x = int(
            enemy_x + math.cos(angle) * 10
        )

        sensor_y = int(
            enemy_y + math.sin(angle) * 10
        )

        pygame.draw.circle(
            screen, (255, 130, 150),
            (sensor_x, sensor_y), 2
        )

    # --------------------------------------------------
    # PLAYER ROBOT
    # --------------------------------------------------
    px, py = cell_center(player)

    # Energy aura
    pygame.draw.circle(
        screen, (0, 55, 85),
        (px, py), 21
    )

    pygame.draw.circle(
        screen, (0, 205, 240),
        (px, py), 18, 1
    )

    # Shadow
    pygame.draw.ellipse(
        screen, (2, 10, 24),
        (px - 15, py + 8, 30, 9)
    )

    # Legs
    pygame.draw.line(
        screen, (15, 75, 105),
        (px - 5, py + 7),
        (px - 7, py + 12), 4
    )

    pygame.draw.line(
        screen, (15, 75, 105),
        (px + 5, py + 7),
        (px + 7, py + 12), 4
    )

    pygame.draw.ellipse(
        screen, (5, 25, 45),
        (px - 12, py + 9, 10, 6)
    )

    pygame.draw.ellipse(
        screen, (5, 25, 45),
        (px + 2, py + 9, 10, 6)
    )

    # Arms
    pygame.draw.line(
        screen, (20, 105, 145),
        (px - 9, py - 5),
        (px - 13, py + 4), 5
    )

    pygame.draw.line(
        screen, (20, 105, 145),
        (px + 9, py - 5),
        (px + 13, py + 4), 5
    )

    pygame.draw.circle(
        screen, (55, 220, 245),
        (px - 13, py + 4), 3
    )

    pygame.draw.circle(
        screen, (55, 220, 245),
        (px + 13, py + 4), 3
    )

    # Body armor
    pygame.draw.rect(
        screen, (4, 28, 48),
        (px - 10, py - 8, 20, 19),
        border_radius=5
    )

    pygame.draw.rect(
        screen, (35, 175, 210),
        (px - 9, py - 8, 18, 18),
        2, border_radius=5
    )

    # Chest core
    pygame.draw.circle(
        screen, (0, 95, 135),
        (px, py + 1), 5
    )

    pygame.draw.circle(
        screen, (75, 245, 255),
        (px, py + 1), 3
    )

    pygame.draw.circle(
        screen, (235, 255, 255),
        (px, py + 1), 1
    )

    # Helmet
    pygame.draw.rect(
        screen, (8, 38, 60),
        (px - 12, py - 20, 24, 17),
        border_radius=7
    )

    pygame.draw.rect(
        screen, (45, 205, 240),
        (px - 12, py - 20, 24, 17),
        2, border_radius=7
    )

    # Helmet modules
    pygame.draw.rect(
        screen, (20, 115, 155),
        (px - 15, py - 15, 4, 8),
        border_radius=2
    )

    pygame.draw.rect(
        screen, (20, 115, 155),
        (px + 11, py - 15, 4, 8),
        border_radius=2
    )

    # Visor
    pygame.draw.rect(
        screen, (0, 15, 35),
        (px - 9, py - 16, 18, 9),
        border_radius=3
    )

    pygame.draw.line(
        screen, (75, 235, 255),
        (px - 7, py - 14),
        (px + 7, py - 14), 1
    )

    # Eyes
    pygame.draw.circle(
        screen, (100, 250, 255),
        (px - 4, py - 12), 2
    )

    pygame.draw.circle(
        screen, (100, 250, 255),
        (px + 4, py - 12), 2
    )

    # Antenna
    pygame.draw.line(
        screen, (50, 190, 225),
        (px, py - 20),
        (px + 3, py - 25), 2
    )

    pygame.draw.circle(
        screen, (100, 245, 255),
        (px + 3, py - 25), 2
    )

    # --------------------------------------------------
    # DASHBOARD PANELS
    # --------------------------------------------------
    left_panel = pygame.Rect(24, 125, 180, 425)
    right_panel = pygame.Rect(996, 125, 180, 425)

    for panel_rect in (left_panel, right_panel):

        # Shadow
        pygame.draw.rect(
            screen, (1, 4, 12),
            panel_rect.move(0, 6),
            border_radius=13
        )

        # Panel body
        pygame.draw.rect(
            screen, (7, 16, 31),
            panel_rect,
            border_radius=13
        )

        # Inner border
        pygame.draw.rect(
            screen, (18, 43, 62),
            panel_rect.inflate(-5, -5),
            1, border_radius=10
        )

        # Outer border
        pygame.draw.rect(
            screen, (36, 105, 140),
            panel_rect, 1,
            border_radius=13
        )

        # Neon header accent
        pygame.draw.line(
            screen, (55, 205, 235),
            (panel_rect.x + 16, panel_rect.y + 2),
            (panel_rect.right - 16, panel_rect.y + 2),
            2
        )

    # --------------------------------------------------
    # LEFT PANEL - MISSION
    # --------------------------------------------------
    text(
        "MISSION", font_title,
        (65, 220, 255), (114, 158)
    )

    pygame.draw.line(
        screen, (35, 100, 140),
        (43, 185), (185, 185), 1
    )

    text(
        f"LEVEL {level:02d}", font_title,
        (255, 200, 75), (114, 220)
    )

    text(
        "PRIMARY OBJECTIVE", font_small,
        (115, 155, 190), (114, 270)
    )

    # Mission steps
    mission_items = [
        ("01", "FIND TERMINAL"),
        ("02", "SOLVE THE QUIZ"),
        ("03", "UNLOCK THE EXIT")
    ]

    for i, (number, label) in enumerate(mission_items):
        y = 305 + i * 38

        pygame.draw.circle(
            screen, (15, 50, 72),
            (52, y), 10
        )

        pygame.draw.circle(
            screen, (45, 160, 195),
            (52, y), 10, 1
        )

        text(
            number, font_small,
            (85, 210, 230), (52, y)
        )

        text(
            label, font_small,
            (215, 225, 240), (121, y)
        )

    pygame.draw.line(
        screen, (35, 100, 140),
        (43, 380), (185, 380), 1
    )

    text(
        "TERMINAL", font_small,
        (130, 160, 190), (114, 410)
    )

    text(
        "UNLOCKED" if terminal_unlocked else "LOCKED",
        font_small,
        (55, 245, 145) if terminal_unlocked
        else (205, 100, 255),
        (114, 438)
    )

    text(
        "EXIT GATE", font_small,
        (130, 160, 190), (114, 478)
    )

    text(
        "OPEN" if exit_unlocked else "SEALED",
        font_small,
        (55, 245, 145) if exit_unlocked
        else (255, 75, 95),
        (114, 505)
    )

    # --------------------------------------------------
    # RIGHT PANEL - PLAYER STATUS
    # --------------------------------------------------
    text(
        "STATUS", font_title,
        (65, 220, 255), (1086, 158)
    )

    pygame.draw.line(
        screen, (35, 100, 140),
        (1015, 185), (1157, 185), 1
    )

    text(
        "SCORE", font_small,
        (130, 160, 190), (1086, 220)
    )

    text(
        str(score), font_title,
        (180, 135, 255), (1086, 250)
    )

    pygame.draw.line(
        screen, (25, 65, 90),
        (1018, 278), (1154, 278), 1
    )

    text(
        "LIVES", font_small,
        (130, 160, 190), (1086, 300)
    )

    for i in range(3):
        color = (
            (255, 65, 105)
            if i < lives
            else (65, 45, 65)
        )

        pygame.draw.circle(
            screen, (65, 15, 35),
            (1048 + i * 36, 335), 11
        )

        pygame.draw.circle(
            screen, color,
            (1048 + i * 36, 335), 8
        )

    pygame.draw.line(
        screen, (25, 65, 90),
        (1018, 365), (1154, 365), 1
    )

    text(
        "COLLECTED ENERGY", font_small,
        (130, 160, 190), (1086, 390)
    )

    text(
        f"{collected_coins:02d} / {LEVEL_CONFIG.get(level, LEVEL_CONFIG[10])['coins']:02d}",
        font_title, (255, 200, 65), (1086, 420)
    )

    pygame.draw.line(
        screen, (25, 65, 90),
        (1018, 445), (1154, 445), 1
    )

    text(
        "QUIZ PROGRESS", font_small,
        (130, 160, 190), (1086, 475)
    )

    text(
        f"{question_number}/10",
        font_title, (65, 220, 255), (1086, 505)
    )

    # --------------------------------------------------
    # FOOTER - CONTROL BAR
    # --------------------------------------------------
    footer = pygame.Rect(24, 590, 1152, 55)

    pygame.draw.rect(
        screen, (4, 11, 24),
        footer, border_radius=10
    )

    pygame.draw.rect(
        screen, (28, 85, 115),
        footer, 1, border_radius=10
    )

    pygame.draw.line(
        screen, (50, 190, 225),
        (footer.x + 18, footer.y + 2),
        (footer.x + 95, footer.y + 2), 2
    )

    controls = [
        ("WASD / ARROWS", "MOVE", 175),
        ("E", "ACCESS TERMINAL", 465),
        ("ENTER", "EXIT", 755),
        ("ESC", "MENU", 1030)
    ]

    for key, action, x in controls:
        pygame.draw.rect(
            screen, (13, 34, 52),
            (x - 65, 605, 65, 25),
            border_radius=5
        )

        pygame.draw.rect(
            screen, (38, 105, 140),
            (x - 65, 605, 65, 25),
            1, border_radius=5
        )

        text(
            key, font_small,
            (100, 220, 245), (x - 32, 617)
        )

        text(
            action, font_small,
            (170, 190, 210), (x + 65, 617)
        )


def draw_quiz():
    panel("CYBER TERMINAL CHALLENGE")
    q, options, correct = questions[question_number]
    elapsed = (pygame.time.get_ticks() - question_start) / 1000
    remaining = max(0, 10 - elapsed)

    text(f"CHALLENGE {question_number+1}/10     SCORE: {score}     LIVES: {lives}",
         font, WHITE, (600, 165))
    bar = pygame.Rect(280, 205, 640, 15)
    pygame.draw.rect(screen, (45, 55, 80), bar, border_radius=7)
    pygame.draw.rect(screen, RED if remaining < 3 else CYAN,
                     (bar.x, bar.y, int(bar.width*remaining/10), bar.height),
                     border_radius=7)
    text(f"{remaining:.1f} SECONDS", font_small, WHITE, (600, 240))
    text(q, font_title, WHITE, (600, 300))

    global buttons
    buttons = []
    for i, option in enumerate(options):
        rect = pygame.Rect(300, 355+i*58, 600, 45)
        buttons.append((str(i+1)+". "+option, rect))
        color = PURPLE if rect.collidepoint(pygame.mouse.get_pos()) else (25, 38, 70)
        pygame.draw.rect(screen, color, rect, border_radius=8)
        pygame.draw.rect(screen, CYAN, rect, 1, border_radius=8)
        text(str(i+1)+". "+option, font, WHITE, rect.center)

    if remaining <= 0:
        lose_life()

def lose_life():
    global lives, quiz_active, message, message_until, screen_name
    lives -= 1
    quiz_active = False
    screen_name = "game"
    message = "TIME OUT! ONE LIFE LOST"
    message_until = pygame.time.get_ticks() + 1400
    if lives <= 0:
        finish_game(False)

def answer_question(index):
    global score, question_number, quiz_active, terminal_unlocked
    global exit_unlocked, message, message_until, screen_name, lives

    if not quiz_active or question_number >= len(questions):
        return

    if index == questions[question_number][2]:
        score += 10
        question_number += 1

        if question_number >= len(questions):
            terminal_unlocked = True
            exit_unlocked = True
            message = "ALL 10 CHALLENGES CLEARED! EXIT UNLOCKED"
        else:
            message = f"CORRECT! CHALLENGE {question_number}/10 CLEARED"
    else:
        lives -= 1
        message = "WRONG ANSWER! ONE LIFE LOST"

    quiz_active = False
    screen_name = "game"
    message_until = pygame.time.get_ticks() + 2500

    if lives <= 0:
        finish_game(False)


def finish_game(won):
    global screen_name
    screen_name = "victory" if won else "gameover"


def complete_level():
    global screen_name, max_unlocked_level
    max_unlocked_level = max(max_unlocked_level, min(10, level + 1))
    save_progress()
    screen_name = "level_complete"


def draw_level_complete():
    screen.fill(DARK)

    now = pygame.time.get_ticks()
    pulse = (math.sin(now * 0.004) + 1) / 2
    glow = int(190 + pulse * 65)

    panel(f"MISSION ACCOMPLISHED - {LEVEL_CONFIG[level]['name']}")

    title_font = pygame.font.SysFont("arial", 42, bold=True)
    info_font = pygame.font.SysFont("arial", 22, bold=True)

    title = title_font.render(
        f"LEVEL {level} - {LEVEL_CONFIG[level]['name']} COMPLETED", True, (glow, 255, 190)
    )
    screen.blit(title, title.get_rect(center=(600, 245)))

    pygame.draw.rect(
        screen, (10, 22, 42),
        (280, 300, 640, 125), border_radius=15
    )
    pygame.draw.rect(
        screen, CYAN, (280, 300, 640, 125),
        2, border_radius=15
    )

    text(f"FINAL SCORE: {score}", info_font, CYAN, (440, 335))
    text(f"COINS COLLECTED: {collected_coins}",
         info_font, (255, 205, 65), (760, 335))
    text(f"REMAINING LIVES: {lives}/3",
         info_font, GREEN, (600, 390))

    global buttons
    next_label = "VIEW FINAL RESULTS" if level >= 10 else "NEXT LEVEL"

    buttons = [
        (next_label, pygame.Rect(300, 475, 280, 58)),
        ("MAIN MENU", pygame.Rect(620, 475, 280, 58))
    ]

    for label, rect in buttons:
        pygame.draw.rect(screen, (15, 32, 58), rect, border_radius=10)
        pygame.draw.rect(screen, CYAN, rect, 2, border_radius=10)
        text(label, font, WHITE, rect.center)

def next_level():
    global level, question_number, quiz_active, screen_name
    global max_unlocked_level, collected_coins

    if level >= 10:
        finish_game(True)
        return

    level += 1
    max_unlocked_level = max(max_unlocked_level, level)
    save_progress()

    question_number = 0
    collected_coins = 0
    make_maze()
    screen_name = "game"
    quiz_active = False

def draw_result(won):
    screen.fill(DARK)
    panel("MAZE ESCAPED!" if won else "GAME OVER")
    text("CONGRATULATIONS! YOU ESCAPED THE CYBER MAZE!" if won
         else "THE CYBER MAZE WON THIS TIME!", font_title,
         GREEN if won else RED, (600, 270))
    text(f"FINAL SCORE: {score}", font_title, CYAN, (600, 345))
    text(f"LEVEL REACHED: {level}/10", font, WHITE, (600, 395))
    global buttons
    buttons = [
        ("PLAY AGAIN", pygame.Rect(300, 475, 260, 55)),
        ("MAIN MENU", pygame.Rect(640, 475, 260, 55))
    ]
    for label, rect in buttons:
        pygame.draw.rect(screen, (20, 35, 65), rect, border_radius=9)
        pygame.draw.rect(screen, CYAN, rect, 2, border_radius=9)
        text(label, font, WHITE, rect.center)


def move_player(dx, dy):
    global player, coins, score, collected_coins, message, message_until
    nx, ny = player[0] + dx, player[1] + dy
    if 0 <= nx < COLS and 0 <= ny < ROWS and maze[ny][nx] == 0:
        player = [nx, ny]
        if (nx, ny) in coins:
            coins.remove((nx, ny))
            play_sfx(coin_sound)
            collected_coins += 1
            score = min(100, score + 2)
            message = "ENERGY COIN COLLECTED! +2 BONUS"
            message_until = pygame.time.get_ticks() + 1100

def draw_level_select():
    screen.fill(DARK)
    panel("SELECT YOUR LEVEL")

    text(
        f"UNLOCKED: {max_unlocked_level}/10",
        font, GREEN, (600, 165)
    )
    text(
        "Choose an available mission to begin.",
        font_small, (150, 190, 210), (600, 202)
    )

    global buttons
    buttons = []

    for i in range(10):
        row, col = divmod(i, 5)
        rect = pygame.Rect(125 + col * 195, 245 + row * 112, 165, 78)
        unlocked = i + 1 <= max_unlocked_level
        label = f"LEVEL {i + 1}" if unlocked else f"LEVEL {i + 1}  LOCKED"
        buttons.append((label, rect))

        fill = (12, 48, 65) if unlocked else (25, 27, 40)
        border = CYAN if unlocked else (75, 80, 95)
        color = WHITE if unlocked else (115, 120, 135)

        pygame.draw.rect(screen, fill, rect, border_radius=10)
        pygame.draw.rect(screen, border, rect, 2, border_radius=10)
        text(label, font_small, color, rect.center)

    back_rect = pygame.Rect(450, 505, 300, 55)
    buttons.append(("BACK TO HOME", back_rect))
    pygame.draw.rect(screen, (20, 35, 65), back_rect, border_radius=9)
    pygame.draw.rect(screen, CYAN, back_rect, 2, border_radius=9)
    text("BACK TO HOME", font, WHITE, back_rect.center)


def click_button(pos):
    global screen_name, music_on, quiz_active
    for i, (label, rect) in enumerate(buttons):
        if rect.collidepoint(pos):
            if screen_name == "home":
                if i == 0:
                    start_game()
                elif i == 1:
                    screen_name = "levels"
                elif i == 2:
                    screen_name = "info"
                elif i == 3:
                    screen_name = "settings"
                else:
                    pygame.quit()
                    sys.exit()
            elif screen_name == "quiz":
                answer_question(i)
            elif screen_name == "level_complete":
                if i == 0:
                    next_level()
                else:
                    screen_name = "home"
            elif screen_name in ("victory", "gameover"):
                if i == 0:
                    start_game()
                else:
                    screen_name = "home"
            elif screen_name == "levels":
                if i < 10:
                    selected = i + 1
                    if selected <= max_unlocked_level:
                        start_game(selected)
                else:
                    screen_name = "home"
            elif screen_name == "info":
                if label == "BACK TO HOME":
                    screen_name = "home"

            elif screen_name == "settings":
                if label == "TOGGLE MUSIC":
                    music_on = not music_on
                    pygame.mixer.music.set_volume(.22 if music_on else 0)
                elif label == "BACK TO HOME":
                    screen_name = "home"

def draw_simple_page(title, lines):
    panel(title)
    for i, line in enumerate(lines):
        text(line, font, WHITE, (600, 250+i*55))
    global buttons
    buttons = [("BACK TO HOME", pygame.Rect(450, 520, 300, 55))]
    pygame.draw.rect(screen, (20, 35, 65), buttons[0][1], border_radius=8)
    pygame.draw.rect(screen, CYAN, buttons[0][1], 2, border_radius=8)
    text("BACK TO HOME", font, WHITE, buttons[0][1].center)

running = True

def keep_background_music_playing():
    try:
        if music_on:
            pygame.mixer.music.set_volume(0.25)
            if not pygame.mixer.music.get_busy():
                pygame.mixer.music.play(-1)
        else:
            pygame.mixer.music.set_volume(0.0)
    except pygame.error:
        pass


def update_enemy():
    global enemy_index, enemy_direction, enemy_pos, enemy_last_move
    global lives, player, message, message_until, enemy_hit_until, last_laser_sound

    if not enemy_path:
        return

    now = pygame.time.get_ticks()

    # Restrained targeting pulse; never trigger it every frame.
    if enemy_pos is not None:
        target_distance = abs(enemy_pos[0] - player[0]) + abs(enemy_pos[1] - player[1])
        if 0 < target_distance <= 4 and now - last_laser_sound >= 900:
            play_sfx(laser_sound)
            last_laser_sound = now

    enemy_interval = LEVEL_CONFIG.get(level, LEVEL_CONFIG[10])["speed"]
    if now - enemy_last_move >= enemy_interval:
        enemy_index += enemy_direction
        if enemy_index >= len(enemy_path) - 1:
            enemy_index = len(enemy_path) - 1
            enemy_direction = -1
        elif enemy_index <= 0:
            enemy_index = 0
            enemy_direction = 1
        enemy_pos = enemy_path[enemy_index]
        enemy_last_move = now

    if enemy_pos == tuple(player) and now >= enemy_hit_until:
        play_sfx(explosion_sound)
        lives -= 1
        player = [1, 1]
        enemy_hit_until = now + 1500
        message = "ENEMY ATTACK! ONE LIFE LOST"
        message_until = now + 1400
        if lives <= 0:
            finish_game(False)

while running:
    keep_background_music_playing()
    dt = clock.tick(FPS)
    mouse = pygame.mouse.get_pos()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if screen_name != "home":
                    screen_name = "home"
                    quiz_active = False

            if screen_name == "quiz":
                if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                    answer_question(event.key - pygame.K_1)

            if screen_name == "game" and not quiz_active:
                if event.key in (pygame.K_UP, pygame.K_w):
                    move_player(0, -1)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    move_player(0, 1)
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    move_player(-1, 0)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    move_player(1, 0)
                elif event.key == pygame.K_e:
                    print(f"DEBUG E PRESSED | Screen={screen_name} | Player={player} | Terminal={terminal} | Unlocked={terminal_unlocked}")
                    if (abs(player[0] - terminal[0]) + abs(player[1] - terminal[1]) <= 1) and not terminal_unlocked:
                        if question_number < 10:
                            quiz_active = True
                            question_start = pygame.time.get_ticks()
                            screen_name = "quiz"
                            print("QUIZ SCREEN ACTIVE")
                elif event.key == pygame.K_RETURN:
                    exit_distance = (
                        abs(player[0] - exit_cell[0])
                        + abs(player[1] - exit_cell[1])
                    )
                    print(
                        f"ENTER PRESSED | Player={player} | "
                        f"Exit={exit_cell} | Distance={exit_distance} | "
                        f"Unlocked={exit_unlocked}"
                    )
                    if exit_distance <= 1 and (exit_unlocked or terminal_unlocked):
                        print(f"LEVEL {level} COMPLETED")
                        complete_level()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            click_button(event.pos)

    if screen_name == "home":
        draw_menu(mouse)

    elif screen_name == "game":
        update_enemy()
        draw_maze()
        if (abs(player[0] - terminal[0]) + abs(player[1] - terminal[1]) <= 1) and not terminal_unlocked:
            text("PRESS E TO ACCESS TERMINAL", font_small, PURPLE, (600, 60))
        if tuple(player) == exit_cell:
            if exit_unlocked:
                text("PRESS ENTER TO COMPLETE LEVEL", font_small, GREEN, (600, 60))
            else:
                text("EXIT LOCKED - SOLVE THE TERMINAL", font_small, RED, (600, 60))
        if terminal_unlocked:
            exit_unlocked = True
        if message and pygame.time.get_ticks() < message_until:
            text(message, font_title, GREEN if "CORRECT" in message else RED, (600, 75))
            text(f"SCORE: {score}     LIVES: {lives}", font, WHITE, (600, 115))

    elif screen_name == "quiz":
        draw_quiz()

    elif screen_name == "info":
        draw_simple_page("HOW TO PLAY", [
            "Explore the maze using WASD or Arrow Keys.",
            "Find the purple terminal and press E.",
            "Answer the question within 10 seconds.",
            "Correct answers unlock the green exit.",
            "Reach the exit and press ENTER for next level.",
            "You have 3 lives. Complete all 10 levels!"
        ])

    elif screen_name == "levels":
        draw_level_select()

    elif screen_name == "settings":
        draw_simple_page("SETTINGS", [
            "Click the music toggle below to change volume.",
            "Music: " + ("ON" if music_on else "OFF")
        ])
        buttons = [
            ("TOGGLE MUSIC", pygame.Rect(450, 440, 300, 50)),
            ("BACK TO HOME", pygame.Rect(450, 520, 300, 55))
        ]
        for label, rect in buttons:
            pygame.draw.rect(screen, (20, 35, 65), rect, border_radius=8)
            pygame.draw.rect(screen, CYAN, rect, 2, border_radius=8)
            text(label, font, WHITE, rect.center)

    elif screen_name == "level_complete":
        draw_level_complete()

    elif screen_name == "victory":
        draw_result(True)

    elif screen_name == "gameover":
        draw_result(False)

    pygame.display.flip()

pygame.quit()
sys.exit()
