"""Допоміжні функції.

Тут зібрано все, що не належить безпосередньо до ігрової логіки:
  - збереження та завантаження даних гравця (гемси, скіни, гучність);
  - пошук файлів ресурсів (працює і зі звичайним запуском, і зі зборкою PyInstaller);
  - завантаження звуків і картинок.
"""
import os
import sys
import json
from pathlib import Path

import pygame


def get_save_path():
    """Повертає повний шлях до файлу збереження.

    Папка збереження створюється, якщо її ще не існує.
    """
    if os.name == 'nt':  # Windows
        appdata_dir = os.getenv('APPDATA')
        save_dir = os.path.join(appdata_dir, 'TowerDefense')
    else:  # Linux/Mac
        home_dir = str(Path.home())
        save_dir = os.path.join(home_dir, '.yourgamename')

    os.makedirs(save_dir, exist_ok=True)
    return os.path.join(save_dir, 'user_data.json')


# Шлях до файлу збереження обчислюється один раз при запуску гри
SAVE_FILE = get_save_path()


def load_user_data():
    """Читає дані гравця з файлу збереження.

    Якщо файлу немає або він пошкоджений — повертає дані нового гравця.
    """
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, "r") as save_file:
                saved_data = json.load(save_file)
                # У старих збереженнях може не бути налаштувань гучності — додаємо їх
                if "music_volume" not in saved_data:
                    saved_data["music_volume"] = 0.5
                if "sfx_volume" not in saved_data:
                    saved_data["sfx_volume"] = 0.5
                return saved_data
        except:
            pass
    # Дані нового гравця: стартові гемси, лише базовий скін, гучність 50%
    return {"gems": 50, "owned_skins": ["default"], "current_skin": "default", "music_volume": 0.5, "sfx_volume": 0.5}


def save_user_data(data_to_save):
    """Записує дані гравця у файл збереження."""
    try:
        with open(SAVE_FILE, "w") as save_file:
            json.dump(data_to_save, save_file)
    except Exception as error:
        print(f"Error saving data: {error}")


def resource_path(relative_path):
    """Повертає абсолютний шлях до ресурсу.

    У зібраній програмі (PyInstaller) ресурси лежать у тимчасовій папці sys._MEIPASS,
    а під час звичайного запуску — поруч із цим файлом.
    """
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def load_sound(filename):
    """Завантажує звук із папки Sounds. Якщо файл не вдалося завантажити — повертає None."""
    try:
        loaded_sound = pygame.mixer.Sound(resource_path(f'Sounds/{filename}'))
        return loaded_sound
    except:
        return None


def load_and_scale_image(filename, size):
    """Завантажує картинку з папки Images і масштабує її до розміру size.

    Якщо файлу немає — створюється однотонна заглушка, колір якої залежить від назви файлу.
    """
    path = resource_path(f'Images/{filename}')
    if not os.path.exists(path):
        # Файлу немає: малюємо кольорову заглушку замість текстури
        placeholder = pygame.Surface(size)
        # Кольори заглушок для предметів покращення, поки немає картинок
        item_colors = {'turbo.png': (255, 200, 0), 'fire.png': (230, 80, 20), 'ice.png': (80, 190, 255)}
        # Заглушка логотипу: прозорий фон, золота рамка та назва гри
        if filename == 'logo.png':
            placeholder = pygame.Surface(size, pygame.SRCALPHA)
            pygame.draw.rect(placeholder, (255, 215, 0), placeholder.get_rect(), 4, border_radius=16)
            text = pygame.font.SysFont("Arial", 60, bold=True).render("TOWER DEFENSE MURINO", True, (255, 215, 0))
            # Зменшуємо текст, якщо він не влазить у рамку
            scale = min(1, (size[0] - 30) / text.get_width(), (size[1] - 20) / text.get_height())
            text = pygame.transform.smoothscale(text, (int(text.get_width() * scale), int(text.get_height() * scale)))
            placeholder.blit(text, text.get_rect(center=(size[0] // 2, size[1] // 2)))
            return placeholder
        elif filename in item_colors:
            # Заглушка предмета: квадрат відповідного кольору
            placeholder.fill(item_colors[filename])
        elif 'shop' in filename:
            placeholder.fill((100, 50, 20))
        elif 'mine' in filename:
            placeholder.fill((50, 0, 0))
        elif 'wall' in filename:
            placeholder.fill((100, 100, 100))
        elif 'spike' in filename:
            placeholder.fill((200, 200, 200))
        elif 'king' in filename:
            placeholder.fill((100, 0, 200))
        elif 'imperator' in filename:
            placeholder.fill((50, 0, 50))
        elif 'web' in filename:
            placeholder.fill((200, 200, 255))
        else:
            # Для відсутніх скінів гравця пробуємо взяти стандартний player.png
            if 'player' in filename and filename != 'player.png':
                print(f"Warning: {filename} not found, using default.")
                path = resource_path('player.png')
                if os.path.exists(path):
                    image = pygame.image.load(path).convert_alpha()
                    return pygame.transform.scale(image, size)
            return placeholder

    try:
        image = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(image, size)
    except:
        return pygame.Surface(size)
