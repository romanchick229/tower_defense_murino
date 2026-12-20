import math

import pygame

from settings import (
    screen, font, MAP_SCALE, ANIM_FRAMES, PATH, TURRET_MUZZLE_OFFSETS,
    WHITE, BLACK, RED, GREEN, BLUE, YELLOW, ELECTRIC,
)
from assets import Files


# ---------------- Класи ----------------
class WebProjectile:
    def __init__(self, x, y, angle, owner_type='normal'):
        self.x = x
        self.y = y
        self.speed = 5
        self.angle_rad = math.radians(angle)
        self.dx = math.cos(self.angle_rad) * self.speed
        self.dy = math.sin(self.angle_rad) * self.speed
        self.lifetime = 150
        self.active = True
        self.owner_type = owner_type

        self.can_split = (owner_type == 'imperator')
        self.split_timer = 60

    def update(self, players, base_hp_ref):
        if not self.active: return []

        self.x += self.dx
        self.y += self.dy
        self.lifetime -= 1

        new_webs = []

        if self.can_split:
            self.split_timer -= 1
            if self.split_timer <= 0:
                self.active = False
                base_angle = math.degrees(self.angle_rad)
                for offset in [-30, -15, 0, 15, 30]:
                    w = WebProjectile(self.x, self.y, base_angle + offset, 'split_part')
                    w.lifetime = 80
                    new_webs.append(w)
                return new_webs

        if self.lifetime <= 0:
            self.active = False
            return []

        for p in players.values():
            dist = ((self.x - p['x']) ** 2 + (self.y - p['y']) ** 2) ** 0.5
            if dist < 40:
                self.active = False
                return ['HIT_PLAYER']

        return new_webs if new_webs else []

    def draw(self, cx, cy, screen):
        if self.active:
            screen.blit(Files.web_img, (self.x - cx - 25, self.y - cy - 25))


