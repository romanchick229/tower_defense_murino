import os
import sys
import json
from pathlib import Path

import pygame


def get_save_path():
    if os.name == 'nt':  # Windows
        appdata = os.getenv('APPDATA')
        save_dir = os.path.join(appdata, 'TowerDefense')
    else:  # Linux/Mac
        home = str(Path.home())
        save_dir = os.path.join(home, '.yourgamename')

    os.makedirs(save_dir, exist_ok=True)
    return os.path.join(save_dir, 'user_data.json')


SAVE_FILE = get_save_path()


def load_user_data():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as f:
                data = json.load(f)
                if "music_volume" not in data:
                    data["music_volume"] = 0.5
                if "sfx_volume" not in data:
                    data["sfx_volume"] = 0.5
                return data
        except:
            pass
    return {"gems": 150000, "owned_skins": ["default"], "current_skin": "default", "music_volume": 0.5, "sfx_volume": 0.5}


def save_user_data(data):
    try:
        with open(SAVE_FILE, "w") as f:
            json.dump(data, f)
    except Exception as e:
        print(f"Error saving data: {e}")


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def sound(filename):
    try:
        sound1 = pygame.mixer.Sound(resource_path(f'Sounds/{filename}'))
        return sound1
    except:
        return None


def load_and_scale_image(filename, size):
    path = resource_path(f'Images/{filename}')
    if not os.path.exists(path):
        surf = pygame.Surface(size)
        if 'shop' in filename:
            surf.fill((100, 50, 20))
        elif 'mine' in filename:
            surf.fill((50, 0, 0))
        elif 'wall' in filename:
            surf.fill((100, 100, 100))
        elif 'spike' in filename:
            surf.fill((200, 200, 200))
        elif 'king' in filename:
            surf.fill((100, 0, 200))
        elif 'imperator' in filename:
            surf.fill((50, 0, 50))
        elif 'web' in filename:
            surf.fill((200, 200, 255))
        else:
            if 'player' in filename and filename != 'player.png':
                print(f"Warning: {filename} not found, using default.")
                path = resource_path('player.png')
                if os.path.exists(path):
                    img = pygame.image.load(path).convert_alpha()
                    return pygame.transform.scale(img, size)
            return surf

    try:
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(img, size)
    except:
        return pygame.Surface(size)
