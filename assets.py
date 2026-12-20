import pygame

from settings import screen, TILE_SIZE, SKINS, user_data
from utils import resource_path, sound, load_and_scale_image


pygame.mixer.music.load(resource_path('Sounds/sound.ogg'))


# ---------------- Ресурси ----------------
class Files:
    shot = sound('shot.wav')
    explosion = sound('exp.flac')
    spike_sound = sound('spike.wav')
    if shot:
        shot.set_volume(user_data.get("sfx_volume", 0.5))
    if explosion:
        explosion.set_volume(user_data.get("sfx_volume", 0.5))
    if spike_sound:
        spike_sound.set_volume(user_data.get("sfx_volume", 0.5))

    background = load_and_scale_image("backgr.png", screen.get_size())

    default = load_and_scale_image("fog.png", (70, 70))
    kotost = load_and_scale_image("kotost.png", (80, 80))
    zhurnost = load_and_scale_image("zhurnost.png", (80, 80))

    tur1 = load_and_scale_image("tur1.png", (160, 160))
    tur2 = load_and_scale_image("tur2.png", (170, 170))
    tur3 = load_and_scale_image("tur3.png", (180, 180))
    tur4 = load_and_scale_image("tur4.png", (190, 190))
    tur5 = load_and_scale_image("tur5.png", (200, 220))

    spider = load_and_scale_image("spider.png", (70, 70))
    mega_spider = load_and_scale_image("megaspider.png", (85, 85))

    king_spider = load_and_scale_image("king_spider.png", (170, 170))
    imperator_spider = load_and_scale_image("imperator_spider.png", (200, 200))
    web_img = load_and_scale_image("web.png", (50, 50))

    base = load_and_scale_image("base.png", (500, 500))
    spawn = load_and_scale_image("spawn.png", (450, 450))
    road = load_and_scale_image("road.png", (80, 80))

    sg0 = load_and_scale_image("sg.png", (80, 130))
    sg1 = load_and_scale_image("sg1.png", (80, 130))
    sg2 = load_and_scale_image("sg2.png", (80, 130))
    grass = load_and_scale_image("grass1.png", (TILE_SIZE, TILE_SIZE))
    el = load_and_scale_image("el2.png", (587, 575))

    artur_shop = load_and_scale_image("artur_shop.png", (150, 150))
    mine_img = load_and_scale_image("mine.png", (60, 60))
    wall_img = load_and_scale_image("wall.png", (80, 80))
    spike_img = load_and_scale_image("spike.png", (70, 70))


for key, data in SKINS.items():
    if key == 'default': continue
    img = load_and_scale_image(data['file'], (70, 70))
    if not img: img = Files.default
    setattr(Files, key, img)
