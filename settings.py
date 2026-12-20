import pygame

from utils import load_user_data


pygame.init()
pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)


# ---------------- Константи ----------------
info = pygame.display.Info()
W, H = info.current_w, info.current_h
screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
W, H = screen.get_size()
FPS = 60
PLAYER_SPEED = 7
SPIDER_SPAWN_INTERVAL = 2000
START_MONEY = 250
TURRET_COST = 100
MAX_TURRET_LEVEL = 25
ANIM_FRAMES = 5
HOST_PORT = 5555
MAX_PLAYERS = 3

MAP_SCALE = 2.5
WORLD_W = 1600 * MAP_SCALE
WORLD_H = 1200 * MAP_SCALE
TILE_SIZE = 128

# ---------------- Кольори ----------------
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
GRAY = (180, 180, 180)
ELECTRIC = (51, 153, 255)
HOVERBG = (50, 50, 50)
GOLD_COLOR = (255, 215, 0)
UI_BG_COLOR = (20, 20, 30, 230)
BOSS_HP_COLOR = (180, 20, 20)

# ---------------- СИСТЕМА СКІНІВ ----------------
SKINS = {
    'default': {'name': 'Classic', 'price': 0, 'file': 'fog.png'},
    'kotost': {'name': 'Kotost', 'price': 250, 'file': 'kotost.png'},
    'zhurnost': {'name': 'Zhurnost', 'price': 400, 'file': 'zhurnost.png'},
}

user_data = load_user_data()

clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 28, bold=True)
sfont = pygame.font.SysFont("Arial", 20, bold=True)
s1font = pygame.font.SysFont("Arial", 25, bold=True)
lfont = pygame.font.SysFont("Arial", 60)

ORIGINAL_PATH = [(50, 50), (1200, 50), (1200, 400), (200, 400), (200, 800), (1400, 800), (1400, 1100), (50, 1100)]
PATH = [(x * MAP_SCALE, y * MAP_SCALE) for x, y in ORIGINAL_PATH]

ORIGINAL_TURRET_POS = [(700, 100), (1100, 250), (300, 550), (800, 700), (1200, 950)]
TURRET_POSITIONS = [(x * MAP_SCALE, y * MAP_SCALE) for x, y in ORIGINAL_TURRET_POS]

SPAWN_POS = (PATH[0][0] - 300, PATH[0][1] - 200)
BASE_POS = (PATH[-1][0] - 350, PATH[-1][1] - 220)
SHOP_POS = (PATH[0][0] + 1600, PATH[0][1] + 700)


TURRET_MUZZLE_OFFSETS = {'tur1': (0, -45), 'tur2': (0, -55), 'tur3': (0, -65), 'tur4': (0, -68), 'tur5': (0, -85)}
