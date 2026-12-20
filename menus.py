import sys

import pygame

from settings import (
    screen, W, H, SKINS, user_data, font, lfont,
    WHITE, GREEN, ELECTRIC, GOLD_COLOR,
)
from utils import save_user_data
from assets import Files
from ui import Button, InputBox
from game import multiplayer_game


def shop_menu():
    global user_data
    pygame.mixer.music.stop()

    back_btn = Button(20, 20, 150, 60, "BACK", font)
    skin_buttons = []
    keys = list(SKINS.keys())
    for i, key in enumerate(keys):
        bx, by = W // 2 - 300 + (i % 3) * 220, 200 + (i // 3) * 250
        skin_buttons.append({'key': key, 'rect': pygame.Rect(bx, by, 200, 230), 'data': SKINS[key]})

    while True:
        screen.fill((30, 30, 30))
        mp = pygame.mouse.get_pos()
        for e in pygame.event.get():
            if e.type == pygame.QUIT: pygame.quit(); sys.exit()
            if e.type == pygame.MOUSEBUTTONDOWN:
                if back_btn.clicked(mp): return
                for sb in skin_buttons:
                    if sb['rect'].collidepoint(mp):
                        k, pr = sb['key'], sb['data']['price']
                        if k in user_data['owned_skins']:
                            user_data['current_skin'] = k
                            save_user_data(user_data)
                        elif user_data['gems'] >= pr:
                            user_data['gems'] -= pr
                            user_data['owned_skins'].append(k)
                            user_data['current_skin'] = k
                            save_user_data(user_data)

        back_btn.draw(screen)
        screen.blit(lfont.render(f"GEMS: {user_data['gems']}", True, GOLD_COLOR), (W - 300, 30))
        t = lfont.render("SKIN SHOP", True, WHITE)
        screen.blit(t, (W // 2 - t.get_width() // 2, 50))

        for sb in skin_buttons:
            r, k, d = sb['rect'], sb['key'], sb['data']
            col = (0, 100, 0) if k == user_data['current_skin'] else (
                (80, 80, 80) if r.collidepoint(mp) else (60, 60, 60))
            pygame.draw.rect(screen, col, r, border_radius=15)
            pygame.draw.rect(screen, WHITE, r, 2, border_radius=15)

            img = getattr(Files, k, None)
            if img: screen.blit(pygame.transform.scale(img, (100, 100)), (r.centerx - 50, r.y + 20))

            nm = font.render(d['name'], True, WHITE)
            screen.blit(nm, (r.centerx - nm.get_width() // 2, r.y + 130))

            st_txt = "EQUIPPED" if k == user_data['current_skin'] else (
                "OWNED" if k in user_data['owned_skins'] else f"{d['price']} G")
            st_col = GREEN if k == user_data['current_skin'] else (
                ELECTRIC if k in user_data['owned_skins'] else GOLD_COLOR)
            st = font.render(st_txt, True, st_col)
            screen.blit(st, (r.centerx - st.get_width() // 2, r.y + 170))
        pygame.display.flip()


def main_menu():
    pygame.mixer.music.stop()

    btns = [
        Button(W // 2 - 150, H // 2 - 120, 300, 100, "HOST", lfont, infl=8),
        Button(W // 2 - 150, H // 2, 300, 100, "JOIN", lfont, infl=8),
        Button(W // 2 - 150, H // 2 + 240, 300, 100, "EXIT", lfont, infl=8),
        Button(W // 2 - 150, H // 2 + 120, 300, 100, "SHOP", lfont, infl=8),
    ]
    nb = InputBox(W // 2 - 150, H // 2 - 180, 300, 50, "Fog")
    ib = InputBox(W // 2 + 170, H // 2 + 20, 300, 50, "127.0.0.1")

    while True:
        screen.blit(Files.background, (0, 0))
        mp = pygame.mouse.get_pos()
        for e in pygame.event.get():
            if e.type == pygame.QUIT: pygame.quit(); sys.exit()
            nb.handle_event(e)
            ib.handle_event(e)
            if e.type == pygame.MOUSEBUTTONDOWN:
                if btns[0].clicked(mp): multiplayer_game(nb.text, True)
                if btns[1].clicked(mp): multiplayer_game(nb.text, False, ib.text)
                if btns[2].clicked(mp): pygame.quit(); sys.exit()
                if btns[3].clicked(mp): shop_menu()

        nb.draw(screen)
        ib.draw(screen)
        for b in btns: b.draw(screen)
        pygame.display.flip()
