"""Кеш готових картинок.

Створювати текст, масштабувати чи повертати картинку щокадру дорого.
Тут кожен результат створюється один раз, а далі береться з пам'яті (lru_cache).
"""
from functools import lru_cache

import pygame


@lru_cache(maxsize=512)
def text(font, message, color):
    """Готова картинка з текстом. maxsize обмежує пам'ять: найстаріші написи видаляються."""
    return font.render(message, True, color)


@lru_cache(maxsize=128)
def scaled(image, width, height):
    """Картинка, змінена до розміру width x height."""
    return pygame.transform.scale(image, (width, height))


@lru_cache(maxsize=256)
def rotated(image, angle):
    """Картинка, повернута на angle градусів (кут цілий, тому варіантів небагато)."""
    return pygame.transform.rotate(image, angle)


@lru_cache(maxsize=128)
def white_flash(image):
    """Напівпрозорий білий силует картинки: ним павук "блимає" при влучанні."""
    mask = pygame.mask.from_surface(image)
    return mask.to_surface(setcolor=(255, 255, 255, 150), unsetcolor=(0, 0, 0, 0))


@lru_cache(maxsize=8)
def overlay(width, height, alpha):
    """Чорне напівпрозоре затемнення для паузи та магазину."""
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    surface.fill((0, 0, 0, alpha))
    return surface


@lru_cache(maxsize=4)
def range_circle(radius):
    """Напівпрозоре коло дальності вежі (велика поверхня, тому зберігаємо лише 4 останні)."""
    surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    pygame.draw.circle(surface, (51, 153, 255, 40), (radius, radius), radius)
    return surface