class Trap:
    def __init__(self, x, y, t_type, owner_idx):
        self.x, self.y = x, y
        self.type = t_type
        self.owner = owner_idx
        self.active = True

        if self.type == 'wall':
            self.hp = 1000
            self.max_hp = 1000
        elif self.type == 'mine':
            self.radius = 250
            self.exploded = False
            self.explode_anim = 0
        elif self.type == 'spike':
            self.radius = 40
        elif self.type == 'ground_spike':
            self.radius = 40
            self.lifetime = 120 * 60
            self.max_lifetime = self.lifetime
            self.attack_cooldown = 0
            self.attack_interval = 20

    def update(self, spiders, wave):
        if not self.active:
            if self.type == 'mine' and self.exploded and self.explode_anim > 0:
                self.explode_anim -= 1
            return

        if self.type == 'mine':
            for s in spiders:
                if ((s.x - self.x) ** 2 + (s.y - self.y) ** 2) ** 0.5 < 60:
                    self.explode(spiders)
                    if Files.explosion:
                        Files.explosion.play()
                    break

        elif self.type == 'spike':
            triggered = False
            for s in spiders:
                if ((s.x - self.x) ** 2 + (s.y - self.y) ** 2) ** 0.5 < 40:
                    triggered = True
                    break

            if triggered:
                damage = 400 * (1 + (wave - 1) * 0.4)
                for s in spiders:
                    if ((s.x - self.x) ** 2 + (s.y - self.y) ** 2) ** 0.5 < 40:
                        if s.type in ['king', 'imperator']:
                            s.hp -= damage * 0.5
                        else:
                            s.hp -= damage
                if Files.spike_sound:
                    Files.spike_sound.play()
                self.active = False

        elif self.type == 'ground_spike':
            self.lifetime -= 1
            if self.lifetime <= 0:
                self.active = False
                return

            if self.attack_cooldown > 0:
                self.attack_cooldown -= 1
            else:
                for s in spiders:
                    if ((s.x - self.x) ** 2 + (s.y - self.y) ** 2) ** 0.5 < self.radius:
                        if s.type in ['king', 'imperator']:
                            s.hp -= s.max_hp * 0.001
                        elif s.type == 'blue':
                            s.hp -= 1100 * 0.5
                        else:
                            s.hp -= 800 * 0.2

                        self.attack_cooldown = self.attack_interval
                        break

    def explode(self, spiders):
        self.active = False
        self.exploded = True
        self.explode_anim = 20
        for s in spiders:
            if ((s.x - self.x) ** 2 + (s.y - self.y) ** 2) ** 0.5 < self.radius:
                if s.type in ['king', 'imperator']:
                    s.hp -= s.max_hp * 0.07
                else:
                    s.hp -= s.max_hp * 1.5

    def draw(self, cx, cy, screen):
        dx, dy = self.x - cx, self.y - cy

        if self.type == 'mine':
            if self.active:
                screen.blit(Files.mine_img, (dx - 30, dy - 30))
            elif self.exploded and self.explode_anim > 0:
                radius = (20 - self.explode_anim) * (self.radius / 20)
                alpha = int(255 * (self.explode_anim / 20))
                s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, (255, 100, 0, alpha), (radius, radius), radius, 5)
                screen.blit(s, (dx - radius, dy - radius))

        elif self.type == 'wall':
            if self.active:
                screen.blit(Files.wall_img, (dx - 40, dy - 40))
                pygame.draw.rect(screen, RED, (dx - 30, dy - 50, 60, 6))
                pygame.draw.rect(screen, BLUE, (dx - 30, dy - 50, 60 * (self.hp / self.max_hp), 6))

        elif self.type == 'spike':
            if self.active:
                screen.blit(Files.spike_img, (dx - 35, dy - 35))

        elif self.type == 'ground_spike':
            if self.active:
                screen.blit(Files.spike_img, (dx - 35, dy - 35))

                bar_width = 60
                bar_height = 8
                bar_x = dx - bar_width // 2
                bar_y = dy - 50

                pygame.draw.rect(screen, BLUE, (bar_x - 1, bar_y - 1, bar_width + 2, bar_height + 2), border_radius=3)
                pygame.draw.rect(screen, BLACK, (bar_x, bar_y, bar_width, bar_height), border_radius=2)
                time_ratio = self.lifetime / self.max_lifetime
                if time_ratio > 0:
                    fill_width = int(bar_width * time_ratio)
                    if time_ratio > 0.6:
                        bar_color = GREEN
                    elif time_ratio > 0.3:
                        bar_color = YELLOW
                    else:
                        bar_color = RED
                    pygame.draw.rect(screen, bar_color, (bar_x, bar_y, fill_width, bar_height), border_radius=2)


class Spider:
    def __init__(self, s_type='normal', wave=1):
        self.path_index = 0
        self.x, self.y = PATH[0]
        self.type = s_type

        base_hp = 500
        if self.type == 'blue':
            base_hp = 1000
        elif self.type == 'king':
            base_hp = 550 * 10
        elif self.type == 'imperator':
            base_hp = 500 * 15

        self.max_hp = int(base_hp * (1 + (wave - 1) * 0.4))
        self.hp = self.max_hp

        speed_mult = 1.0
        if self.type in ['king', 'imperator']:
            speed_mult = 0.6

        self.base_speed = (0.7 + (wave - 1) * 0.08) * MAP_SCALE * speed_mult
        self.speed = self.base_speed

        self.angle = 0
        self.stuck_time = 0

        self.attack_cooldown = 0
        self.attack_interval = 90

    def move(self, traps):
        blocked = False
        for t in traps:
            if t.type == 'wall' and t.active:
                dist = ((self.x - t.x) ** 2 + (self.y - t.y) ** 2) ** 0.5
                if dist < 80:
                    blocked = True
                    self.stuck_time += 1
                    if self.stuck_time >= 30:
                        dmg = 10 if self.type in ['normal', 'blue'] else 50
                        t.hp -= dmg
                        if t.hp <= 0: t.active = False
                        self.stuck_time = 0
                    break

        if blocked:
            return

        if self.path_index < len(PATH) - 1:
            tx, ty = PATH[self.path_index + 1]
            dx, dy = tx - self.x, ty - self.y
            dist = (dx ** 2 + dy ** 2) ** 0.5

            if dist < self.speed:
                self.path_index += 1
            else:
                self.x += self.speed * dx / dist
                self.y += self.speed * dy / dist
                self.angle = -math.degrees(math.atan2(dy, dx))

    def try_attack(self):
        if self.type not in ['king', 'imperator']:
            return []

        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
            return []

        self.attack_cooldown = self.attack_interval
        webs = []

        if self.type == 'king':
            for i in range(0, 360, 25):
                webs.append(WebProjectile(self.x, self.y, i, 'king'))

        elif self.type == 'imperator':
            for i in range(0, 360, 30):
                webs.append(WebProjectile(self.x, self.y, i, 'imperator'))

        return webs


