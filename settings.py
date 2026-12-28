"""Налаштування гри.

Модуль ініціалізує pygame, створює вікно (повний екран) і містить усі константи:
розміри екрана, ігровий баланс, кольори, список скінів, шрифти, шлях ворогів та позиції веж.
Імпортується майже всіма іншими модулями.
"""
import pygame

from utils import load_user_data

# Ініціалізація pygame та налаштування звуку
pygame.init()
pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)

# ---------------- Екран і основні константи ----------------
# Спершу дізнаємось розмір монітора, потім створюємо повноекранне вікно
display_info = pygame.display.Info()
SCREEN_WIDTH, SCREEN_HEIGHT = display_info.current_w, display_info.current_h
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
# Беремо фактичний розмір вікна (він міг відрізнятися від запитаного)
SCREEN_WIDTH, SCREEN_HEIGHT = screen.get_size()

FPS = 60                        # кадрів на секунду
PLAYER_SPEED = 7                # швидкість руху гравця (пікселів за кадр)
SPIDER_SPAWN_INTERVAL = 2000    # базовий інтервал появи павуків (мс)
START_MONEY = 250               # гроші гравця на початку гри
TURRET_COST = 100               # ціна будівництва вежі
MAX_TURRET_LEVEL = 25           # максимальний рівень вежі
ANIM_FRAMES = 5                 # скільки кадрів показується постріл вежі
HOST_PORT = 5555                # порт, на якому хост приймає підключення
MAX_PLAYERS = 3                 # максимум гравців у грі (з хостом)

MAP_SCALE = 2.5                 # у скільки разів збільшена карта відносно "базових" координат
WORLD_W = 1600 * MAP_SCALE      # ширина ігрового світу
WORLD_H = 1200 * MAP_SCALE      # висота ігрового світу
TILE_SIZE = 128                 # розмір однієї плитки трави

# ---------------- Кольори (R, G, B) ----------------
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
GRAY = (180, 180, 180)
ELECTRIC = (51, 153, 255)       # колір електричних пострілів та рамок інтерфейсу
HOVER_BG_COLOR = (50, 50, 50)   # фон кнопки/поля при наведенні курсора
GOLD_COLOR = (255, 215, 0)
UI_BG_COLOR = (20, 20, 30, 230)  # напівпрозорий фон панелей (R, G, B, прозорість)
BOSS_HP_COLOR = (180, 20, 20)

# Предмети покращення веж: name - назва, price - ціна, desc - опис у магазині, color - колір ефектів
TURRET_ITEMS = {
    'turbo': {'name': 'Turbo', 'price': 900, 'desc': 'Turret shoots 2x faster', 'color': (255, 200, 0)},
    'fire': {'name': 'Fire Core', 'price': 800, 'desc': 'Turret hits burn enemies', 'color': (230, 80, 20)},
    'ice': {'name': 'Ice Core', 'price': 600, 'desc': 'Turret hits slow enemies', 'color': (80, 190, 255)},
}
# Скільки кадрів горить павук (180 кадрів = 3 секунди при 60 FPS)
BURN_DURATION = 180
# Раз на скільки кадрів вогонь завдає шкоди
BURN_TICK = 30
# Частка шкоди пострілу, яку забирає один "укус" вогню (0.15 = 15%)
BURN_DAMAGE_RATIO = 0.15
# Скільки кадрів діє сповільнення
SLOW_DURATION = 180
# Множник швидкості замороженого павука (0.5 = удвічі повільніше)
SLOW_FACTOR = 0.5

# ---------------- СИСТЕМА СКІНІВ ----------------
# Ключ — внутрішня назва скіна; name — назва в магазині, price — ціна в гемах, file — файл картинки
SKINS = {
    'default': {'name': 'Classic', 'price': 0, 'file': 'fog.png'},
    'kotost': {'name': 'Kotost', 'price': 250, 'file': 'kotost.png'},
    'zhurnost': {'name': 'Zhurnost', 'price': 400, 'file': 'zhurnost.png'},
}

# Дані гравця (гемси, куплені скіни, гучність) — завантажуються з файлу збереження
user_data = load_user_data()

clock = pygame.time.Clock()
# Шрифти різного розміру (усі, крім великого, — жирні)
FONT_MEDIUM = pygame.font.SysFont("Arial", 28, bold=True)     # основний шрифт інтерфейсу
FONT_SMALL = pygame.font.SysFont("Arial", 20, bold=True)      # дрібний текст
FONT_INVENTORY = pygame.font.SysFont("Arial", 25, bold=True)  # список інвентарю
FONT_LARGE = pygame.font.SysFont("Arial", 60)                 # заголовки

# ---------------- Шлях ворогів і позиції ----------------
# Точки шляху павуків у "базових" координатах (до масштабування)
ENEMY_PATH_UNSCALED = [(50, 50), (1200, 50), (1200, 400), (200, 400), (200, 800), (1400, 800), (1400, 1100), (50, 1100)]
# Той самий шлях, помножений на масштаб карти
ENEMY_PATH = [(x * MAP_SCALE, y * MAP_SCALE) for x, y in ENEMY_PATH_UNSCALED]

# Місця, де можна будувати вежі (також спочатку в базових координатах)
TURRET_POSITIONS_UNSCALED = [(700, 100), (1100, 250), (300, 550), (800, 700), (1200, 950)]
TURRET_POSITIONS = [(x * MAP_SCALE, y * MAP_SCALE) for x, y in TURRET_POSITIONS_UNSCALED]

# Позиції будівель на карті: точка появи ворогів, база гравців та магазин Артура
SPAWN_POS = (ENEMY_PATH[0][0] - 300, ENEMY_PATH[0][1] - 200)
BASE_POS = (ENEMY_PATH[-1][0] - 350, ENEMY_PATH[-1][1] - 220)
SHOP_POS = (ENEMY_PATH[0][0] + 1600, ENEMY_PATH[0][1] + 700)

# Зміщення дула вежі (від центру) для кожного типу картинки — звідси "вилітає" постріл
TURRET_MUZZLE_OFFSETS = {'tur1': (0, -45), 'tur2': (0, -55), 'tur3': (0, -65), 'tur4': (0, -68), 'tur5': (0, -85)}

# ---------------- Чіт-коди ----------------
CHEAT_MIN_CODES = 0         # найменша кількість кодів на гру
CHEAT_MAX_CODES = 2         # найбільша кількість кодів на гру
CHEAT_CODE_LENGTH = 15      # довжина одного коду