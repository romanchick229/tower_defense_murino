"""Ігрові об'єкти: павутиння босів, пастки, павуки та вежі.

Ці об'єкти передаються між хостом і клієнтами через pickle,
тому їхні атрибути (x, y, hp, type ...) не перейменовуються.
"""
import math
from itertools import count

import pygame

from settings import (
    screen, FONT_MEDIUM, MAP_SCALE, ANIM_FRAMES, ENEMY_PATH, TURRET_MUZZLE_OFFSETS,
    WHITE, BLACK, RED, GREEN, BLUE, YELLOW, ELECTRIC,
    TURRET_ITEMS, BURN_DURATION, BURN_TICK, BURN_DAMAGE_RATIO, SLOW_DURATION, SLOW_FACTOR,
)
from assets import Files
from cache import text, scaled, range_circle

# Лічильник унікальних номерів павуків (за ними ефекти помічають загибель)
spider_ids = count()


# ---------------- Класи ----------------
class WebProjectile:
    """Снаряд-павутиння, яким стріляють боси. Влучання в гравця шкодить базі."""

    def __init__(self, x, y, angle, owner_type='normal'):
        self.x = x
        self.y = y
        self.speed = 5
        # Напрямок польоту: з кута (в градусах) отримуємо зміщення за кадр по осях
        self.angle_rad = math.radians(angle)
        self.dx = math.cos(self.angle_rad) * self.speed
        self.dy = math.sin(self.angle_rad) * self.speed
        self.lifetime = 150     # скільки кадрів снаряд живе
        self.active = True
        self.owner_type = owner_type

        # Павутиння Імператора через деякий час розпадається на 5 менших снарядів
        self.can_split = (owner_type == 'imperator')
        self.split_timer = 60

    def update(self, players, base_hp_ref):
        """Рухає снаряд на один кадр.

        Повертає список нових снарядів (при розпаді), ['HIT_PLAYER'] при влучанні в гравця
        або порожній список.
        """
        if not self.active:
            return []

        self.x += self.dx
        self.y += self.dy
        self.lifetime -= 1

        new_webs = []

        # Розпад на частини (тільки для павутиння Імператора)
        if self.can_split:
            self.split_timer -= 1
            if self.split_timer <= 0:
                self.active = False
                base_angle = math.degrees(self.angle_rad)
                for offset in [-30, -15, 0, 15, 30]:
                    new_web = WebProjectile(self.x, self.y, base_angle + offset, 'split_part')
                    new_web.lifetime = 80
                    new_webs.append(new_web)
                return new_webs

        # Час життя вичерпано — снаряд зникає
        if self.lifetime <= 0:
            self.active = False
            return []

        # Перевірка влучання в будь-якого гравця (радіус 40 пікселів)
        for player in players.values():
            distance = ((self.x - player['x']) ** 2 + (self.y - player['y']) ** 2) ** 0.5
            if distance < 40:
                self.active = False
                return ['HIT_PLAYER']

        return new_webs if new_webs else []

    def draw(self, camera_x, camera_y, screen):
        """Малює снаряд (координати світу перетворюються на екранні відніманням камери)."""
        if self.active:
            screen.blit(Files.web_img, (self.x - camera_x - 25, self.y - camera_y - 25))


def draw_bar(screen, center_x, top, ratio):
    """Шкала в єдиному стилі для стіни та ground spike. ratio - заповнення від 0 до 1."""
    bar_width, bar_height = 60, 8
    bar_x = center_x - bar_width // 2
    pygame.draw.rect(screen, BLUE, (bar_x - 1, top - 1, bar_width + 2, bar_height + 2), border_radius=3)
    pygame.draw.rect(screen, BLACK, (bar_x, top, bar_width, bar_height), border_radius=2)
    fill_width = int(bar_width * min(1, ratio))
    if fill_width > 0:
        bar_color = GREEN if ratio > 0.6 else (YELLOW if ratio > 0.3 else RED)
        pygame.draw.rect(screen, bar_color, (bar_x, top, fill_width, bar_height), border_radius=2)