class Turret:
    def __init__(self, pos, owner_index):
        self.x, self.y = pos
        self.base_range = 240 * MAP_SCALE
        self.damage = 60
        self.fire_rate = 30
        self.cooldown = 0
        self.level = 1
        self.anim_counter = 0
        self.target_pos = None
        self.owner_index = owner_index

    def get_range(self):
        gradual = (self.level - 1) * (10 * MAP_SCALE)
        milestone = (self.level // 5) * (50 * MAP_SCALE)
        return self.base_range + gradual + milestone

    def get_damage(self):
        return self.damage + (self.level * 30) + (self.level ** 2)

    def get_upgrade_cost(self):
        return 70 * self.level

    def update(self, spiders):
        if self.cooldown > 0:
            self.cooldown -= 1
        else:
            r, dmg = self.get_range(), self.get_damage()
            target = None

            for s in spiders:
                if s.type not in ['king', 'imperator'] and ((s.x - self.x) ** 2 + (s.y - self.y) ** 2) ** 0.5 <= r:
                    target = s
                    break

            if not target:
                for s in spiders:
                    if s.type in ['king', 'imperator'] and ((s.x - self.x) ** 2 + (s.y - self.y) ** 2) ** 0.5 <= r:
                        target = s
                        break

            if target:
                target.hp -= dmg
                self.cooldown = self.fire_rate
                self.anim_counter = ANIM_FRAMES
                self.target_pos = (target.x, target.y)

    def draw(self, cx, cy, is_selected=False):
        e, e2, e3 = 60, 15, 2
        dx, dy = int(self.x - cx), int(self.y - cy)

        if is_selected:
            r = int(self.get_range())
            pygame.draw.circle(screen, WHITE, (dx, dy), r, 2)
            s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (51, 153, 255, 40), (r, r), r)
            screen.blit(s, (dx - r, dy - r))

        if self.level <= 2:
            img_key = 'tur1'
        elif 3 <= self.level <= 5:
            img_key, e3 = 'tur2', 4
        elif self.level == 6:
            img_key, e, e2, e3 = 'tur3', 70, 25, 6
        elif 7 <= self.level <= 9:
            img_key, e, e2, e3 = 'tur4', 80, 30, 8
        else:
            img_key, e, e2, e3 = 'tur5', 115, 50, 10

        img = getattr(Files, img_key, None)
        rect = img.get_rect(center=(dx, dy))
        screen.blit(img, rect.topleft)

        if self.anim_counter > 0 and self.target_pos:
            off = TURRET_MUZZLE_OFFSETS.get(img_key, (0, 0))
            mx, my = dx + off[0], dy + off[1]
            pygame.draw.line(screen, ELECTRIC, (mx, my), (self.target_pos[0] - cx, self.target_pos[1] - cy), 5 + e3)
            sf = pygame.transform.scale(Files.el, (int(e2 * 2.5), int(e2 * 2.5)))
            screen.blit(sf, sf.get_rect(center=(mx, my)))
            if Files.shot: Files.shot.play()
            self.anim_counter -= 1

        lvl_txt = font.render(f"LVL {self.level}", True, WHITE)
        screen.blit(lvl_txt, (dx - lvl_txt.get_width() // 2 + 4, dy + e))
