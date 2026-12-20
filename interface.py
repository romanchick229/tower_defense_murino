import pygame

from settings import (
    W, H, font, sfont, lfont, user_data, SKINS, MAX_TURRET_LEVEL,
    WHITE, BLACK, RED, GREEN, YELLOW, GRAY, ELECTRIC, GOLD_COLOR, UI_BG_COLOR,
)
from assets import Files


# ---------------- Інтерфейси ----------------
def draw_upgrade_menu(screen, turret, player_money, cx, cy):
    panel_w, panel_h = 300, 350
    panel_x, panel_y = W - panel_w - 20, H - panel_h - 20

    surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    pygame.draw.rect(surf, UI_BG_COLOR, (0, 0, panel_w, panel_h), border_radius=15)
    pygame.draw.rect(surf, ELECTRIC, (0, 0, panel_w, panel_h), 2, border_radius=15)
    screen.blit(surf, (panel_x, panel_y))

    title = font.render(f"Turret LVL {turret.level}", True, YELLOW)
    screen.blit(title, (panel_x + panel_w // 2 - title.get_width() // 2, panel_y + 15))

    stats = [f"Damage: {turret.get_damage()}", f"Range: {int(turret.get_range())}", f"Rate: {turret.fire_rate}"]
    for i, txt in enumerate(stats):
        screen.blit(sfont.render(txt, True, WHITE), (panel_x + 20, panel_y + 60 + i * 30))

    cost = turret.get_upgrade_cost()
    if turret.level < MAX_TURRET_LEVEL:
        cost_txt = font.render(f"Upgrade: ${cost}", True, GREEN if player_money >= cost else RED)
        screen.blit(cost_txt, (panel_x + panel_w // 2 - cost_txt.get_width() // 2, panel_y + 180))

        btn_rect = pygame.Rect(panel_x + 50, panel_y + 230, 200, 50)
        col = (0, 200, 0) if btn_rect.collidepoint(pygame.mouse.get_pos()) else (0, 150, 0)
        pygame.draw.rect(screen, col, btn_rect, border_radius=10)
        pygame.draw.rect(screen, WHITE, btn_rect, 2, border_radius=10)
        btx = font.render("UPGRADE", True, WHITE)
        screen.blit(btx, (btn_rect.centerx - btx.get_width() // 2, btn_rect.centery - btx.get_height() // 2))
        return btn_rect
    else:
        mtx = font.render("MAX LEVEL", True, ELECTRIC)
        screen.blit(mtx, (panel_x + panel_w // 2 - mtx.get_width() // 2, panel_y + 200))
        return None


def draw_artur_shop_menu(screen, player_money, player_inv):
    panel_w, panel_h = 500, 700
    panel_x, panel_y = W // 2 - panel_w // 2, H // 2 - panel_h // 2

    surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    pygame.draw.rect(surf, (30, 20, 10, 240), (0, 0, panel_w, panel_h), border_radius=15)
    pygame.draw.rect(surf, GOLD_COLOR, (0, 0, panel_w, panel_h), 3, border_radius=15)
    screen.blit(surf, (panel_x, panel_y))

    title = font.render("ARTUR'S SHOP", True, GOLD_COLOR)
    screen.blit(title, (panel_x + panel_w // 2 - title.get_width() // 2, panel_y + 20))

    items = [
        {'name': 'Spike', 'price': 200, 'key': 'spike', 'desc': 'Small Trap (1 use)'},
        {'name': 'Wall', 'price': 450, 'key': 'wall', 'desc': 'Blocks enemies (1000 HP)'},
        {'name': 'Mine', 'price': 700, 'key': 'mine', 'desc': 'Explodes on contact (2x DMG)'},
        {'name': 'Ground Spike', 'price': 370, 'key': 'ground_spike', 'desc': 'Damages over time (90s)'}
    ]

    buy_buttons = []
    y_off = 70

    for item in items:
        item_rect = pygame.Rect(panel_x + 20, panel_y + y_off, 455, 100)
        pygame.draw.rect(screen, (50, 40, 30), item_rect, border_radius=10)

        name_t = font.render(item['name'], True, WHITE)
        screen.blit(name_t, (item_rect.x + 15, item_rect.y + 10))

        desc_t = sfont.render(item['desc'], True, GRAY)
        screen.blit(desc_t, (item_rect.x + 15, item_rect.y + 40))

        count = player_inv.get(item['key'], 0)
        inv_t = sfont.render(f"In inventory: {count}/10", True, ELECTRIC if count < 10 else RED)
        screen.blit(inv_t, (item_rect.x + 15, item_rect.y + 65))

        price_col = GREEN if player_money >= item['price'] and count < 10 else RED
        price_t = font.render(f"${item['price']}", True, price_col)
        screen.blit(price_t, (item_rect.right - 95, item_rect.y + 5))

        btn_rect = pygame.Rect(item_rect.right - 100, item_rect.centery - 5, 90, 40)
        can_buy = player_money >= item['price'] and count < 10
        b_col = GOLD_COLOR if can_buy else (100, 100, 100)
        pygame.draw.rect(screen, b_col, btn_rect, border_radius=5)

        btx = sfont.render("BUY", True, BLACK if can_buy else WHITE)
        screen.blit(btx, (btn_rect.centerx - btx.get_width() // 2, btn_rect.centery - btx.get_height() // 2))

        buy_buttons.append({'rect': btn_rect, 'key': item['key']})
        y_off += 110

    return buy_buttons


def draw_pause_menu(screen, r_btn, s_btn, q_btn, music_slider, sfx_slider):
    o = pygame.Surface((W, H), pygame.SRCALPHA)
    o.fill((0, 0, 0, 150))
    screen.blit(o, (0, 0))

    mr = pygame.Rect(W // 2 - 200, H // 2 - 280, 400, 560)
    pygame.draw.rect(screen, UI_BG_COLOR, mr, border_radius=20)
    pygame.draw.rect(screen, ELECTRIC, mr, 3, border_radius=20)

    t = font.render("PAUSE", True, WHITE)
    screen.blit(t, (mr.centerx - t.get_width() // 2, mr.y + 30))

    music_slider.draw(screen)
    sfx_slider.draw(screen)

    r_btn.draw(screen)
    s_btn.draw(screen)
    q_btn.draw(screen)


def draw_ingame_shop(screen, back_btn):
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 200))
    screen.blit(overlay, (0, 0))
    sr = pygame.Rect(W // 2 - 400, H // 2 - 300, 800, 600)
    pygame.draw.rect(screen, (30, 30, 40), sr, border_radius=20)
    pygame.draw.rect(screen, GOLD_COLOR, sr, 3, border_radius=20)

    t = lfont.render("SKIN SHOP", True, GOLD_COLOR)
    screen.blit(t, (sr.centerx - t.get_width() // 2, sr.y + 20))
    gt = font.render(f"Gems: {user_data.get('gems', 0)}", True, (0, 255, 255))
    screen.blit(gt, (sr.x + 40, sr.y + 40))

    action_buttons = []
    y_off = 120
    x_off = sr.x + 50

    for key, data in SKINS.items():
        ir = pygame.Rect(x_off, sr.y + y_off, 700, 100)
        pygame.draw.rect(screen, (50, 50, 60), ir, border_radius=10)
        img = getattr(Files, key, Files.default)
        if img: screen.blit(pygame.transform.scale(img, (60, 60)), (ir.x + 20, ir.y + 20))

        screen.blit(font.render(data['name'], True, WHITE), (ir.x + 100, ir.y + 35))
        pt = sfont.render(f"Price: {data['price']}", True, YELLOW) if data['price'] > 0 else sfont.render("FREE", True, GREEN)
        screen.blit(pt, (ir.x + 250, ir.y + 40))

        br = pygame.Rect(ir.right - 150, ir.y + 25, 130, 50)
        owned = key in user_data['owned_skins']
        current = user_data['current_skin'] == key

        col = (0, 100, 0) if current else (
            ELECTRIC if owned else (GOLD_COLOR if user_data['gems'] >= data['price'] else RED))
        txt = "SELECTED" if current else (
            "SELECT" if owned else ("BUY" if user_data['gems'] >= data['price'] else "NO $"))

        pygame.draw.rect(screen, col, br, border_radius=8)
        ts = sfont.render(txt, True, BLACK if col == GOLD_COLOR else WHITE)
        screen.blit(ts, (br.centerx - ts.get_width() // 2, br.centery - ts.get_height() // 2))

        action_buttons.append({'rect': br, 'key': key, 'action': 'select' if owned else 'buy', 'price': data['price']})
        y_off += 120

    back_btn.rect.topleft = (sr.centerx - 50, sr.bottom - 70)
    back_btn.draw(screen)
    return action_buttons
