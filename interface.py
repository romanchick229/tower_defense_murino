"""Малювання ігрових панелей: покращення вежі, магазин Артура, пауза та магазин скінів.

Усі функції лише малюють і (де потрібно) повертають прямокутники кнопок,
щоб головний цикл гри міг перевірити, чи по них клікнули.
"""
import pygame

from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FONT_MEDIUM, FONT_SMALL, FONT_LARGE, user_data, SKINS, MAX_TURRET_LEVEL,
    WHITE, BLACK, RED, GREEN, YELLOW, GRAY, ELECTRIC, GOLD_COLOR, UI_BG_COLOR,
)
from assets import Files


# ---------------- Інтерфейси ----------------
def draw_upgrade_menu(screen, turret, player_money, camera_x, camera_y):
    """Панель покращення вежі (правий нижній кут). Повертає прямокутник кнопки UPGRADE або None на макс. рівні."""
    panel_width, panel_height = 300, 350
    panel_x, panel_y = SCREEN_WIDTH - panel_width - 20, SCREEN_HEIGHT - panel_height - 20

    # Напівпрозорий фон панелі з рамкою
    panel_surface = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
    pygame.draw.rect(panel_surface, UI_BG_COLOR, (0, 0, panel_width, panel_height), border_radius=15)
    pygame.draw.rect(panel_surface, ELECTRIC, (0, 0, panel_width, panel_height), 2, border_radius=15)
    screen.blit(panel_surface, (panel_x, panel_y))

    title = FONT_MEDIUM.render(f"Turret LVL {turret.level}", True, YELLOW)
    screen.blit(title, (panel_x + panel_width // 2 - title.get_width() // 2, panel_y + 15))

    # Поточні характеристики вежі
    stats = [f"Damage: {turret.get_damage()}", f"Range: {int(turret.get_range())}", f"Rate: {turret.fire_rate}"]
    for i, stat_text in enumerate(stats):
        screen.blit(FONT_SMALL.render(stat_text, True, WHITE), (panel_x + 20, panel_y + 60 + i * 30))

    cost = turret.get_upgrade_cost()
    if turret.level < MAX_TURRET_LEVEL:
        # Ціна зелена, якщо вистачає грошей, і червона — якщо ні
        cost_text = FONT_MEDIUM.render(f"Upgrade: ${cost}", True, GREEN if player_money >= cost else RED)
        screen.blit(cost_text, (panel_x + panel_width // 2 - cost_text.get_width() // 2, panel_y + 180))

        button_rect = pygame.Rect(panel_x + 50, panel_y + 230, 200, 50)
        button_color = (0, 200, 0) if button_rect.collidepoint(pygame.mouse.get_pos()) else (0, 150, 0)
        pygame.draw.rect(screen, button_color, button_rect, border_radius=10)
        pygame.draw.rect(screen, WHITE, button_rect, 2, border_radius=10)
        button_text = FONT_MEDIUM.render("UPGRADE", True, WHITE)
        screen.blit(button_text, (button_rect.centerx - button_text.get_width() // 2, button_rect.centery - button_text.get_height() // 2))
        return button_rect
    else:
        max_level_text = FONT_MEDIUM.render("MAX LEVEL", True, ELECTRIC)
        screen.blit(max_level_text, (panel_x + panel_width // 2 - max_level_text.get_width() // 2, panel_y + 200))
        return None


def draw_artur_shop_menu(screen, player_money, player_inv):
    """Меню магазину Артура (пастки). Повертає список кнопок BUY: [{'rect': ..., 'key': ...}]."""
    panel_width, panel_height = 500, 700
    panel_x, panel_y = SCREEN_WIDTH // 2 - panel_width // 2, SCREEN_HEIGHT // 2 - panel_height // 2

    panel_surface = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
    pygame.draw.rect(panel_surface, (30, 20, 10, 240), (0, 0, panel_width, panel_height), border_radius=15)
    pygame.draw.rect(panel_surface, GOLD_COLOR, (0, 0, panel_width, panel_height), 3, border_radius=15)
    screen.blit(panel_surface, (panel_x, panel_y))

    title = FONT_MEDIUM.render("ARTUR'S SHOP", True, GOLD_COLOR)
    screen.blit(title, (panel_x + panel_width // 2 - title.get_width() // 2, panel_y + 20))

    # Товари магазину: назва, ціна, ключ в інвентарі та короткий опис
    items = [
        {'name': 'Spike', 'price': 200, 'key': 'spike', 'desc': 'Small Trap (1 use)'},
        {'name': 'Wall', 'price': 450, 'key': 'wall', 'desc': 'Blocks enemies (1000 HP)'},
        {'name': 'Mine', 'price': 700, 'key': 'mine', 'desc': 'Explodes on contact (2x DMG)'},
        {'name': 'Ground Spike', 'price': 370, 'key': 'ground_spike', 'desc': 'Damages over time (90s)'}
    ]

    buy_buttons = []
    y_offset = 70

    for item in items:
        # Картка одного товару
        item_rect = pygame.Rect(panel_x + 20, panel_y + y_offset, 455, 100)
        pygame.draw.rect(screen, (50, 40, 30), item_rect, border_radius=10)

        name_text = FONT_MEDIUM.render(item['name'], True, WHITE)
        screen.blit(name_text, (item_rect.x + 15, item_rect.y + 10))

        desc_text = FONT_SMALL.render(item['desc'], True, GRAY)
        screen.blit(desc_text, (item_rect.x + 15, item_rect.y + 40))

        # Скільки таких предметів уже в інвентарі (ліміт — 10)
        count = player_inv.get(item['key'], 0)
        inventory_text = FONT_SMALL.render(f"In inventory: {count}/10", True, ELECTRIC if count < 10 else RED)
        screen.blit(inventory_text, (item_rect.x + 15, item_rect.y + 65))

        price_color = GREEN if player_money >= item['price'] and count < 10 else RED
        price_text = FONT_MEDIUM.render(f"${item['price']}", True, price_color)
        screen.blit(price_text, (item_rect.right - 95, item_rect.y + 5))

        # Кнопка BUY активна (золота), лише якщо вистачає грошей і є місце в інвентарі
        button_rect = pygame.Rect(item_rect.right - 100, item_rect.centery - 5, 90, 40)
        can_buy = player_money >= item['price'] and count < 10
        button_color = GOLD_COLOR if can_buy else (100, 100, 100)
        pygame.draw.rect(screen, button_color, button_rect, border_radius=5)

        button_text = FONT_SMALL.render("BUY", True, BLACK if can_buy else WHITE)
        screen.blit(button_text, (button_rect.centerx - button_text.get_width() // 2, button_rect.centery - button_text.get_height() // 2))

        buy_buttons.append({'rect': button_rect, 'key': item['key']})
        y_offset += 110

    return buy_buttons


def draw_pause_menu(screen, resume_button, skins_button, exit_button, music_slider, sfx_slider):
    """Меню паузи: затемнення екрана, панель, повзунки гучності та три кнопки."""
    dark_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    dark_overlay.fill((0, 0, 0, 150))
    screen.blit(dark_overlay, (0, 0))

    menu_rect = pygame.Rect(SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT // 2 - 280, 400, 560)
    pygame.draw.rect(screen, UI_BG_COLOR, menu_rect, border_radius=20)
    pygame.draw.rect(screen, ELECTRIC, menu_rect, 3, border_radius=20)

    title_text = FONT_MEDIUM.render("PAUSE", True, WHITE)
    screen.blit(title_text, (menu_rect.centerx - title_text.get_width() // 2, menu_rect.y + 30))

    music_slider.draw(screen)
    sfx_slider.draw(screen)

    resume_button.draw(screen)
    skins_button.draw(screen)
    exit_button.draw(screen)


def draw_ingame_shop(screen, back_button):
    """Магазин скінів усередині гри (відкривається з паузи). Повертає список кнопок BUY/SELECT."""
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 200))
    screen.blit(overlay, (0, 0))
    shop_rect = pygame.Rect(SCREEN_WIDTH // 2 - 400, SCREEN_HEIGHT // 2 - 300, 800, 600)
    pygame.draw.rect(screen, (30, 30, 40), shop_rect, border_radius=20)
    pygame.draw.rect(screen, GOLD_COLOR, shop_rect, 3, border_radius=20)

    title_text = FONT_LARGE.render("SKIN SHOP", True, GOLD_COLOR)
    screen.blit(title_text, (shop_rect.centerx - title_text.get_width() // 2, shop_rect.y + 20))
    gems_text = FONT_MEDIUM.render(f"G: {user_data.get('gems', 0)}", True, (0, 255, 255))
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
            screen.blit(pygame.transform.scale(image, (60, 60)), (item_rect.x + 20, item_rect.y + 20))

        screen.blit(FONT_MEDIUM.render(skin_data['name'], True, WHITE), (item_rect.x + 100, item_rect.y + 35))
        price_text = FONT_SMALL.render(f"Price: {skin_data['price']}", True, YELLOW) if skin_data['price'] > 0 else FONT_SMALL.render("FREE", True, GREEN)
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
        label_surface = FONT_SMALL.render(button_label, True, BLACK if button_color == GOLD_COLOR else WHITE)
        screen.blit(label_surface, (button_rect.centerx - label_surface.get_width() // 2, button_rect.centery - label_surface.get_height() // 2))

        action_buttons.append({'rect': button_rect, 'key': skin_key, 'action': 'select' if owned else 'buy', 'price': skin_data['price']})
        y_offset += 120

    back_button.rect.topleft = (shop_rect.centerx - 50, shop_rect.bottom - 70)
    back_button.draw(screen)
    return action_buttons
