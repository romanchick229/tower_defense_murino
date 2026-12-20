import random
import sys

import pygame

from settings import (
    screen, clock, W, H, FPS, PLAYER_SPEED, SPIDER_SPAWN_INTERVAL, TILE_SIZE,
    WORLD_W, WORLD_H, PATH, TURRET_POSITIONS, SPAWN_POS, BASE_POS, SHOP_POS,
    SKINS, user_data, font, sfont, s1font, lfont,
    WHITE, BLACK, RED, GREEN, YELLOW, GRAY, ELECTRIC, GOLD_COLOR, BOSS_HP_COLOR,
)
from utils import save_user_data
from assets import Files
from entities import Spider, WebProjectile
from ui import VolumeSlider, Button
from network import Multiplayer
from interface import (
    draw_upgrade_menu, draw_artur_shop_menu, draw_pause_menu, draw_ingame_shop,
)


# ---------------- Основна гра ----------------
def multiplayer_game(nick, host=False, host_ip=''):
    try:
        pygame.mixer.music.set_volume(user_data.get("music_volume", 0.5))
        pygame.mixer.music.play(-1)
    except:
        pass

    mp = Multiplayer(nick, host, host_ip)
    if not host and not mp.running:
        return

    p_idx = mp.my_index

    music_slider = VolumeSlider(W // 2 - 20, H // 2 - 220, 200, 20,
                                initial_vol=user_data.get("music_volume", 0.5),
                                label="Music", slider_type="music")
    sfx_slider = VolumeSlider(W // 2 - 20, H // 2 - 170, 200, 20,
                              initial_vol=user_data.get("sfx_volume", 0.5),
                              label="SFX", slider_type="sfx")

    menu_btn = Button(20, 20, 100, 40, "MENU", font, color=(50, 50, 200), bg=(0, 0, 100))

    cx, cy = W // 2, H // 2
    btn_res = Button(cx - 100, cy - 100, 200, 50, "RESUME", font, color=GREEN, bg=(0, 50, 0))
    btn_shp = Button(cx - 100, cy - 30, 200, 50, "SKINS", font, color=GOLD_COLOR, bg=(50, 40, 0))
    btn_q = Button(cx - 100, cy + 40, 200, 50, "EXIT", font, color=RED, bg=(50, 0, 0))
    btn_back = Button(0, 0, 100, 50, "BACK", font, color=GRAY, bg=(50, 50, 50))

    sel_turret_pos = None
    show_upg = False
    show_artur_shop = False
    artur_buttons = []

    paused = False
    in_shop = False
    upg_btn_rect = None

    prev_wave = mp.wave
    gem_rew_txt = ""
    gem_timer = 0

    wait_counter = 0
    while wait_counter < 100 and mp.running:
        with mp.data_lock:
            if p_idx in mp.players_data:
                break
        pygame.time.wait(50)
        wait_counter += 1
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                mp.close()
                pygame.quit()
                sys.exit()

    if not mp.running:
        return

    while mp.running:
        clock.tick(FPS)

        dx, dy = 0, 0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                mp.close()
                pygame.quit()
                sys.exit()

            if paused and not in_shop:
                music_slider.handle_event(event)
                sfx_slider.handle_event(event)

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if in_shop:
                        in_shop = False
                    elif show_artur_shop:
                        show_artur_shop = False
                    else:
                        paused = not paused
                        show_upg = False

                if not paused and not in_shop:
                    if event.key == pygame.K_e:
                        with mp.data_lock:
                            my_p = mp.players_data.get(p_idx)
                        if my_p:
                            dist_shop = ((my_p['x'] - SHOP_POS[0]) ** 2 + (my_p['y'] - SHOP_POS[1]) ** 2) ** 0.5
                            if dist_shop < 150:
                                show_artur_shop = not show_artur_shop
                                show_upg = False
                            else:
                                show_artur_shop = False
                                nearest, min_d = None, 100
                                for pos in TURRET_POSITIONS:
                                    d = ((my_p['x'] - pos[0]) ** 2 + (my_p['y'] - pos[1]) ** 2) ** 0.5
                                    if d < min_d: min_d = d; nearest = pos

                                if nearest:
                                    with mp.data_lock:
                                        ext = next((t for t in mp.turrets if t.x == nearest[0] and t.y == nearest[1]), None)
                                    if ext:
                                        sel_turret_pos = nearest
                                        show_upg = not show_upg
                                    else:
                                        show_upg = False
                                        if host:
                                            mp.handle_action(p_idx, 'build', nearest)
                                        else:
                                            mp.client_send({'action': 'build', 'target_pos': nearest})
                                else:
                                    show_upg = False

                    if event.key == pygame.K_1:
                        with mp.data_lock:
                            my_p = mp.players_data.get(p_idx)
                        if my_p and my_p['inventory'].get('spike', 0) > 0:
                            place_x, place_y = my_p['x'], my_p['y']
                            if host:
                                mp.handle_action(p_idx, 'place_trap', (place_x, place_y), 'spike')
                            else:
                                mp.client_send({'action': 'place_trap', 'target_pos': (place_x, place_y), 'item_type': 'spike'})

                    if event.key == pygame.K_2:
                        with mp.data_lock:
                            my_p = mp.players_data.get(p_idx)
                        if my_p and my_p['inventory'].get('wall', 0) > 0:
                            place_x, place_y = my_p['x'], my_p['y']
                            if host:
                                mp.handle_action(p_idx, 'place_trap', (place_x, place_y), 'wall')
                            else:
                                mp.client_send({'action': 'place_trap', 'target_pos': (place_x, place_y), 'item_type': 'wall'})

                    if event.key == pygame.K_3:
                        with mp.data_lock:
                            my_p = mp.players_data.get(p_idx)
                        if my_p and my_p['inventory'].get('mine', 0) > 0:
                            place_x, place_y = my_p['x'], my_p['y']
                            if host:
                                mp.handle_action(p_idx, 'place_trap', (place_x, place_y), 'mine')
                            else:
                                mp.client_send({'action': 'place_trap', 'target_pos': (place_x, place_y), 'item_type': 'mine'})

                    if event.key == pygame.K_4:
                        with mp.data_lock:
                            my_p = mp.players_data.get(p_idx)
                        if my_p and my_p['inventory'].get('ground_spike', 0) > 0:
                            place_x, place_y = my_p['x'], my_p['y']
                            if host:
                                mp.handle_action(p_idx, 'place_trap', (place_x, place_y), 'ground_spike')
                            else:
                                mp.client_send({'action': 'place_trap', 'target_pos': (place_x, place_y), 'item_type': 'ground_spike'})

            if event.type == pygame.MOUSEBUTTONDOWN:
                if in_shop:
                    if btn_back.clicked(event.pos): in_shop = False
                    sx, sy = W // 2 - 400, H // 2 - 300
                    y_off = 120
                    for key, data in SKINS.items():
                        br = pygame.Rect(sx + 50 + 700 - 150, sy + y_off + 25, 130, 50)
                        if br.collidepoint(event.pos):
                            if key in user_data['owned_skins']:
                                user_data['current_skin'] = key
                                save_user_data(user_data)
                            elif user_data['gems'] >= data['price']:
                                user_data['gems'] -= data['price']
                                user_data['owned_skins'].append(key)
                                user_data['current_skin'] = key
                                save_user_data(user_data)
                        y_off += 120

                elif paused:
                    if btn_res.clicked(event.pos):
                        paused = False
                    elif btn_shp.clicked(event.pos):
                        in_shop = True
                    elif btn_q.clicked(event.pos):
                        mp.close()
                        pygame.mixer.music.stop()
                        return

                elif show_artur_shop:
                    for b in artur_buttons:
                        if b['rect'].collidepoint(event.pos):
                            if host:
                                mp.handle_action(p_idx, 'buy_item', item_type=b['key'])
                            else:
                                mp.client_send({'action': 'buy_item', 'item_type': b['key']})
                            show_artur_shop = False

                else:
                    if menu_btn.clicked(event.pos):
                        paused = True
                        show_upg = False
                        show_artur_shop = False
                    if show_upg and upg_btn_rect and upg_btn_rect.collidepoint(event.pos):
                        if sel_turret_pos:
                            if host:
                                mp.handle_action(p_idx, 'upgrade', sel_turret_pos)
                            else:
                                mp.client_send({'action': 'upgrade', 'target_pos': sel_turret_pos})

        # Рух гравця
        if not paused and not in_shop:
            keys = pygame.key.get_pressed()
            if keys[pygame.K_w]: dy -= PLAYER_SPEED
            if keys[pygame.K_s]: dy += PLAYER_SPEED
            if keys[pygame.K_a]: dx -= PLAYER_SPEED
            if keys[pygame.K_d]: dx += PLAYER_SPEED

        # Перевірка game over
        with mp.data_lock:
            if mp.game_over:
                user_data['gems'] += 50
                save_user_data(user_data)
                mp.close()
                pygame.mixer.music.stop()
                return

            if mp.wave > prev_wave:
                base_reward = 0
                if prev_wave == 10:
                    base_reward = 10
                elif prev_wave == 15:
                    base_reward = 10
                elif prev_wave >= 20:
                    base_reward = 10

                if base_reward > 0:
                    user_data['gems'] += base_reward
                    save_user_data(user_data)
                    gem_rew_txt = f"Wave Complete! +{base_reward} Gems"
                    gem_timer = 180

                prev_wave = mp.wave
                mp.boss_spawned_this_wave = False

        if gem_timer > 0: gem_timer -= 1

        if host:
            with mp.data_lock:
                p = mp.players_data.get(p_idx)
                if p:
                    p['x'] = max(-500, min(WORLD_W + 500, p['x'] + dx))
                    p['y'] = max(-500, min(WORLD_H + 500, p['y'] + dy))
                    p['skin'] = user_data.get('current_skin', 'default')

            now = pygame.time.get_ticks()

            with mp.data_lock:
                is_boss_wave = (mp.wave == 10 or mp.wave == 15)
                max_spiders_base = mp.wave * 6

                if is_boss_wave:
                    max_spiders_base = max(3, int(max_spiders_base * 0.25))

                if is_boss_wave and not mp.boss_spawned_this_wave:
                    b_type = 'king' if mp.wave == 10 else 'imperator'
                    boss = Spider(b_type, mp.wave)
                    mp.spiders.append(boss)
                    mp.boss_spawned_this_wave = True

                spawn_interval = SPIDER_SPAWN_INTERVAL - mp.wave * 100
                if spawn_interval < 400: spawn_interval = 400
                if is_boss_wave: spawn_interval *= 1.5

                if now - mp.last_spawn_time > spawn_interval and mp.spawned_this_wave < max_spiders_base:
                    mp.spiders.append(Spider('blue' if (mp.wave >= 5 and random.random() < 0.3) else 'normal', mp.wave))
                    mp.spawned_this_wave += 1
                    mp.last_spawn_time = now

                if len(mp.spiders) == 0 and mp.spawned_this_wave >= max_spiders_base:
                    if not (is_boss_wave and not mp.boss_spawned_this_wave):
                        mp.wave += 1
                        mp.spawned_this_wave = 0
                        mp.last_spawn_time = now

                for t in mp.turrets:
                    t.update(mp.spiders)

                for trap in mp.traps[:]:
                    trap.update(mp.spiders, mp.wave)
                    if not trap.active and (trap.type != 'mine' or trap.explode_anim <= 0):
                        mp.traps.remove(trap)

                for s in mp.spiders[:]:
                    s.move(mp.traps)
                    new_webs = s.try_attack()
                    mp.webs.extend(new_webs)

                    if s.hp <= 0:
                        rew = 20
                        if s.type == 'blue': rew = 40
                        elif s.type == 'king': rew = 250
                        elif s.type == 'imperator': rew = 450

                        rew = rew // max(1, len(mp.players_data))
                        for pl in mp.players_data.values():
                            pl['money'] += rew
                        mp.spiders.remove(s)
                    elif ((s.x - PATH[-1][0]) ** 2 + (s.y - PATH[-1][1]) ** 2) ** 0.5 < 50:
                        dmg = 150
                        if s.type in ['king', 'imperator']: dmg = 1000
                        mp.BASE_HP -= dmg
                        mp.spiders.remove(s)

                damage = 30
                for w in mp.webs[:]:
                    res = w.update(mp.players_data, mp.BASE_HP)
                    if isinstance(res, list) and len(res) > 0 and isinstance(res[0], WebProjectile):
                        mp.webs.extend(res)
                    if 'HIT_PLAYER' in res:
                        for s in mp.spiders:
                            if s.type == 'king':
                                damage = 30
                                break
                            elif s.type == 'imperator':
                                damage = 35
                                break
                        mp.BASE_HP -= damage

                    if not w.active:
                        mp.webs.remove(w)

                if mp.BASE_HP <= 0:
                    mp.game_over = True

            mp.broadcast_all()
        else:
            with mp.data_lock:
                p = mp.players_data.get(p_idx)
                if p:
                    p['x'] = max(-500, min(WORLD_W + 500, p['x'] + dx))
                    p['y'] = max(-500, min(WORLD_H + 500, p['y'] + dy))

            mp.client_send({
                'dx': dx,
                'dy': dy,
                'skin': user_data.get('current_skin', 'default')
            })

        # --- МАЛЮВАННЯ ---
        with mp.data_lock:
            curr_p = mp.players_data.get(p_idx)
            if not curr_p:
                screen.fill(BLACK)
                wait_txt = font.render("Connecting...", True, WHITE)
                screen.blit(wait_txt, (W // 2 - wait_txt.get_width() // 2, H // 2))
                pygame.display.flip()
                continue

            players_copy = dict(mp.players_data)
            turrets_copy = list(mp.turrets)
            spiders_copy = list(mp.spiders)
            traps_copy = list(mp.traps)
            webs_copy = list(mp.webs)
            base_hp = mp.BASE_HP
            wave = mp.wave

        cx, cy = int(curr_p['x'] - W // 2), int(curr_p['y'] - H // 2)

        # Тайли
        for ty in range(cy // TILE_SIZE, (cy + H) // TILE_SIZE + 2):
            for tx in range(cx // TILE_SIZE, (cx + W) // TILE_SIZE + 2):
                screen.blit(Files.grass, (tx * TILE_SIZE - cx, ty * TILE_SIZE - cy))

        # Дорога
        road_img = Files.road
        rw = road_img.get_width()
        step_dist = rw / 1.1
        for i in range(len(PATH) - 1):
            p1, p2 = PATH[i], PATH[i + 1]
            dist = ((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2) ** 0.5
            num_steps = max(1, int(dist / step_dist))
            for st in range(num_steps + 1):
                lx = p1[0] + (p2[0] - p1[0]) * (st / num_steps)
                ly = p1[1] + (p2[1] - p1[1]) * (st / num_steps)
                if cx - rw < lx < cx + W + rw and cy - rw < ly < cy + H + rw:
                    screen.blit(road_img, (lx - rw // 2 - cx, ly - rw // 2 - cy))

        screen.blit(Files.spawn, (SPAWN_POS[0] - 60 - cx, SPAWN_POS[1] - 60 - cy))
        screen.blit(Files.base, (BASE_POS[0] - 60 - cx, BASE_POS[1] - 60 - cy))

        screen.blit(Files.sg1, (700 - cx, -50 - cy))
        screen.blit(Files.sg0, (700 - cx, 2500 - cy))
        screen.blit(Files.sg2, (1500 - cx, -50 - cy))
        screen.blit(Files.sg0, (1500 - cx, 820 - cy))

        screen.blit(Files.artur_shop, (SHOP_POS[0] - 75 - cx, SHOP_POS[1] - 75 - cy))
        if ((curr_p['x'] - SHOP_POS[0]) ** 2 + (curr_p['y'] - SHOP_POS[1]) ** 2) ** 0.5 < 150:
            screen.blit(sfont.render("E - SHOP", True, GOLD_COLOR), (SHOP_POS[0] - cx - 40, SHOP_POS[1] - cy - 100))

        for trap in traps_copy:
            trap.draw(cx, cy, screen)

        for pos in TURRET_POSITIONS:
            if not any(t.x == pos[0] and t.y == pos[1] for t in turrets_copy):
                rx, ry = int(pos[0] - cx), int(pos[1] - cy)
                col = YELLOW if ((curr_p['x'] - pos[0]) ** 2 + (curr_p['y'] - pos[1]) ** 2) ** 0.5 < 100 else (120, 120, 120)
                if col == YELLOW and not paused and not show_artur_shop:
                    screen.blit(sfont.render("E", True, YELLOW), (rx + 25, ry - 40))
                pygame.draw.line(screen, col, (rx - 20, ry - 20), (rx + 20, ry + 20), 6)
                pygame.draw.line(screen, col, (rx + 20, ry - 20), (rx - 20, ry + 20), 6)

        act_t_obj = None
        for t in turrets_copy:
            is_sel = (show_upg and sel_turret_pos == (t.x, t.y))
            if is_sel: act_t_obj = t
            t.draw(cx, cy, is_selected=is_sel)

        for w in webs_copy:
            w.draw(cx, cy, screen)

        active_boss = None
        for s in spiders_copy:
            if s.type == 'king':
                img = Files.king_spider
                active_boss = s
            elif s.type == 'imperator':
                img = Files.imperator_spider
                active_boss = s
            elif s.type == 'blue':
                img = Files.mega_spider
            else:
                img = Files.spider

            screen.blit(pygame.transform.rotate(img, s.angle), img.get_rect(center=(s.x - cx, s.y - cy)).topleft)

            if s.type not in ['king', 'imperator']:
                bar_width = 60
                bar_height = 10
                bar_x = (s.x - cx) - bar_width // 2
                bar_y = (s.y - cy) - 50
                pygame.draw.rect(screen, BLACK, (bar_x, bar_y, bar_width, bar_height), border_radius=4)
                pygame.draw.rect(screen, RED, (bar_x + 2, bar_y + 2, bar_width - 4, bar_height - 4), border_radius=3)
                health_ratio = max(0, s.hp) / s.max_hp
                current_health_width = (bar_width - 4) * health_ratio
                if current_health_width > 0:
                    pygame.draw.rect(screen, GREEN, (bar_x + 2, bar_y + 2, int(current_health_width), bar_height - 4), border_radius=3)

        for pid, p_data in players_copy.items():
            skin = getattr(Files, p_data.get('skin', 'default'), Files.default)
            screen.blit(skin, (int(p_data['x'] - cx - 35), int(p_data['y'] - cy - 35)))

            if pid != p_idx:
                txt = sfont.render(p_data['nick'], True, WHITE)
                screen.blit(txt, (int(p_data['x'] - cx - txt.get_width() // 2), int(p_data['y'] - cy - 60)))

        # UI бар HP бази
        bar_x, bar_y = W // 2 - 250, 25
        pygame.draw.rect(screen, (150, 0, 0), (bar_x, bar_y, 500, 40), border_radius=8)
        pygame.draw.rect(screen, (0, 200, 0), (bar_x, bar_y, int(500 * max(0, base_hp / 1500)), 40), border_radius=8)
        pygame.draw.rect(screen, BLACK, (bar_x, bar_y, 500, 40), 3, border_radius=8)
        ht = font.render(f"{base_hp} / 1500", True, BLACK)
        screen.blit(ht, (bar_x + 250 - ht.get_width() // 2, bar_y + 20 - ht.get_height() // 2))

        if active_boss:
            boss_bar_y = H - 80
            boss_name = "Ptizeed - King of Spiders" if active_boss.type == 'king' else "Karakurt - Empress of Spiders"
            pygame.draw.rect(screen, (50, 0, 0), (bar_x, boss_bar_y, 500, 40), border_radius=8)
            hp_pct = max(0, active_boss.hp / active_boss.max_hp)
            pygame.draw.rect(screen, BOSS_HP_COLOR, (bar_x, boss_bar_y, int(500 * hp_pct), 40), border_radius=8)
            pygame.draw.rect(screen, WHITE, (bar_x, boss_bar_y, 500, 40), 3, border_radius=8)
            bt = font.render(f"{boss_name}: {int(active_boss.hp)}", True, WHITE)
            screen.blit(bt, (bar_x + 250 - bt.get_width() // 2, boss_bar_y - 35))

        ui_p = pygame.Rect(10, H - 165, 350, 155)
        pygame.draw.rect(screen, (0, 0, 0, 180), ui_p, border_radius=12)
        pygame.draw.rect(screen, ELECTRIC, ui_p, 2, border_radius=12)
        screen.blit(font.render(f"Cash: ${curr_p['money']}", True, GREEN), (25, H - 145))
        screen.blit(font.render(f"Wave: {wave}", True, YELLOW), (25, H - 105))

        inv = curr_p.get('inventory', {})
        inv_y = H - 70
        screen.blit(s1font.render("Inventory:", True, GRAY), (190, inv_y - 85))

        spike_count = inv.get('spike', 0)
        screen.blit(s1font.render(f"1: Spike - {spike_count}", True, YELLOW if spike_count > 0 else GRAY), (190, inv_y - 55))

        wall_count = inv.get('wall', 0)
        screen.blit(s1font.render(f"2: Wall - {wall_count}", True, YELLOW if wall_count > 0 else GRAY), (190, inv_y - 30))

        mine_count = inv.get('mine', 0)
        screen.blit(s1font.render(f"3: Mine - {mine_count}", True, YELLOW if mine_count > 0 else GRAY), (190, inv_y - 5))

        ground_spike_count = inv.get('ground_spike', 0)
        screen.blit(s1font.render(f"4: G.Spike - {ground_spike_count}", True, YELLOW if ground_spike_count > 0 else GRAY), (190, inv_y + 20))

        if not in_shop: menu_btn.draw(screen)

        if gem_timer > 0:
            rs = lfont.render(gem_rew_txt, True, (0, 255, 255))
            screen.blit(rs, (W // 2 - rs.get_width() // 2, H // 2 - 100))

        if show_upg and act_t_obj and not paused:
            upg_btn_rect = draw_upgrade_menu(screen, act_t_obj, curr_p['money'], cx, cy)

        if show_artur_shop and not paused:
            artur_buttons = draw_artur_shop_menu(screen, curr_p['money'], curr_p.get('inventory', {}))

        if in_shop:
            draw_ingame_shop(screen, btn_back)
        elif paused:
            draw_pause_menu(screen, btn_res, btn_shp, btn_q, music_slider, sfx_slider)

        pygame.display.flip()
