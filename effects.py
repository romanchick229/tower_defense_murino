"""Візуальні ефекти: іскри, спалахи-кільця та червоний екран при ударі по базі.

Ефекти не передаються по мережі. Кожен комп'ютер сам порівнює стан гри
з попереднім кадром (новий постріл, зниклий павук тощо) і створює ефекти у себе.
Тому вони однаково працюють у хоста і в клієнтів та не навантажують мережу.
"""
import random

import pygame

from settings import SCREEN_WIDTH, SCREEN_HEIGHT, ENEMY_PATH, TURRET_ITEMS, ELECTRIC, WHITE, YELLOW, GOLD_COLOR
from assets import Files

MAX_PARTICLES = 350     # обмеження кількості часточок, щоб гра не гальмувала


class Effects:
    """Зберігає всі активні ефекти однієї ігрової сесії."""

    def __init__(self):
        self.particles = []         # [x, y, швидкість x, швидкість y, життя, колір]
        self.rings = []             # [x, y, колір, вік, тривалість, найбільший радіус]
        self.shots = {}             # позиція вежі -> номер останнього пострілу
        self.turrets = {}           # позиція вежі -> (рівень, кількість покращень)
        self.spiders = {}           # номер павука -> (x, y, тип)
        self.traps = {}             # позиція пастки -> (тип, чи вибухнула)
        self.base_hp = None         # HP бази в минулому кадрі
        self.hurt_time = 0          # скільки кадрів ще показувати червону рамку
        # Червона рамка створюється один раз, потім лише змінюється її прозорість
        self.hurt_frame = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.hurt_frame.set_colorkey((0, 0, 0))     # чорний колір вважається прозорим
        pygame.draw.rect(self.hurt_frame, (220, 0, 0), self.hurt_frame.get_rect(), 30)

    def burst(self, x, y, color, count, speed=4):
        """Розкидає count іскор з точки (x, y) у випадкові боки."""
        for _ in range(min(count, MAX_PARTICLES - len(self.particles))):
            self.particles.append([x, y, random.uniform(-speed, speed), random.uniform(-speed, speed),
                                   random.randint(12, 28), color])

    def ring(self, x, y, color, radius, duration=18):
        """Додає кільце, яке росте від центру."""
        self.rings.append([x, y, color, 0, duration, radius])

    def update(self, turrets, spiders, traps, base_hp):
        """Порівнює поточний стан з минулим кадром і створює нові ефекти."""
        # ---- Вежі: постріл, будівництво та покращення ----
        for turret in turrets:
            key = (turret.x, turret.y)
            # Номер пострілу змінився - вежа щойно вистрілила
            if key in self.shots and turret.shot_id != self.shots[key] and turret.target_pos:
                tx, ty = turret.target_pos
                self.burst(tx, ty, ELECTRIC, 7)
                self.burst(tx, ty, WHITE, 3, 2)
                self.ring(tx, ty, ELECTRIC, 28, 10)
                # Додаткові кольорові іскри від вогняного та крижаного ядра
                for boost in turret.boosts:
                    if boost != 'turbo':
                        self.burst(tx, ty, TURRET_ITEMS[boost]['color'], 5, 3)
                # Звук грає один раз на постріл
                if Files.shot:
                    Files.shot.play()
            self.shots[key] = turret.shot_id

            state = (turret.level, len(turret.boosts))
            if self.turrets.get(key) != state:
                self.ring(turret.x, turret.y, GOLD_COLOR, 110, 30)
                self.burst(turret.x, turret.y, YELLOW, 25, 5)
            self.turrets[key] = state

        # ---- Павуки: загибель, горіння та холод ----
        alive = {}
        for spider in spiders:
            alive[spider.uid] = (spider.x, spider.y, spider.type)
            # Зрідка (щоб не перевантажувати) пускаємо часточки полум'я або льоду
            if spider.burn_time and random.random() < 0.25:
                self.particles_up(spider, TURRET_ITEMS['fire']['color'])
            if spider.slow_time and random.random() < 0.15:
                self.particles_up(spider, TURRET_ITEMS['ice']['color'])
        # Павук був у минулому кадрі, а тепер його немає
        for uid, (x, y, kind) in self.spiders.items():
            if uid not in alive:
                boss = kind in ('king', 'imperator')
                # Біля кінця шляху означає "дійшов до бази", а не загинув від вежі
                if abs(x - ENEMY_PATH[-1][0]) > 80 or abs(y - ENEMY_PATH[-1][1]) > 80:
                    self.burst(x, y, (120, 220, 60), 60 if boss else 18, 6)
                    self.ring(x, y, (120, 220, 60), 180 if boss else 55)
        self.spiders = alive

        # ---- Пастки: вибух міни та спрацювання шипів ----
        current = {(t.x, t.y): (t.type, t.type == 'mine' and t.exploded) for t in traps}
        for key, (kind, exploded) in current.items():
            if exploded and not self.traps.get(key, (kind, False))[1]:
                self.burst(*key, (255, 140, 0), 70, 9)
                self.ring(*key, (255, 200, 60), 250, 25)
        for key, (kind, _) in self.traps.items():
            if kind == 'spike' and key not in current:
                self.burst(*key, (220, 220, 220), 20, 5)
        self.traps = current

        # ---- База: червона рамка, якщо HP зменшилось ----
        if self.base_hp is not None and base_hp < self.base_hp:
            self.hurt_time = 20
        self.base_hp = base_hp

    def particles_up(self, spider, color):
        """Одна часточка, що піднімається над павуком."""
        if len(self.particles) < MAX_PARTICLES:
            self.particles.append([spider.x + random.randint(-20, 20), spider.y + random.randint(-15, 15),
                                   0, -1.5, 20, color])

    def draw(self, screen, camera_x, camera_y):
        """Рухає та малює часточки й кільця, прибирає ті, що відіграли."""
        alive = []
        for p in self.particles:
            p[0] += p[2]            # рух по x
            p[1] += p[3]            # рух по y
            p[4] -= 1               # залишок життя
            if p[4] > 0:
                alive.append(p)
                x, y = p[0] - camera_x, p[1] - camera_y
                # Малюємо лише те, що видно на екрані
                if 0 <= x <= SCREEN_WIDTH and 0 <= y <= SCREEN_HEIGHT:
                    size = 2 + p[4] // 8        # часточка зменшується з часом
                    screen.fill(p[5], (x, y, size, size))   # fill швидший за малювання кола
        self.particles = alive

        for r in self.rings:
            r[3] += 1
            radius = int(r[5] * r[3] / r[4])
            width = max(1, 6 - 6 * r[3] // r[4])            # кільце стає тоншим
            if radius > width:
                pygame.draw.circle(screen, r[2], (int(r[0] - camera_x), int(r[1] - camera_y)), radius, width)
        self.rings = [r for r in self.rings if r[3] < r[4]]

    def draw_hurt(self, screen):
        """Червона рамка по краях екрана, що поступово зникає."""
        if self.hurt_time > 0:
            self.hurt_time -= 1
            self.hurt_frame.set_alpha(self.hurt_time * 9)
            screen.blit(self.hurt_frame, (0, 0))