class Trap:
    """Пастка, яку гравець купує в Артура й ставить на дорогу.

    Типи: 'wall' (стіна), 'mine' (міна), 'spike' (одноразові шипи), 'ground_spike' (шипи на 2 хвилини).
    """

    def __init__(self, x, y, t_type, owner_idx):
        self.x, self.y = x, y
        self.type = t_type
        self.owner = owner_idx
        self.active = True

        # Початкові параметри залежать від типу пастки
        if self.type == 'wall':
            self.hp = 1000
            self.max_hp = 1000
        elif self.type == 'mine':
            self.radius = 250           # радіус вибуху
            self.exploded = False
            self.explode_anim = 0       # лічильник кадрів анімації вибуху
        elif self.type == 'spike':
            self.radius = 40
        elif self.type == 'ground_spike':
            self.radius = 40
            self.lifetime = 120 * 60    # 120 секунд при 60 FPS
            self.max_lifetime = self.lifetime
            self.attack_cooldown = 0
            self.attack_interval = 20   # кадрів між ударами

    def update(self, spiders, wave):
        """Оновлює пастку на один кадр: перевіряє, чи не торкнувся її павук."""
        if not self.active:
            # Після вибуху міни ще деякий час програється анімація
            if self.type == 'mine' and self.exploded and self.explode_anim > 0:
                self.explode_anim -= 1
            return

        if self.type == 'mine':
            # Міна вибухає, коли павук підійшов ближче ніж на 60 пікселів
            for spider in spiders:
                if ((spider.x - self.x) ** 2 + (spider.y - self.y) ** 2) ** 0.5 < 60:
                    self.explode(spiders)
                    if Files.explosion:
                        Files.explosion.play()
                    break

        elif self.type == 'spike':
            # Перевіряємо, чи є павуки впритул до шипів
            triggered = False
            for spider in spiders:
                if ((spider.x - self.x) ** 2 + (spider.y - self.y) ** 2) ** 0.5 < 40:
                    triggered = True
                    break

            if triggered:
                # Шкода росте з номером хвилі; боси отримують лише половину
                damage = 400 * (1 + (wave - 1) * 0.4)
                for spider in spiders:
                    if ((spider.x - self.x) ** 2 + (spider.y - self.y) ** 2) ** 0.5 < 40:
                        if spider.type in ['king', 'imperator']:
                            spider.hp -= damage * 0.5
                        else:
                            spider.hp -= damage
                if Files.spike_sound:
                    Files.spike_sound.play()
                self.active = False     # шипи одноразові

        elif self.type == 'ground_spike':
            self.lifetime -= 1
            if self.lifetime <= 0:
                self.active = False
                return

            if self.attack_cooldown > 0:
                self.attack_cooldown -= 1
            else:
                # Б'є першого павука в радіусі дії; шкода залежить від типу павука
                for spider in spiders:
                    if ((spider.x - self.x) ** 2 + (spider.y - self.y) ** 2) ** 0.5 < self.radius:
                        if spider.type in ['king', 'imperator']:
                            spider.hp -= spider.max_hp * 0.001
                        elif spider.type == 'blue':
                            spider.hp -= 1100 * 0.5
                        else:
                            spider.hp -= 800 * 0.2

                        self.attack_cooldown = self.attack_interval
                        break

    def explode(self, spiders):
        """Вибух міни: завдає шкоди всім павукам у радіусі вибуху."""
        self.active = False
        self.exploded = True
        self.explode_anim = 20
        for spider in spiders:
            if ((spider.x - self.x) ** 2 + (spider.y - self.y) ** 2) ** 0.5 < self.radius:
                if spider.type in ['king', 'imperator']:
                    spider.hp -= spider.max_hp * 0.07   # боси втрачають лише 7% здоров'я
                else:
                    spider.hp -= spider.max_hp * 1.5

    def draw(self, camera_x, camera_y, screen):
        """Малює пастку залежно від її типу та стану."""
        draw_x, draw_y = self.x - camera_x, self.y - camera_y

        if self.type == 'mine':
            if self.active:
                screen.blit(Files.mine_img, (draw_x - 30, draw_y - 30))
            elif self.exploded and self.explode_anim > 0:
                # Анімація вибуху: коло, що росте і поступово стає прозорим
                radius = (20 - self.explode_anim) * (self.radius / 20)
                alpha = int(255 * (self.explode_anim / 20))
                explosion_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(explosion_surface, (255, 100, 0, alpha), (radius, radius), radius, 5)
                screen.blit(explosion_surface, (draw_x - radius, draw_y - radius))

        elif self.type == 'wall':
            if self.active:
                screen.blit(Files.wall_img, (draw_x - 40, draw_y - 40))
                draw_bar(screen, draw_x, draw_y - 50, self.hp / self.max_hp)

        elif self.type == 'spike':
            if self.active:
                screen.blit(Files.spike_img, (draw_x - 35, draw_y - 35))

        elif self.type == 'ground_spike':
            if self.active:
                screen.blit(Files.spike_img, (draw_x - 35, draw_y - 35))

                draw_bar(screen, draw_x, draw_y - 50, self.lifetime / self.max_lifetime)


