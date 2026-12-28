"""Віджети інтерфейсу: слайдер гучності, кнопка та поле введення тексту."""
import pygame

from settings import FONT_MEDIUM, WHITE, YELLOW, HOVER_BG_COLOR, user_data
from utils import save_user_data
from assets import Files


class VolumeSlider:
    """Повзунок гучності. slider_type: "music" (музика) або "sfx" (звукові ефекти)."""

    def __init__(self, x, y, width, height, initial_vol=0.5, label="Volume", slider_type="music"):
        self.rect = pygame.Rect(x, y, width, height)
        self.vol = initial_vol          # гучність від 0.0 до 1.0
        self.dragging = False           # чи тягне гравець повзунок зараз
        self.label = label
        self.type = slider_type

        # Музика застосовується одразу при створенні слайдера
        if self.type == "music":
            try:
                pygame.mixer.music.set_volume(self.vol)
            except:
                pass

    def handle_event(self, event):
        """Обробляє мишу: натискання починає перетягування, відпускання — завершує."""
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.inflate(10, 10).collidepoint(event.pos):
                self.dragging = True
                self.update_volume(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP:
            if self.dragging:
                # Файл записуємо один раз, коли повзунок відпустили (а не на кожен рух миші)
                save_user_data(user_data)
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                self.update_volume(event.pos[0])

    def update_volume(self, mouse_x):
        """Перераховує гучність за позицією миші, застосовує її (у файл зберігається після відпускання миші)."""
        rel_x = mouse_x - self.rect.x
        rel_x = max(0, min(rel_x, self.rect.w))     # обмежуємо межами слайдера
        self.vol = rel_x / self.rect.w

        if self.type == "music":
            try:
                pygame.mixer.music.set_volume(self.vol)
                user_data["music_volume"] = self.vol
            except:
                pass
        elif self.type == "sfx":
            # Гучність застосовується до всіх звукових ефектів
            if Files.shot:
                Files.shot.set_volume(self.vol)
            if Files.explosion:
                Files.explosion.set_volume(self.vol)
            if Files.spike_sound:
                Files.spike_sound.set_volume(self.vol)
            user_data["sfx_volume"] = self.vol

    def draw(self, screen):
        """Малює смугу, заповнену частину, "ручку" та підпис з відсотками."""
        pygame.draw.rect(screen, (80, 80, 80), self.rect, border_radius=25)
        fill_width = int(self.rect.w * self.vol)
        pygame.draw.rect(screen, YELLOW, (self.rect.x, self.rect.y, fill_width, self.rect.h), border_radius=25)
        pygame.draw.circle(screen, WHITE, (self.rect.x + fill_width, self.rect.centery), self.rect.h - 7)
        volume_text = FONT_MEDIUM.render(f"{self.label}: {int(self.vol * 100)}%", True, WHITE)
        screen.blit(volume_text, (self.rect.x - volume_text.get_width() - 10, self.rect.y - 2))


class Button:
    """Кнопка з текстом. infl — наскільки внутрішній фон менший за зовнішню рамку (товщина рамки)."""

    def __init__(self, x, y, width, height, text, font, color=WHITE, bg=(0, 0, 0, 0), hoverbg=HOVER_BG_COLOR, outline_color=WHITE,
                 infl=10, outline=False):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.color, self.bg, self.hoverbg = color, bg, hoverbg
        self.infl, self.outline, self.outline_color = infl, outline, outline_color

    def draw(self, surface):
        """Малює кнопку; при наведенні курсора змінює колір фону."""
        mouse_pos = pygame.mouse.get_pos()
        current_bg = self.hoverbg if self.rect.collidepoint(mouse_pos) else self.bg
        # Спершу малюємо рамку кольором тексту, поверх неї — трохи меншу заливку
        button_surface = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        pygame.draw.rect(button_surface, self.color, button_surface.get_rect(), border_radius=8)
        pygame.draw.rect(button_surface, current_bg, pygame.Rect(0, 0, self.rect.w, self.rect.h).inflate(-self.infl, -self.infl),
                         border_radius=8)
        surface.blit(button_surface, self.rect.topleft)

        text_surface = self.font.render(self.text, True, self.color)
        center_x, center_y = self.rect.center
        # Контур тексту: той самий текст іншого кольору, зсунутий в усі боки
        if self.outline:
            outline_text = self.font.render(self.text, True, self.outline_color)
            for offset_x in range(-4, 5):
                for offset_y in range(-4, 5):
                    if offset_x or offset_y:
                        surface.blit(outline_text, (center_x - text_surface.get_width() // 2 + offset_x, center_y - text_surface.get_height() // 2 + offset_y))
        surface.blit(text_surface, (center_x - text_surface.get_width() // 2, center_y - text_surface.get_height() // 2))

    def clicked(self, pos):
        """True, якщо точка pos (позиція миші) потрапляє на кнопку."""
        return self.rect.collidepoint(pos)


class InputBox:
    """Поле введення тексту (наприклад, нікнейм або IP-адреса).

    Коли поле активне, після тексту блимає курсор (вертикальна палка).
    attached_to_button=True — поле малюється як верхня частина кнопки, що стоїть одразу під ним:
    така сама біла рамка (без нижньої межі, її замінює верхня рамка кнопки) та заокруглені лише верхні кути,
    тому поле виглядає як продовження кнопки.
    """

    CURSOR_BLINK_MS = 500       # пів періоду блимання курсора (мс)

    def __init__(self, x, y, width, height, text='', attached_to_button=False):
        self.rect, self.text, self.active = pygame.Rect(x, y, width, height), text, False
        self.txt_surface = FONT_MEDIUM.render(text, True, WHITE)
        self.current_bg = (0, 0, 0, 0)
        self.attached_to_button = attached_to_button
        # Момент останньої дії гравця: від нього відлічується блимання (під час набору курсор не гасне)
        self.last_input_time = 0

    def handle_event(self, event):
        """Клік активує/деактивує поле, а клавіші додають або видаляють символи."""
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
            self.current_bg = HOVER_BG_COLOR if self.active else (0, 0, 0, 0)
            self.last_input_time = pygame.time.get_ticks()
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            else:
                self.text += event.unicode
            self.txt_surface = FONT_MEDIUM.render(self.text, True, WHITE)
            self.last_input_time = pygame.time.get_ticks()

    def draw(self, screen):
        """Малює фон, рамку, текст по центру поля та (якщо поле активне) курсор, що блимає."""
        if self.attached_to_button:
            # Рамка товщиною 4 px (як у кнопок з infl=8); знизу рамки немає — там починається кнопка
            box_surface = pygame.Surface(self.rect.size, pygame.SRCALPHA)
            pygame.draw.rect(box_surface, WHITE, box_surface.get_rect(),
                             border_top_left_radius=8, border_top_right_radius=8)
            inner_rect = pygame.Rect(4, 4, self.rect.w - 8, self.rect.h - 4)
            pygame.draw.rect(box_surface, self.current_bg, inner_rect,
                             border_top_left_radius=8, border_top_right_radius=8)
            screen.blit(box_surface, self.rect.topleft)
        else:
            background = pygame.Surface((self.rect.w, self.rect.h), pygame.SRCALPHA)
            background.fill(self.current_bg)
            screen.blit(background, (self.rect.x, self.rect.y))
            pygame.draw.rect(screen, WHITE, self.rect, 2, border_radius=5)
        screen.blit(self.txt_surface, (self.rect.centerx - self.txt_surface.get_width() // 2,
                                       self.rect.centery - self.txt_surface.get_height() // 2))

        # Курсор: вертикальна палка одразу після тексту; видима першу половину кожного періоду
        if self.active and ((pygame.time.get_ticks() - self.last_input_time) // self.CURSOR_BLINK_MS) % 2 == 0:
            cursor_x = self.rect.centerx + self.txt_surface.get_width() // 2 + 2
            cursor_height = FONT_MEDIUM.get_height() - 6
            cursor_top = self.rect.centery - cursor_height // 2
            pygame.draw.line(screen, WHITE, (cursor_x, cursor_top), (cursor_x, cursor_top + cursor_height), 2)


class CodeBox(InputBox):
    """Поле для чіт-коду: лише літери та цифри, завжди великі, з обмеженою довжиною."""

    def __init__(self, x, y, width, height, max_length):
        super().__init__(x, y, width, height)
        self.max_length = max_length

    def handle_event(self, event):
        # Зайві символи (пробіл, Enter, знаки, понад ліміт) пропускаємо
        if event.type == pygame.KEYDOWN and event.key != pygame.K_BACKSPACE:
            if not (self.active and event.unicode.isascii() and event.unicode.isalnum() and len(self.text) < self.max_length):
                return
            self.text += event.unicode.upper()
            self.txt_surface = FONT_MEDIUM.render(self.text, True, WHITE)
            self.last_input_time = pygame.time.get_ticks()
            return
        super().handle_event(event)

    def clear(self):
        """Очищає поле після відправки коду."""
        self.text = ''
        self.txt_surface = FONT_MEDIUM.render('', True, WHITE)