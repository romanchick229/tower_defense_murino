"""Завантаження ресурсів: музики, звуків і всіх текстур гри.

Усі картинки та звуки зберігаються як атрибути класу Files,
тому до них можна звертатися з будь-якого місця: Files.spider, Files.shot тощо.
Назви атрибутів (tur1, sg0, mine_img ...) використовуються в інших модулях — не змінюйте їх.
"""
import pygame

from settings import screen, TILE_SIZE, SKINS, user_data
from utils import resource_path, load_sound, load_and_scale_image

# Фонова музика (запускається пізніше, у момент початку гри)
pygame.mixer.music.load(resource_path('Sounds/sound.ogg'))


# ---------------- Ресурси ----------------
class Files:
    """Контейнер зі звуками та картинками гри."""

    # --- Звукові ефекти ---
    shot = load_sound('shot.wav')           # постріл вежі
    explosion = load_sound('exp.flac')      # вибух міни
    spike_sound = load_sound('spike.wav')   # спрацювання шипів
    # Гучність ефектів беремо зі збереження гравця
    if shot:
        shot.set_volume(user_data.get("sfx_volume", 0.5))
    if explosion:
        explosion.set_volume(user_data.get("sfx_volume", 0.5))
    if spike_sound:
        spike_sound.set_volume(user_data.get("sfx_volume", 0.5))

    # --- Фон головного меню (на весь екран) ---
    background = load_and_scale_image("backgr.png", screen.get_size())

    # Висота логотипу залежить від висоти екрана (від 80 до 200 пікселів), ширина в 4 рази більша
    logo_height = max(80, min(200, screen.get_height() // 2 - 230))
    logo = load_and_scale_image("logo.png", (min(logo_height * 4, screen.get_width() - 40), logo_height))

    # Картинки предметів покращення (показуються на кнопках у меню вежі)
    turbo_img = load_and_scale_image("turbo.png", (60, 60))
    fire_img = load_and_scale_image("fire.png", (60, 60))
    ice_img = load_and_scale_image("ice.png", (60, 60))

    # --- Скіни гравця ---
    default = load_and_scale_image("fog.png", (70, 70))
    kotost = load_and_scale_image("kotost.png", (80, 80))
    zhurnost = load_and_scale_image("zhurnost.png", (80, 80))

    # --- Вежі: чим вищий рівень, тим більша і складніша картинка ---
    tur1 = load_and_scale_image("tur1.png", (160, 160))
    tur2 = load_and_scale_image("tur2.png", (170, 170))
    tur3 = load_and_scale_image("tur3.png", (180, 180))
    tur4 = load_and_scale_image("tur4.png", (190, 190))
    tur5 = load_and_scale_image("tur5.png", (200, 220))

    # --- Павуки: звичайний і "синій" (mega) ---
    spider = load_and_scale_image("spider.png", (70, 70))
    mega_spider = load_and_scale_image("megaspider.png", (85, 85))

    # --- Боси та їхнє павутиння ---
    king_spider = load_and_scale_image("king_spider.png", (170, 170))
    imperator_spider = load_and_scale_image("imperator_spider.png", (200, 200))
    web_img = load_and_scale_image("web.png", (50, 50))

    # --- Будівлі: база гравців та місце появи ворогів ---
    base = load_and_scale_image("base.png", (500, 500))
    spawn = load_and_scale_image("spawn.png", (450, 450))
    road = load_and_scale_image("road.png", (80, 80))

    # --- Декорації (sg0, sg1, sg2), трава та електричний спалах пострілу ---
    sg0 = load_and_scale_image("sg.png", (80, 130))
    sg1 = load_and_scale_image("sg1.png", (80, 130))
    sg2 = load_and_scale_image("sg2.png", (80, 130))
    grass = load_and_scale_image("grass1.png", (TILE_SIZE, TILE_SIZE))
    el = load_and_scale_image("el2.png", (587, 575))

    # --- Магазин Артура та пастки ---
    artur_shop = load_and_scale_image("artur_shop.png", (150, 150))
    mine_img = load_and_scale_image("mine.png", (60, 60))
    wall_img = load_and_scale_image("wall.png", (80, 80))
    spike_img = load_and_scale_image("spike.png", (70, 70))


# Додаємо в Files картинки всіх скінів із SKINS (крім default — він уже завантажений вище)
# Проходимо по всіх скінах зі словника SKINS
for skin_key, skin_data in SKINS.items():
    if skin_key == 'default':
        continue
    skin_image = load_and_scale_image(skin_data['file'], (70, 70))
    # Якщо картинку не вдалося отримати, беремо стандартну
    if not skin_image:
        skin_image = Files.default
    # Створюємо атрибут Files.<назва скіна>
    setattr(Files, skin_key, skin_image)
