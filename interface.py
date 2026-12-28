"""Малювання ігрових панелей: покращення вежі, магазин Артура, пауза та магазин скінів.

Усі функції лише малюють і (де потрібно) повертають прямокутники кнопок,
щоб головний цикл гри міг перевірити, чи по них клікнули.
"""
import pygame

from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FONT_MEDIUM, FONT_SMALL, FONT_LARGE, user_data, SKINS, MAX_TURRET_LEVEL,
    WHITE, BLACK, RED, GREEN, YELLOW, GRAY, ELECTRIC, GOLD_COLOR, UI_BG_COLOR, FPS, TURRET_ITEMS,
)
from assets import Files
from cache import text, scaled, overlay


# ---------------- Інтерфейси ----------------
def draw_upgrade_menu(screen, turret, player_money, player_inv):
    """Панель покращення вежі (правий нижній кут). Повертає прямокутник кнопки UPGRADE або None на макс. рівні."""
    panel_width, panel_height = 300, 510
    panel_x, panel_y = SCREEN_WIDTH - panel_width - 20, SCREEN_HEIGHT - panel_height - 20

    # Напівпрозорий фон панелі з рамкою
    panel_surface = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
    pygame.draw.rect(panel_surface, UI_BG_COLOR, (0, 0, panel_width, panel_height), border_radius=15)
    pygame.draw.rect(panel_surface, ELECTRIC, (0, 0, panel_width, panel_height), 2, border_radius=15)
    screen.blit(panel_surface, (panel_x, panel_y))

    title = text(FONT_MEDIUM, f"Turret LVL {turret.level}", YELLOW)
    screen.blit(title, (panel_x + panel_width // 2 - title.get_width() // 2, panel_y + 15))

    # Поточні характеристики вежі
    stats = [f"Damage: {turret.get_damage()}", f"Range: {int(turret.get_range())}", f"Rate: {FPS / turret.get_fire_rate():.1f}/s"]
    for i, stat_text in enumerate(stats):
        screen.blit(text(FONT_SMALL, stat_text, WHITE), (panel_x + 20, panel_y + 60 + i * 30))

    # Три кнопки предметів під кнопкою UPGRADE; у список потрапляють лише доступні
    item_buttons = []
    for i, (key, item) in enumerate(TURRET_ITEMS.items()):
        # Кожна наступна кнопка на 55 px нижче
        rect = pygame.Rect(panel_x + 20, panel_y + 330 + i * 55, 260, 45)
        # Скільки таких предметів має гравець
        count = player_inv.get(key, 0)
        # Чи вже встановлений предмет на цю вежу
        active = key in turret.boosts
        usable = count > 0 and not active
        # Зелений - встановлено, колір предмета - можна використати, сірий - немає
        color = (0, 90, 0) if active else (item['color'] if usable else (80, 80, 80))
        pygame.draw.rect(screen, color, rect, border_radius=8)
        pygame.draw.rect(screen, WHITE, rect, 2, border_radius=8)
        screen.blit(scaled(getattr(Files, f"{key}_img"), 35, 35), (rect.x + 8, rect.y + 5))
        # Напис залежить від стану кнопки
        label = f"{item['name']}: ACTIVE" if active else f"USE {item['name']} ({count})"
        label_image = text(FONT_SMALL, label, BLACK if usable else WHITE)
        screen.blit(label_image, (rect.x + 55, rect.centery - label_image.get_height() // 2))
        if usable:
            item_buttons.append({'rect': rect, 'key': key})

    cost = turret.get_upgrade_cost()
    if turret.level < MAX_TURRET_LEVEL:
        # Ціна зелена, якщо вистачає грошей, і червона — якщо ні
        cost_text = text(FONT_MEDIUM, f"Upgrade: ${cost}", GREEN if player_money >= cost else RED)
        screen.blit(cost_text, (panel_x + panel_width // 2 - cost_text.get_width() // 2, panel_y + 180))

        button_rect = pygame.Rect(panel_x + 50, panel_y + 230, 200, 50)
        button_color = (0, 200, 0) if button_rect.collidepoint(pygame.mouse.get_pos()) else (0, 150, 0)
        pygame.draw.rect(screen, button_color, button_rect, border_radius=10)
        pygame.draw.rect(screen, WHITE, button_rect, 2, border_radius=10)
        button_text = text(FONT_MEDIUM, "UPGRADE", WHITE)
        screen.blit(button_text, (button_rect.centerx - button_text.get_width() // 2, button_rect.centery - button_text.get_height() // 2))
        return button_rect, item_buttons
    else:
        max_level_text = text(FONT_MEDIUM, "MAX LEVEL", ELECTRIC)
        screen.blit(max_level_text, (panel_x + panel_width // 2 - max_level_text.get_width() // 2, panel_y + 200))
        return None, item_buttons


def draw_artur_shop_menu(screen, player_money, player_inv):
    """Меню магазину Артура (пастки). Повертає список кнопок BUY: [{'rect': ..., 'key': ...}]."""
    panel_width, panel_height = 960, 520
    panel_x, panel_y = SCREEN_WIDTH // 2 - panel_width // 2, SCREEN_HEIGHT // 2 - panel_height // 2

    panel_surface = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
    pygame.draw.rect(panel_surface, (30, 20, 10, 240), (0, 0, panel_width, panel_height), border_radius=15)
    pygame.draw.rect(panel_surface, GOLD_COLOR, (0, 0, panel_width, panel_height), 3, border_radius=15)
    screen.blit(panel_surface, (panel_x, panel_y))

    title = text(FONT_MEDIUM, "ARTUR'S SHOP", GOLD_COLOR)
    screen.blit(title, (panel_x + panel_width // 2 - title.get_width() // 2, panel_y + 20))

    # Товари магазину: назва, ціна, ключ в інвентарі та короткий опис
    items = [
        {'name': 'Spike', 'price': 200, 'key': 'spike', 'desc': 'Small Trap (1 use)'},
        {'name': 'Wall', 'price': 450, 'key': 'wall', 'desc': 'Blocks enemies (1000 HP)'},
        {'name': 'Mine', 'price': 700, 'key': 'mine', 'desc': 'Explodes on contact (2x DMG)'},
        {'name': 'Ground Spike', 'price': 370, 'key': 'ground_spike', 'desc': 'Damages over time (90s)'}
    ]
    # Додаємо в магазин предмети покращення веж
    items += [{'name': item['name'], 'price': item['price'], 'key': key, 'desc': item['desc']}
              for key, item in TURRET_ITEMS.items()]

    buy_buttons = []
    # Два стовпчики по 4 рядки: index // 4 - стовпчик, index % 4 - рядок
    for index, item in enumerate(items):
        # Картка одного товару
        item_rect = pygame.Rect(panel_x + 20 + (index // 4) * 465, panel_y + 70 + (index % 4) * 110, 455, 100)
        pygame.draw.rect(screen, (50, 40, 30), item_rect, border_radius=10)

        name_text = text(FONT_MEDIUM, item['name'], WHITE)
        screen.blit(name_text, (item_rect.x + 15, item_rect.y + 10))

        desc_text = text(FONT_SMALL, item['desc'], GRAY)
        screen.blit(desc_text, (item_rect.x + 15, item_rect.y + 40))

        # Скільки таких предметів уже в інвентарі (ліміт — 10)
        count = player_inv.get(item['key'], 0)
        inventory_text = text(FONT_SMALL, f"In inventory: {count}/10", ELECTRIC if count < 10 else RED)
        screen.blit(inventory_text, (item_rect.x + 15, item_rect.y + 65))

        price_color = GREEN if player_money >= item['price'] and count < 10 else RED
        price_text = text(FONT_MEDIUM, f"${item['price']}", price_color)
        screen.blit(price_text, (item_rect.right - 95, item_rect.y + 5))

        # Кнопка BUY активна (золота), лише якщо вистачає грошей і є місце в інвентарі
        button_rect = pygame.Rect(item_rect.right - 100, item_rect.centery - 5, 90, 40)
        can_buy = player_money >= item['price'] and count < 10
        button_color = GOLD_COLOR if can_buy else (100, 100, 100)
        pygame.draw.rect(screen, button_color, button_rect, border_radius=5)

        button_text = text(FONT_SMALL, "BUY", BLACK if can_buy else WHITE)
        screen.blit(button_text, (button_rect.centerx - button_text.get_width() // 2, button_rect.centery - button_text.get_height() // 2))

        buy_buttons.append({'rect': button_rect, 'key': item['key']})

    return buy_buttons


def draw_pause_menu(screen, resume_button, skins_button, exit_button, music_slider, sfx_slider):
    """Меню паузи: затемнення екрана, панель, повзунки гучності та три кнопки."""
    screen.blit(overlay(SCREEN_WIDTH, SCREEN_HEIGHT, 150), (0, 0))

    menu_rect = pygame.Rect(SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT // 2 - 280, 400, 560)
    pygame.draw.rect(screen, UI_BG_COLOR, menu_rect, border_radius=20)
    pygame.draw.rect(screen, ELECTRIC, menu_rect, 3, border_radius=20)

    title_text = text(FONT_MEDIUM, "PAUSE", WHITE)
    screen.blit(title_text, (menu_rect.centerx - title_text.get_width() // 2, menu_rect.y + 30))

    music_slider.draw(screen)
    sfx_slider.draw(screen)

    resume_button.draw(screen)
    skins_button.draw(screen)
    exit_button.draw(screen)


def draw_ingame_shop(screen, back_button):
    """Магазин скінів усередині гри (відкривається з паузи). Повертає список кнопок BUY/SELECT."""
    screen.blit(overlay(SCREEN_WIDTH, SCREEN_HEIGHT, 200), (0, 0))
    shop_rect = pygame.Rect(SCREEN_WIDTH // 2 - 400, SCREEN_HEIGHT // 2 - 300, 800, 600)
    pygame.draw.rect(screen, (30, 30, 40), shop_rect, border_radius=20)
    pygame.draw.rect(screen, GOLD_COLOR, shop_rect, 3, border_radius=20)

    title_text = text(FONT_LARGE, "SKIN SHOP", GOLD_COLOR)
    screen.blit(title_text, (shop_rect.centerx - title_text.get_width() // 2, shop_rect.y + 20))
    gems_text = text(FONT_MEDIUM, f"G: {user_data.get('gems', 0)}", (0, 255, 255))
    screen.blit(gems_text, (shop_rect.x + 40, shop_rect.y + 40))

    action_buttons = []
    y_offset = 120
    x_offset = shop_rect.x + 50

    # Окремий рядок для кожного скіна
    for skin_key, skin_data in SKINS.items():
        item_rect = pygame.Rect(x_offset, shop_rect.y + y_offset, 700, 100)
        pygame.draw.rect(screen, (50, 50, 60), item_rect, border_radius=10)
        image = getattr(Files, skin_key, Files.default)
        if image:
            screen.blit(scaled(image, 60, 60), (item_rect.x + 20, item_rect.y + 20))

        screen.blit(text(FONT_MEDIUM, skin_data['name'], WHITE), (item_rect.x + 100, item_rect.y + 35))
        price_text = text(FONT_SMALL, f"Price: {skin_data['price']}", YELLOW) if skin_data['price'] > 0 else text(FONT_SMALL, "FREE", GREEN)
        screen.blit(price_text, (item_rect.x + 250, item_rect.y + 40))

        button_rect = pygame.Rect(item_rect.right - 150, item_rect.y + 25, 130, 50)
        owned = skin_key in user_data['owned_skins']
        current = user_data['current_skin'] == skin_key

        # Колір і напис кнопки: SELECTED (вибрано) / SELECT (куплено) / BUY (вистачає гемів) / NO $ (не вистачає)
        button_color = (0, 100, 0) if current else (
            ELECTRIC if owned else (GOLD_COLOR if user_data['gems'] >= skin_data['price'] else RED))
        button_label = "SELECTED" if current else (
            "SELECT" if owned else ("BUY" if user_data['gems'] >= skin_data['price'] else "NO $"))

        pygame.draw.rect(screen, button_color, button_rect, border_radius=8)
        label_surface = text(FONT_SMALL, button_label, BLACK if button_color == GOLD_COLOR else WHITE)
        screen.blit(label_surface, (button_rect.centerx - label_surface.get_width() // 2, button_rect.centery - label_surface.get_height() // 2))

        action_buttons.append({'rect': button_rect, 'key': skin_key, 'action': 'select' if owned else 'buy', 'price': skin_data['price']})
        y_offset += 120

    back_button.rect.topleft = (shop_rect.centerx - 50, shop_rect.bottom - 70)
    back_button.draw(screen)
    return action_buttons