class Spider:
    """Ворог-павук. Йде шляхом ENEMY_PATH до бази. Типи: normal, blue, king (бос), imperator (бос)."""

    def __init__(self, s_type='normal', wave=1):
        # Унікальний номер павука
        self.uid = next(spider_ids)
        # Кадри білого спалаху після влучання
        self.hit_time = 0
        self.path_index = 0                 # номер точки шляху, від якої павук зараз іде
        self.x, self.y = ENEMY_PATH[0]
        self.type = s_type

        # Базове здоров'я залежить від типу
        base_hp = 500
        if self.type == 'blue':
            base_hp = 1000
        elif self.type == 'king':
            base_hp = 550 * 10
        elif self.type == 'imperator':
            base_hp = 500 * 15

        # З кожною хвилею здоров'я зростає на 40% від базового
        self.max_hp = int(base_hp * (1 + (wave - 1) * 0.4))
        self.hp = self.max_hp

        # Боси повільніші за звичайних павуків
        speed_multiplier = 1.0
        if self.type in ['king', 'imperator']:
            speed_multiplier = 0.6

        self.base_speed = (0.7 + (wave - 1) * 0.08) * MAP_SCALE * speed_multiplier
        self.speed = self.base_speed

        self.angle = 0              # кут повороту картинки
        self.stuck_time = 0         # скільки кадрів павук б'є стіну

        self.attack_cooldown = 0
        self.attack_interval = 90   # кадрів між атаками боса

        # Горіння: скільки кадрів лишилось і шкода за один "укус"; slow_time - кадри сповільнення
        self.burn_time = 0
        self.burn_damage = 0
        self.slow_time = 0

    # Викликається хостом щокадру: спалах, горіння та сповільнення
    def update_effects(self):
        if self.hit_time > 0:
            self.hit_time -= 1

        if self.burn_time > 0:
            self.burn_time -= 1
            # Шкода наноситься не щокадру, а раз на BURN_TICK кадрів
            if self.burn_time % BURN_TICK == 0:
                self.hp -= self.burn_damage
            if self.burn_time == 0:
                self.burn_damage = 0

        # Поки діє холод, швидкість зменшена, потім повертається базова
        if self.slow_time > 0:
            self.slow_time -= 1
            self.speed = self.base_speed * SLOW_FACTOR
        else:
            self.speed = self.base_speed

    def move(self, traps):
        """Рухає павука до наступної точки шляху. Якщо поруч стіна — зупиняється і ламає її."""
        blocked = False
        for trap in traps:
            if trap.type == 'wall' and trap.active:
                distance = ((self.x - trap.x) ** 2 + (self.y - trap.y) ** 2) ** 0.5
                if distance < 80:
                    blocked = True
                    self.stuck_time += 1
                    # Раз на 30 кадрів павук завдає стіні шкоди (боси — сильніше)
                    if self.stuck_time >= 30:
                        damage = 10 if self.type in ['normal', 'blue'] else 50
                        trap.hp -= damage
                        if trap.hp <= 0:
                            trap.active = False
                        self.stuck_time = 0
                    break

        if blocked:
            return

        # Рух до наступної точки шляху
        if self.path_index < len(ENEMY_PATH) - 1:
            target_x, target_y = ENEMY_PATH[self.path_index + 1]
            delta_x, delta_y = target_x - self.x, target_y - self.y
            distance = (delta_x ** 2 + delta_y ** 2) ** 0.5

            if distance < self.speed:
                # Дійшли до точки — наступного кадру йдемо до наступної
                self.path_index += 1
            else:
                self.x += self.speed * delta_x / distance
                self.y += self.speed * delta_y / distance
                self.angle = -math.degrees(math.atan2(delta_y, delta_x))

    def try_attack(self):
        """Атака боса: випускає коло павутиння. Звичайні павуки не атакують (повертає [])."""
        if self.type not in ['king', 'imperator']:
            return []

        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
            return []

        self.attack_cooldown = self.attack_interval
        webs = []

        if self.type == 'king':
            # Король: снаряди через кожні 25 градусів
            for angle_degrees in range(0, 360, 25):
                webs.append(WebProjectile(self.x, self.y, angle_degrees, 'king'))

        elif self.type == 'imperator':
            # Імператор: снаряди через кожні 30 градусів (вони ще й розпадаються)
            for angle_degrees in range(0, 360, 30):
                webs.append(WebProjectile(self.x, self.y, angle_degrees, 'imperator'))

        return webs


