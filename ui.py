import pygame

from settings import font, WHITE, YELLOW, HOVERBG, user_data
from utils import save_user_data
from assets import Files


class VolumeSlider:
    def __init__(self, x, y, w, h, initial_vol=0.5, label="Volume", slider_type="music"):
        self.rect = pygame.Rect(x, y, w, h)
        self.vol = initial_vol
        self.dragging = False
        self.label = label
        self.type = slider_type

        if self.type == "music":
            try:
                pygame.mixer.music.set_volume(self.vol)
            except:
                pass

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.inflate(10, 10).collidepoint(event.pos):
                self.dragging = True
                self.update_volume(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                self.update_volume(event.pos[0])

    def update_volume(self, mouse_x):
        rel_x = mouse_x - self.rect.x
        rel_x = max(0, min(rel_x, self.rect.w))
        self.vol = rel_x / self.rect.w

        if self.type == "music":
            try:
                pygame.mixer.music.set_volume(self.vol)
                user_data["music_volume"] = self.vol
                save_user_data(user_data)
            except:
                pass
        elif self.type == "sfx":
            if Files.shot:
                Files.shot.set_volume(self.vol)
            if Files.explosion:
                Files.explosion.set_volume(self.vol)
            if Files.spike_sound:
                Files.spike_sound.set_volume(self.vol)
            user_data["sfx_volume"] = self.vol
            save_user_data(user_data)

    def draw(self, screen):
        pygame.draw.rect(screen, (80, 80, 80), self.rect, border_radius=25)
        fill_width = int(self.rect.w * self.vol)
        pygame.draw.rect(screen, YELLOW, (self.rect.x, self.rect.y, fill_width, self.rect.h), border_radius=25)
        pygame.draw.circle(screen, WHITE, (self.rect.x + fill_width, self.rect.centery), self.rect.h - 7)
        vol_txt = font.render(f"{self.label}: {int(self.vol * 100)}%", True, WHITE)
        screen.blit(vol_txt, (self.rect.x - vol_txt.get_width() - 10, self.rect.y - 2))


class Button:
    def __init__(self, x, y, w, h, text, font, color=WHITE, bg=(0, 0, 0, 0), hoverbg=HOVERBG, outline_color=WHITE,
                 infl=10, outline=False):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.font = font
        self.color, self.bg, self.hoverbg = color, bg, hoverbg
        self.infl, self.outline, self.outline_color = infl, outline, outline_color

    def draw(self, surface):
        mp = pygame.mouse.get_pos()
        cbg = self.hoverbg if self.rect.collidepoint(mp) else self.bg
        s = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        pygame.draw.rect(s, self.color, s.get_rect(), border_radius=8)
        pygame.draw.rect(s, cbg, pygame.Rect(0, 0, self.rect.w, self.rect.h).inflate(-self.infl, -self.infl),
                         border_radius=8)
        surface.blit(s, self.rect.topleft)

        txt = self.font.render(self.text, True, self.color)
        cx, cy = self.rect.center
        if self.outline:
            ot = self.font.render(self.text, True, self.outline_color)
            for dx in range(-4, 5):
                for dy in range(-4, 5):
                    if dx or dy: surface.blit(ot, (cx - txt.get_width() // 2 + dx, cy - txt.get_height() // 2 + dy))
        surface.blit(txt, (cx - txt.get_width() // 2, cy - txt.get_height() // 2))

    def clicked(self, pos):
        return self.rect.collidepoint(pos)


class InputBox:
    def __init__(self, x, y, w, h, text=''):
        self.rect, self.text, self.active = pygame.Rect(x, y, w, h), text, False
        self.txt_surface = font.render(text, True, WHITE)
        self.current_bg = (0, 0, 0, 0)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
            self.current_bg = HOVERBG if self.active else (0, 0, 0, 0)
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            else:
                self.text += event.unicode
            self.txt_surface = font.render(self.text, True, WHITE)

    def draw(self, screen):
        s = pygame.Surface((self.rect.w, self.rect.h), pygame.SRCALPHA)
        s.fill(self.current_bg)
        screen.blit(s, (self.rect.x, self.rect.y))
        pygame.draw.rect(screen, WHITE, self.rect, 2, border_radius=5)
        screen.blit(self.txt_surface, (self.rect.centerx - self.txt_surface.get_width() // 2,
                                       self.rect.centery - self.txt_surface.get_height() // 2))