class Turret:
    """Вежа, що б'є павуків електрикою. Прокачується до MAX_TURRET_LEVEL."""

    def __init__(self, pos, owner_index):
        self.x, self.y = pos
        self.base_range = 240 * MAP_SCALE   # дальність на 1 рівні
        self.damage = 60
        self.fire_rate = 30                 # кадрів між пострілами
        self.cooldown = 0
        self.level = 1
        self.anim_counter = 0               # скільки кадрів ще малювати постріл
        self.target_pos = None              # куди влучив останній постріл
        self.owner_index = owner_index
        # Встановлені предмети: "turbo", "fire", "ice"
        self.boosts = []
        # Номер пострілу: за його зміною всі гравці бачать ефекти
        self.shot_id = 0

    # Пауза між пострілами в кадрах; з Turbo вона вдвічі менша
    def get_fire_rate(self):
        return self.fire_rate // 2 if 'turbo' in self.boosts else self.fire_rate

    def get_range(self):
        """Дальність стрільби: росте з рівнем, плюс бонус кожні 5 рівнів."""
        gradual_bonus = (self.level - 1) * (10 * MAP_SCALE)
        milestone_bonus = (self.level // 5) * (50 * MAP_SCALE)
        return self.base_range + gradual_bonus + milestone_bonus

    def get_damage(self):
        """Шкода за постріл."""
        return self.damage + (self.level * 30) + (self.level ** 2)

    def get_upgrade_cost(self):
        """Ціна наступного покращення."""
        return 70 * self.level

    def update(self, spiders):
        """Один кадр роботи вежі: перезарядка та вибір цілі."""
        if self.cooldown > 0:
            self.cooldown -= 1
        else:
            attack_range, damage = self.get_range(), self.get_damage()
            range_sq = attack_range * attack_range
            target = None

            # Один прохід: звичайний павук у радіусі має пріоритет над босом
            for spider in spiders:
                dx, dy = spider.x - self.x, spider.y - self.y
                if dx * dx + dy * dy <= range_sq:
                    if spider.type not in ['king', 'imperator']:
                        target = spider
                        break
                    if target is None:
                        target = spider

            if target:
                target.hp -= damage
                target.hit_time = 6
                self.shot_id += 1
                self.cooldown = self.get_fire_rate()
                # Вогняне ядро: підпалюємо або продовжуємо горіння
                if 'fire' in self.boosts:
                    if target.burn_time == 0:
                        target.burn_time = BURN_DURATION
                    else:
                        # Продовжуємо горіння, не збиваючи ритм шкоди (інакше швидка вежа не давала б їй спрацювати)
                        target.burn_time = BURN_DURATION - (BURN_TICK - target.burn_time % BURN_TICK) % BURN_TICK
                    target.burn_damage = max(target.burn_damage, damage * BURN_DAMAGE_RATIO)
                # Крижане ядро: вмикаємо сповільнення заново
                if 'ice' in self.boosts:
                    target.slow_time = SLOW_DURATION
                self.anim_counter = ANIM_FRAMES
                self.target_pos = (target.x, target.y)

    def draw(self, camera_x, camera_y, is_selected=False):
        """Малює вежу, її рівень та (якщо треба) постріл і радіус дії."""
        # Налаштування, що залежать від картинки вежі (значення для найпростішої вежі):
        #   label_offset_y   — на скільки нижче центру малювати напис "LVL"
        #   flash_size       — базовий розмір електричного спалаху на дулі
        #   beam_extra_width — додаткова товщина лінії пострілу
        label_offset_y, flash_size, beam_extra_width = 60, 15, 2
        draw_x, draw_y = int(self.x - camera_x), int(self.y - camera_y)

        # Для обраної вежі показуємо коло її радіуса дії
        if is_selected:
            range_radius = int(self.get_range())
            pygame.draw.circle(screen, WHITE, (draw_x, draw_y), range_radius, 2)
            screen.blit(range_circle(range_radius), (draw_x - range_radius, draw_y - range_radius))

        # Вибір картинки за рівнем вежі
        if self.level <= 2:
            img_key = 'tur1'
        elif 3 <= self.level <= 5:
            img_key, beam_extra_width = 'tur2', 4
        elif self.level == 6:
            img_key, label_offset_y, flash_size, beam_extra_width = 'tur3', 70, 25, 6
        elif 7 <= self.level <= 9:
            img_key, label_offset_y, flash_size, beam_extra_width = 'tur4', 80, 30, 8
        else:
            img_key, label_offset_y, flash_size, beam_extra_width = 'tur5', 115, 50, 10

        image = getattr(Files, img_key, None)
        image_rect = image.get_rect(center=(draw_x, draw_y))
        screen.blit(image, image_rect.topleft)

        # Малюємо постріл: лінія від дула до цілі та електричний спалах на дулі
        if self.anim_counter > 0 and self.target_pos:
            muzzle_offset = TURRET_MUZZLE_OFFSETS.get(img_key, (0, 0))
            muzzle_x, muzzle_y = draw_x + muzzle_offset[0], draw_y + muzzle_offset[1]
            pygame.draw.line(screen, ELECTRIC, (muzzle_x, muzzle_y), (self.target_pos[0] - camera_x, self.target_pos[1] - camera_y), 5 + beam_extra_width)
            flash_image = scaled(Files.el, int(flash_size * 2.5), int(flash_size * 2.5))
            screen.blit(flash_image, flash_image.get_rect(center=(muzzle_x, muzzle_y)))
            self.anim_counter -= 1

        # Напис з рівнем вежі
        level_text = text(FONT_MEDIUM, f"LVL {self.level}", WHITE)
        screen.blit(level_text, (draw_x - level_text.get_width() // 2 + 4, draw_y + label_offset_y))
        # Кольорові крапки під рівнем - встановлені предмети
        for i, boost in enumerate(self.boosts):
            dot_x = draw_x + 4 + int((i - (len(self.boosts) - 1) / 2) * 22)
            pygame.draw.circle(screen, TURRET_ITEMS[boost]['color'], (dot_x, draw_y + label_offset_y + 42), 8)
