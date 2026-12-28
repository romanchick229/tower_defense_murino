"""Головний ігровий цикл (функція multiplayer_game).

За один кадр цикл робить таке:
  1. обробляє події (клавіатура, миша, вихід);
  2. рухає гравця;
  3. якщо це хост — рахує всю логіку гри (павуки, вежі, пастки, хвилі) і розсилає стан;
     якщо клієнт — надсилає свій рух хосту;
  4. малює карту, об'єкти та інтерфейс.
"""
import random
import sys

import pygame

from settings import (
    screen, clock, SCREEN_WIDTH, SCREEN_HEIGHT, FPS, PLAYER_SPEED, SPIDER_SPAWN_INTERVAL, TILE_SIZE,
    WORLD_W, WORLD_H, ENEMY_PATH, TURRET_POSITIONS, SPAWN_POS, BASE_POS, SHOP_POS,
    SKINS, user_data, FONT_MEDIUM, FONT_SMALL, FONT_INVENTORY, FONT_LARGE,
    WHITE, BLACK, RED, GREEN, YELLOW, GRAY, ELECTRIC, GOLD_COLOR, BOSS_HP_COLOR, TURRET_ITEMS,
    CHEAT_CODE_LENGTH,
)
from utils import save_user_data
from assets import Files
from cache import text, rotated, white_flash
from effects import Effects
from entities import Spider, WebProjectile
from ui import VolumeSlider, Button, CodeBox
from network import Multiplayer
from interface import (
    draw_upgrade_menu, draw_artur_shop_menu, draw_pause_menu, draw_ingame_shop,
)


def build_road():
    """Один раз обчислює координати всіх плиток дороги вздовж шляху."""
    road_width = Files.road.get_width()
    step_distance = road_width / 1.1
    tiles = []
    for point_a, point_b in zip(ENEMY_PATH, ENEMY_PATH[1:]):
        distance = ((point_a[0] - point_b[0]) ** 2 + (point_a[1] - point_b[1]) ** 2) ** 0.5
        num_steps = max(1, int(distance / step_distance))
        for step in range(num_steps + 1):
            road_x = point_a[0] + (point_b[0] - point_a[0]) * (step / num_steps)
            road_y = point_a[1] + (point_b[1] - point_a[1]) * (step / num_steps)
            tiles.append((road_x - road_width // 2, road_y - road_width // 2))
    return tiles


def build_grass():
    """Один раз складає велику картинку трави розміром з екран плюс одна плитка."""
    ground = pygame.Surface((SCREEN_WIDTH + TILE_SIZE, SCREEN_HEIGHT + TILE_SIZE)).convert()
    for y in range(0, ground.get_height(), TILE_SIZE):
        for x in range(0, ground.get_width(), TILE_SIZE):
            ground.blit(Files.grass, (x, y))
    return ground


# ---------------- Основна гра ----------------
def multiplayer_game(nick, host=False, host_ip='', session=None):
    """Запускає одну ігрову сесію. Повертає керування в меню, коли гравець виходить або гру програно.

    session — уже готова (під'єднана) сесія. Меню передає її для режиму JOIN, бо саме підключення
    виконується там, у фоновому потоці, поки на екрані написано "Connecting...".
    """
    # Створюємо мультиплеєр-сесію (хост або клієнт), якщо меню не передало готову
    if session is None:
        session = Multiplayer(nick, host, host_ip)
    if not host and not session.running:
        return  # клієнту не вдалося підключитись — музику не вмикаємо

    # Запускаємо фонову музику з гучністю зі збереження (лише коли підключення вже є)
    try:
        pygame.mixer.music.set_volume(user_data.get("music_volume", 0.5))
        pygame.mixer.music.play(-1)
    except:
        pass

    my_index = session.my_index

    # ---- Елементи інтерфейсу ----
    music_slider = VolumeSlider(SCREEN_WIDTH // 2 - 20, SCREEN_HEIGHT // 2 - 220, 200, 20,
                                initial_vol=user_data.get("music_volume", 0.5),
                                label="Music", slider_type="music")
    sfx_slider = VolumeSlider(SCREEN_WIDTH // 2 - 20, SCREEN_HEIGHT // 2 - 170, 200, 20,
                              initial_vol=user_data.get("sfx_volume", 0.5),
                              label="SFX", slider_type="sfx")

    menu_button = Button(20, 20, 100, 40, "MENU", FONT_MEDIUM, color=(50, 50, 200), bg=(0, 0, 100))

    # Кнопки меню паузи розташовані відносно центру екрана
    center_x, center_y = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
    resume_button = Button(center_x - 100, center_y - 100, 200, 50, "RESUME", FONT_MEDIUM, color=GREEN, bg=(0, 50, 0))
    skins_button = Button(center_x - 100, center_y - 30, 200, 50, "SKINS", FONT_MEDIUM, color=GOLD_COLOR, bg=(50, 40, 0))
    exit_button = Button(center_x - 100, center_y + 40, 200, 50, "EXIT", FONT_MEDIUM, color=RED, bg=(50, 0, 0))
    back_button = Button(0, 0, 100, 50, "BACK", FONT_MEDIUM, color=GRAY, bg=(50, 50, 50))

    # Поле вводу чіт-коду та кнопка - у нижній частині меню паузи
    code_box = CodeBox(center_x - 180, center_y + 130, 360, 50, CHEAT_CODE_LENGTH)
    code_button = Button(center_x - 120, center_y + 190, 240, 45, "ENTER CODE", FONT_MEDIUM, color=ELECTRIC, bg=(0, 20, 50))
    message_id = 0          # номер останньої показаної відповіді на код
    message_timer = 0       # скільки кадрів ще показувати відповідь

    def send_code():
        """Відправляє код: хост перевіряє сам, клієнт просить хоста."""
        if code_box.text:
            if host:
                session.handle_action(my_index, 'cheat', item_type=code_box.text)
            else:
                session.client_send({'action': 'cheat', 'item_type': code_box.text})
            code_box.clear()

    # ---- Стан інтерфейсу ----
    selected_turret_pos = None      # позиція вежі, для якої відкрито меню покращення
    show_upgrade_menu = False
    show_artur_shop = False
    artur_buttons = []              # кнопки BUY магазину Артура (оновлюються при малюванні)

    paused = False
    in_skin_shop = False            # відкритий магазин скінів з меню паузи
    upgrade_button_rect = None
    # Активні кнопки предметів у меню вежі
    item_buttons = []

    # Ефекти, дорогу та траву готуємо один раз перед циклом
    effects = Effects()
    road_tiles = build_road()
    ground = build_grass()

    prev_wave = session.wave        # щоб помітити перехід на нову хвилю
    gem_reward_text = ""            # текст нагороди гемсами за хвилю
    gem_reward_timer = 0            # скільки кадрів ще показувати цей текст

    # Чекаємо (до 5 секунд), поки в хоста з'являться дані про цього гравця
    wait_counter = 0
    while wait_counter < 100 and session.running:
        with session.data_lock:
            if my_index in session.players_data:
                break
        pygame.time.wait(50)
        wait_counter += 1
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                session.close()
                pygame.quit()
                sys.exit()

    if not session.running:
        return

    # ================= ГОЛОВНИЙ ЦИКЛ ГРИ =================
    while session.running:
        clock.tick(FPS)

        # Зсув гравця за цей кадр
        move_dx, move_dy = 0, 0

        # ---------- 1. Обробка подій ----------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                session.close()
                pygame.quit()
                sys.exit()

            # Повзунки гучності працюють лише в меню паузи
            if paused and not in_skin_shop:
                music_slider.handle_event(event)
                sfx_slider.handle_event(event)
                code_box.handle_event(event)
                # Код відправляється клавішею Enter або кнопкою
                if event.type == pygame.KEYDOWN and code_box.active and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    send_code()
                if event.type == pygame.MOUSEBUTTONDOWN and code_button.clicked(event.pos):
                    send_code()

            if event.type == pygame.KEYDOWN:
                # ESC: закрити магазин -> закрити магазин Артура -> перемкнути паузу
                if event.key == pygame.K_ESCAPE:
                    if in_skin_shop:
                        in_skin_shop = False
                    elif show_artur_shop:
                        show_artur_shop = False
                    else:
                        paused = not paused
                        code_box.active = False
                        code_box.current_bg = (0, 0, 0, 0)
                        show_upgrade_menu = False

                if not paused and not in_skin_shop:
                    # E: взаємодія — магазин Артура або вежа поблизу
                    if event.key == pygame.K_e:
                        with session.data_lock:
                            my_player = session.players_data.get(my_index)
                        if my_player:
                            distance_to_shop = ((my_player['x'] - SHOP_POS[0]) ** 2 + (my_player['y'] - SHOP_POS[1]) ** 2) ** 0.5
                            if distance_to_shop < 150:
                                show_artur_shop = not show_artur_shop
                                show_upgrade_menu = False
                            else:
                                show_artur_shop = False
                                # Шукаємо найближче місце під вежу (ближче ніж 100 пікселів)
                                nearest_turret_pos, min_distance = None, 100
                                for turret_pos in TURRET_POSITIONS:
                                    turret_distance = ((my_player['x'] - turret_pos[0]) ** 2 + (my_player['y'] - turret_pos[1]) ** 2) ** 0.5
                                    if turret_distance < min_distance:
                                        min_distance = turret_distance
                                        nearest_turret_pos = turret_pos

                                if nearest_turret_pos:
                                    with session.data_lock:
                                        existing_turret = next((turret for turret in session.turrets if turret.x == nearest_turret_pos[0] and turret.y == nearest_turret_pos[1]), None)
                                    if existing_turret:
                                        # Вежа вже є — відкриваємо/закриваємо меню покращення
                                        selected_turret_pos = nearest_turret_pos
                                        show_upgrade_menu = not show_upgrade_menu
                                    else:
                                        # Вежі немає — будуємо (хост виконує сам, клієнт просить хоста)
                                        show_upgrade_menu = False
                                        if host:
                                            session.handle_action(my_index, 'build', nearest_turret_pos)
                                        else:
                                            session.client_send({'action': 'build', 'target_pos': nearest_turret_pos})
                                else:
                                    show_upgrade_menu = False

                    # Клавіші 1-4: поставити пастку з інвентарю під ногами гравця
                    if event.key == pygame.K_1:
                        with session.data_lock:
                            my_player = session.players_data.get(my_index)
                        if my_player and my_player['inventory'].get('spike', 0) > 0:
                            place_x, place_y = my_player['x'], my_player['y']
                            if host:
                                session.handle_action(my_index, 'place_trap', (place_x, place_y), 'spike')
                            else:
                                session.client_send({'action': 'place_trap', 'target_pos': (place_x, place_y), 'item_type': 'spike'})

                    if event.key == pygame.K_2:
                        with session.data_lock:
                            my_player = session.players_data.get(my_index)
                        if my_player and my_player['inventory'].get('wall', 0) > 0:
                            place_x, place_y = my_player['x'], my_player['y']
                            if host:
                                session.handle_action(my_index, 'place_trap', (place_x, place_y), 'wall')
                            else:
                                session.client_send({'action': 'place_trap', 'target_pos': (place_x, place_y), 'item_type': 'wall'})

                    if event.key == pygame.K_3:
                        with session.data_lock:
                            my_player = session.players_data.get(my_index)
                        if my_player and my_player['inventory'].get('mine', 0) > 0:
                            place_x, place_y = my_player['x'], my_player['y']
                            if host:
                                session.handle_action(my_index, 'place_trap', (place_x, place_y), 'mine')
                            else:
                                session.client_send({'action': 'place_trap', 'target_pos': (place_x, place_y), 'item_type': 'mine'})

                    if event.key == pygame.K_4:
                        with session.data_lock:
                            my_player = session.players_data.get(my_index)
                        if my_player and my_player['inventory'].get('ground_spike', 0) > 0:
                            place_x, place_y = my_player['x'], my_player['y']
                            if host:
                                session.handle_action(my_index, 'place_trap', (place_x, place_y), 'ground_spike')
                            else:
                                session.client_send({'action': 'place_trap', 'target_pos': (place_x, place_y), 'item_type': 'ground_spike'})

            if event.type == pygame.MOUSEBUTTONDOWN:
                if in_skin_shop:
                    # Магазин скінів: кнопка BACK і кнопки BUY/SELECT біля кожного скіна
                    if back_button.clicked(event.pos):
                        in_skin_shop = False
                    shop_panel_x, shop_panel_y = SCREEN_WIDTH // 2 - 400, SCREEN_HEIGHT // 2 - 300
                    y_offset = 120
                    for skin_key, skin_data in SKINS.items():
                        buy_button_rect = pygame.Rect(shop_panel_x + 50 + 700 - 150, shop_panel_y + y_offset + 25, 130, 50)
                        if buy_button_rect.collidepoint(event.pos):
                            if skin_key in user_data['owned_skins']:
                                # Скін уже куплено — просто вдягаємо
                                user_data['current_skin'] = skin_key
                                save_user_data(user_data)
                            elif user_data['gems'] >= skin_data['price']:
                                # Купуємо скін за гемси і вдягаємо
                                user_data['gems'] -= skin_data['price']
                                user_data['owned_skins'].append(skin_key)
                                user_data['current_skin'] = skin_key
                                save_user_data(user_data)
                        y_offset += 120

                elif paused:
                    # Меню паузи: продовжити / відкрити магазин скінів / вийти в головне меню
                    if resume_button.clicked(event.pos):
                        paused = False
                    elif skins_button.clicked(event.pos):
                        in_skin_shop = True
                    elif exit_button.clicked(event.pos):
                        session.close()
                        pygame.mixer.music.stop()
                        return

                elif show_artur_shop:
                    # Магазин Артура: клік по кнопці BUY купує предмет і закриває магазин
                    for shop_button in artur_buttons:
                        if shop_button['rect'].collidepoint(event.pos):
                            if host:
                                session.handle_action(my_index, 'buy_item', item_type=shop_button['key'])
                            else:
                                session.client_send({'action': 'buy_item', 'item_type': shop_button['key']})
                            show_artur_shop = False

                else:
                    # Звичайний стан гри: кнопка MENU та кнопка UPGRADE
                    if menu_button.clicked(event.pos):
                        paused = True
                        show_upgrade_menu = False
                        show_artur_shop = False
                    if show_upgrade_menu and upgrade_button_rect and upgrade_button_rect.collidepoint(event.pos):
                        if selected_turret_pos:
                            if host:
                                session.handle_action(my_index, 'upgrade', selected_turret_pos)
                            else:
                                session.client_send({'action': 'upgrade', 'target_pos': selected_turret_pos})
                    if show_upgrade_menu and selected_turret_pos:
                        # Клік по кнопці предмета: хост виконує сам, клієнт просить хоста
                        for item_button in item_buttons:
                            if item_button['rect'].collidepoint(event.pos):
                                if host:
                                    session.handle_action(my_index, 'use_item', selected_turret_pos, item_button['key'])
                                else:
                                    session.client_send({'action': 'use_item', 'target_pos': selected_turret_pos, 'item_type': item_button['key']})

        # ---------- 2. Рух гравця (WASD) ----------
        if not paused and not in_skin_shop:
            keys = pygame.key.get_pressed()
            if keys[pygame.K_w]:
                move_dy -= PLAYER_SPEED
            if keys[pygame.K_s]:
                move_dy += PLAYER_SPEED
            if keys[pygame.K_a]:
                move_dx -= PLAYER_SPEED
            if keys[pygame.K_d]:
                move_dx += PLAYER_SPEED

        # ---------- Перевірка завершення гри ----------
        with session.data_lock:
            if session.game_over:
                # Гру програно: нагорода 50 гемсів і вихід у меню
                user_data['gems'] += 50
                save_user_data(user_data)
                session.close()
                pygame.mixer.music.stop()
                return

            # Нова хвиля: на певних хвилях дається нагорода гемсами
            if session.wave > prev_wave:
                wave_reward = 0
                if prev_wave == 10:
                    wave_reward = 10
                elif prev_wave == 15:
                    wave_reward = 10
                elif prev_wave >= 20:
                    wave_reward = 10

                if wave_reward > 0:
                    user_data['gems'] += wave_reward
                    save_user_data(user_data)
                    gem_reward_text = f"Wave Complete! +{wave_reward} Gems"
                    gem_reward_timer = 180      # показуємо 3 секунди

                prev_wave = session.wave
                session.boss_spawned_this_wave = False

        if gem_reward_timer > 0:
            gem_reward_timer -= 1

        # ---------- 3. Логіка гри ----------
        if host:
            # Хост рухає свого гравця напряму і задає йому обраний скін
            with session.data_lock:
                own_player = session.players_data.get(my_index)
                if own_player:
                    own_player['x'] = max(-500, min(WORLD_W + 500, own_player['x'] + move_dx))
                    own_player['y'] = max(-500, min(WORLD_H + 500, own_player['y'] + move_dy))
                    own_player['skin'] = user_data.get('current_skin', 'default')

            now = pygame.time.get_ticks()

            with session.data_lock:
                # На хвилях 10 і 15 з'являється бос, а звичайних павуків стає в 4 рази менше
                is_boss_wave = (session.wave == 10 or session.wave == 15)
                max_spiders_this_wave = session.wave * 6

                if is_boss_wave:
                    max_spiders_this_wave = max(3, int(max_spiders_this_wave * 0.25))

                if is_boss_wave and not session.boss_spawned_this_wave:
                    boss_type = 'king' if session.wave == 10 else 'imperator'
                    boss = Spider(boss_type, session.wave)
                    session.spiders.append(boss)
                    session.boss_spawned_this_wave = True

                # Інтервал появи павуків зменшується з кожною хвилею (але не менше 400 мс)
                spawn_interval = SPIDER_SPAWN_INTERVAL - session.wave * 100
                if spawn_interval < 400:
                    spawn_interval = 400
                if is_boss_wave:
                    spawn_interval *= 1.5

                # Створюємо нового павука, якщо минув інтервал і ліміт хвилі ще не досягнуто
                if now - session.last_spawn_time > spawn_interval and session.spawned_this_wave < max_spiders_this_wave:
                    session.spiders.append(Spider('blue' if (session.wave >= 5 and random.random() < 0.3) else 'normal', session.wave))
                    session.spawned_this_wave += 1
                    session.last_spawn_time = now

                # Усіх павуків знищено — починаємо наступну хвилю
                if len(session.spiders) == 0 and session.spawned_this_wave >= max_spiders_this_wave:
                    if not (is_boss_wave and not session.boss_spawned_this_wave):
                        session.wave += 1
                        session.spawned_this_wave = 0
                        session.last_spawn_time = now

                # Вежі стріляють
                for turret in session.turrets:
                    turret.update(session.spiders)

                # Пастки спрацьовують; використані прибираємо (міну — після завершення анімації вибуху)
                for trap in session.traps[:]:
                    trap.update(session.spiders, session.wave)
                    if not trap.active and (trap.type != 'mine' or trap.explode_anim <= 0):
                        session.traps.remove(trap)

                # Павуки рухаються, боси атакують павутинням
                for spider in session.spiders[:]:
                    # Спершу горіння та сповільнення, потім рух
                    spider.update_effects()
                    spider.move(session.traps)
                    new_webs = spider.try_attack()
                    session.webs.extend(new_webs)

                    if spider.hp <= 0:
                        # Павук загинув: нагороду ділимо порівну між усіма гравцями
                        reward = 20
                        if spider.type == 'blue':
                            reward = 40
                        elif spider.type == 'king':
                            reward = 250
                        elif spider.type == 'imperator':
                            reward = 450

                        reward = reward // max(1, len(session.players_data))
                        for player_data in session.players_data.values():
                            player_data['money'] += reward
                        session.spiders.remove(spider)
                    elif ((spider.x - ENEMY_PATH[-1][0]) ** 2 + (spider.y - ENEMY_PATH[-1][1]) ** 2) ** 0.5 < 50:
                        # Павук дійшов до бази і завдає їй шкоди (бос — набагато більше)
                        base_damage = 150
                        if spider.type in ['king', 'imperator']:
                            base_damage = 1000
                        session.BASE_HP -= base_damage
                        session.spiders.remove(spider)

                # Павутиння боса летить; влучання в гравця зменшує HP бази
                web_damage = 30
                for web in session.webs[:]:
                    web_result = web.update(session.players_data, session.BASE_HP)
                    if isinstance(web_result, list) and len(web_result) > 0 and isinstance(web_result[0], WebProjectile):
                        session.webs.extend(web_result)
                    if 'HIT_PLAYER' in web_result:
                        for spider in session.spiders:
                            if spider.type == 'king':
                                web_damage = 30
                                break
                            elif spider.type == 'imperator':
                                web_damage = 35
                                break
                        session.BASE_HP -= web_damage

                    if not web.active:
                        session.webs.remove(web)

                # Якщо база зруйнована — гра закінчена
                if session.BASE_HP <= 0:
                    session.game_over = True

            # Розсилаємо оновлений стан усім клієнтам
            session.broadcast_all()
        else:
            # Клієнт рухає свою копію гравця локально (для плавності) ...
            with session.data_lock:
                own_player = session.players_data.get(my_index)
                if own_player:
                    own_player['x'] = max(-500, min(WORLD_W + 500, own_player['x'] + move_dx))
                    own_player['y'] = max(-500, min(WORLD_H + 500, own_player['y'] + move_dy))

            # ... і повідомляє хосту про свій зсув та скін
            session.client_send({
                'dx': move_dx,
                'dy': move_dy,
                'skin': user_data.get('current_skin', 'default')
            })

        # ---------- 4. МАЛЮВАННЯ ----------
        # Робимо копії спільних даних під замком, щоб малювати без блокування потоків
        with session.data_lock:
            current_player = session.players_data.get(my_index)
            if not current_player:
                # Дані ще не прийшли від хоста
                screen.fill(BLACK)
                wait_text = text(FONT_MEDIUM, "Connecting...", WHITE)
                screen.blit(wait_text, (SCREEN_WIDTH // 2 - wait_text.get_width() // 2, SCREEN_HEIGHT // 2))
                pygame.display.flip()
                continue

            players_copy = dict(session.players_data)
            turrets_copy = list(session.turrets)
            spiders_copy = list(session.spiders)
            traps_copy = list(session.traps)
            webs_copy = list(session.webs)
            codes_copy = list(session.cheat_codes)
            base_hp = session.BASE_HP
            wave = session.wave

        # Камера: лівий верхній кут видимої частини світу (гравець завжди в центрі екрана)
        camera_x, camera_y = int(current_player['x'] - SCREEN_WIDTH // 2), int(current_player['y'] - SCREEN_HEIGHT // 2)

        # Трава: один blit замість десятків плиток
        screen.blit(ground, (-(camera_x % TILE_SIZE), -(camera_y % TILE_SIZE)))

        # Дорога: координати вже пораховані, малюємо лише видимі плитки
        road_size = Files.road.get_width()
        visible = pygame.Rect(camera_x - road_size, camera_y - road_size, SCREEN_WIDTH + road_size, SCREEN_HEIGHT + road_size)
        screen.blits([(Files.road, (x - camera_x, y - camera_y)) for x, y in road_tiles if visible.collidepoint(x, y)], False)

        # Місце появи ворогів і база
        screen.blit(Files.spawn, (SPAWN_POS[0] - 60 - camera_x, SPAWN_POS[1] - 60 - camera_y))
        screen.blit(Files.base, (BASE_POS[0] - 60 - camera_x, BASE_POS[1] - 60 - camera_y))

        # Декорації
        screen.blit(Files.sg1, (700 - camera_x, -50 - camera_y))
        screen.blit(Files.sg0, (700 - camera_x, 2500 - camera_y))
        screen.blit(Files.sg2, (1500 - camera_x, -50 - camera_y))
        screen.blit(Files.sg0, (1500 - camera_x, 820 - camera_y))

        # Магазин Артура (підказка "E - SHOP", якщо гравець поруч)
        screen.blit(Files.artur_shop, (SHOP_POS[0] - 75 - camera_x, SHOP_POS[1] - 75 - camera_y))
        if ((current_player['x'] - SHOP_POS[0]) ** 2 + (current_player['y'] - SHOP_POS[1]) ** 2) ** 0.5 < 150:
            screen.blit(text(FONT_SMALL, "E - SHOP", GOLD_COLOR), (SHOP_POS[0] - camera_x - 40, SHOP_POS[1] - camera_y - 100))

        # Написи з чіт-кодами на землі (зникають після використання)
        for cheat in codes_copy:
            code_image = text(FONT_SMALL, cheat['code'], GOLD_COLOR)
            code_rect = code_image.get_rect(center=(cheat['x'] - camera_x, cheat['y'] - camera_y))
            pygame.draw.rect(screen, (20, 20, 30), code_rect.inflate(16, 10), border_radius=6)
            screen.blit(code_image, code_rect)

        # Пастки
        # Шукаємо зміни в стані гри й створюємо нові ефекти
        effects.update(turrets_copy, spiders_copy, traps_copy, base_hp)
        for trap in traps_copy:
            trap.draw(camera_x, camera_y, screen)

        # Порожні місця під вежі: хрестик (жовтий, якщо гравець поруч)
        for turret_pos in TURRET_POSITIONS:
            if not any(turret.x == turret_pos[0] and turret.y == turret_pos[1] for turret in turrets_copy):
                marker_x, marker_y = int(turret_pos[0] - camera_x), int(turret_pos[1] - camera_y)
                marker_color = YELLOW if ((current_player['x'] - turret_pos[0]) ** 2 + (current_player['y'] - turret_pos[1]) ** 2) ** 0.5 < 100 else (120, 120, 120)
                if marker_color == YELLOW and not paused and not show_artur_shop:
                    screen.blit(text(FONT_SMALL, "E", YELLOW), (marker_x + 25, marker_y - 40))
                pygame.draw.line(screen, marker_color, (marker_x - 20, marker_y - 20), (marker_x + 20, marker_y + 20), 6)
                pygame.draw.line(screen, marker_color, (marker_x + 20, marker_y - 20), (marker_x - 20, marker_y + 20), 6)

        # Вежі (запам'ятовуємо вибрану — для меню покращення)
        active_turret = None
        for turret in turrets_copy:
            is_selected = (show_upgrade_menu and selected_turret_pos == (turret.x, turret.y))
            if is_selected:
                active_turret = turret
            turret.draw(camera_x, camera_y, is_selected=is_selected)

        # Павутиння
        for web in webs_copy:
            web.draw(camera_x, camera_y, screen)

        # Павуки (боси без маленької смужки HP — у них велика внизу екрана)
        active_boss = None
        for spider in spiders_copy:
            if spider.type == 'king':
                spider_image = Files.king_spider
                active_boss = spider
            elif spider.type == 'imperator':
                spider_image = Files.imperator_spider
                active_boss = spider
            elif spider.type == 'blue':
                spider_image = Files.mega_spider
            else:
                spider_image = Files.spider

            # Картинку повертаємо за напрямком руху
            # Павуків далеко за межами екрана не малюємо
            if not (-150 < spider.x - camera_x < SCREEN_WIDTH + 150 and -150 < spider.y - camera_y < SCREEN_HEIGHT + 150):
                continue

            # Повернута картинка береться з кешу
            image = rotated(spider_image, round(spider.angle))
            image_rect = image.get_rect(center=(spider.x - camera_x, spider.y - camera_y))
            screen.blit(image, image_rect)
            # Білий спалах у момент влучання
            if spider.hit_time > 0:
                screen.blit(white_flash(image), image_rect)

            # Кільця станів: помаранчеве - горить, блакитне - сповільнений
            spider_center = (int(spider.x - camera_x), int(spider.y - camera_y))
            if spider.burn_time > 0:
                pygame.draw.circle(screen, TURRET_ITEMS['fire']['color'], spider_center, 38, 3)
            if spider.slow_time > 0:
                pygame.draw.circle(screen, TURRET_ITEMS['ice']['color'], spider_center, 44, 3)

            if spider.type not in ['king', 'imperator']:
                # Смужка здоров'я над павуком: чорна рамка, червоний фон і зелена частина
                bar_width = 60
                bar_height = 10
                spider_bar_x = (spider.x - camera_x) - bar_width // 2
                spider_bar_y = (spider.y - camera_y) - 50
                pygame.draw.rect(screen, BLACK, (spider_bar_x, spider_bar_y, bar_width, bar_height), border_radius=4)
                pygame.draw.rect(screen, RED, (spider_bar_x + 2, spider_bar_y + 2, bar_width - 4, bar_height - 4), border_radius=3)
                health_ratio = max(0, spider.hp) / spider.max_hp
                current_health_width = (bar_width - 4) * health_ratio
                if current_health_width > 0:
                    pygame.draw.rect(screen, GREEN, (spider_bar_x + 2, spider_bar_y + 2, int(current_health_width), bar_height - 4), border_radius=3)

        # Іскри та кільця поверх павуків, але під інтерфейсом
        effects.draw(screen, camera_x, camera_y)

        # Гравці (з нікнеймами інших гравців)
        for player_id, player_info in players_copy.items():
            skin_image = getattr(Files, player_info.get('skin', 'default'), Files.default)
            screen.blit(skin_image, (int(player_info['x'] - camera_x - 35), int(player_info['y'] - camera_y - 35)))

            if player_id != my_index:
                nickname_text = text(FONT_SMALL, player_info['nick'], WHITE)
                screen.blit(nickname_text, (int(player_info['x'] - camera_x - nickname_text.get_width() // 2), int(player_info['y'] - camera_y - 60)))

        # Червона рамка, коли база отримує шкоду
        effects.draw_hurt(screen)

        # UI: смужка HP бази (угорі по центру)
        hp_bar_x, hp_bar_y = SCREEN_WIDTH // 2 - 250, 25
        pygame.draw.rect(screen, (150, 0, 0), (hp_bar_x, hp_bar_y, 500, 40), border_radius=8)
        pygame.draw.rect(screen, (0, 200, 0), (hp_bar_x, hp_bar_y, int(500 * max(0, base_hp / 1500)), 40), border_radius=8)
        pygame.draw.rect(screen, BLACK, (hp_bar_x, hp_bar_y, 500, 40), 3, border_radius=8)
        base_hp_text = text(FONT_MEDIUM, f"{base_hp} / 1500", BLACK)
        screen.blit(base_hp_text, (hp_bar_x + 250 - base_hp_text.get_width() // 2, hp_bar_y + 20 - base_hp_text.get_height() // 2))

        # UI: смужка здоров'я боса (внизу екрана), якщо бос є на карті
        if active_boss:
            boss_bar_y = SCREEN_HEIGHT - 80
            boss_name = "Ptizeed - King of Spiders" if active_boss.type == 'king' else "Karakurt - Empress of Spiders"
            pygame.draw.rect(screen, (50, 0, 0), (hp_bar_x, boss_bar_y, 500, 40), border_radius=8)
            hp_percent = max(0, active_boss.hp / active_boss.max_hp)
            pygame.draw.rect(screen, BOSS_HP_COLOR, (hp_bar_x, boss_bar_y, int(500 * hp_percent), 40), border_radius=8)
            pygame.draw.rect(screen, WHITE, (hp_bar_x, boss_bar_y, 500, 40), 3, border_radius=8)
            boss_text = text(FONT_MEDIUM, f"{boss_name}: {int(active_boss.hp)}", WHITE)
            screen.blit(boss_text, (hp_bar_x + 250 - boss_text.get_width() // 2, boss_bar_y - 35))

        # UI: панель з грошима, хвилею та інвентарем (лівий нижній кут)
        stats_panel_rect = pygame.Rect(10, SCREEN_HEIGHT - 165, 350, 155)
        pygame.draw.rect(screen, (0, 0, 0, 180), stats_panel_rect, border_radius=12)
        pygame.draw.rect(screen, ELECTRIC, stats_panel_rect, 2, border_radius=12)
        screen.blit(text(FONT_MEDIUM, f"${current_player['money']}", GREEN), (25, SCREEN_HEIGHT - 155))
        screen.blit(text(FONT_MEDIUM, f"Wave: {wave}", YELLOW), (25, SCREEN_HEIGHT - 120))

        # Інвентар: предмет підсвічується жовтим, якщо його кількість більша за 0
        inventory = current_player.get('inventory', {})
        inventory_y = SCREEN_HEIGHT - 70
        screen.blit(text(FONT_INVENTORY, "Inventory:", GRAY), (190, inventory_y - 85))

        spike_count = inventory.get('spike', 0)
        screen.blit(text(FONT_INVENTORY, f"1: Spike - {spike_count}", YELLOW if spike_count > 0 else GRAY), (190, inventory_y - 55))

        wall_count = inventory.get('wall', 0)
        screen.blit(text(FONT_INVENTORY, f"2: Wall - {wall_count}", YELLOW if wall_count > 0 else GRAY), (190, inventory_y - 30))

        mine_count = inventory.get('mine', 0)
        screen.blit(text(FONT_INVENTORY, f"3: Mine - {mine_count}", YELLOW if mine_count > 0 else GRAY), (190, inventory_y - 5))

        ground_spike_count = inventory.get('ground_spike', 0)
        screen.blit(text(FONT_INVENTORY, f"4: G.Spike - {ground_spike_count}", YELLOW if ground_spike_count > 0 else GRAY), (190, inventory_y + 20))

        # Кількість предметів покращення в лівій нижній панелі
        for row, (key, item) in enumerate(TURRET_ITEMS.items()):
            count = inventory.get(key, 0)
            item_text = text(FONT_SMALL, f"{item['name']} - {count}", YELLOW if count > 0 else GRAY)
            screen.blit(item_text, (25, SCREEN_HEIGHT - 80 + row * 22))

        if not in_skin_shop:
            menu_button.draw(screen)

        # Напис про нагороду за хвилю (по центру екрана)
        if gem_reward_timer > 0:
            reward_surface = text(FONT_LARGE, gem_reward_text, (0, 255, 255))
            screen.blit(reward_surface, (SCREEN_WIDTH // 2 - reward_surface.get_width() // 2, SCREEN_HEIGHT // 2 - 100))

        # Панелі: покращення вежі та магазин Артура
        if show_upgrade_menu and active_turret and not paused:
            upgrade_button_rect, item_buttons = draw_upgrade_menu(screen, active_turret, current_player['money'], current_player.get('inventory', {}))

        if show_artur_shop and not paused:
            artur_buttons = draw_artur_shop_menu(screen, current_player['money'], current_player.get('inventory', {}))

        # Магазин скінів або меню паузи малюються поверх усього
        if in_skin_shop:
            draw_ingame_shop(screen, back_button)
        elif paused:
            draw_pause_menu(screen, resume_button, skins_button, exit_button, music_slider, sfx_slider)
            label = text(FONT_SMALL, "CHEAT CODE:", GRAY)
            screen.blit(label, label.get_rect(center=(center_x, center_y + 115)))
            code_box.draw(screen)
            code_button.draw(screen)

        # Нова відповідь на код - показуємо її 3 секунди
        if current_player.get('cheat_message_id', 0) != message_id:
            message_id = current_player['cheat_message_id']
            message_timer = 180
        if message_timer > 0:
            message_timer -= 1
            message_image = text(FONT_MEDIUM, current_player['cheat_message'], YELLOW)
            screen.blit(message_image, message_image.get_rect(center=(center_x, center_y + 258)))

        pygame.display.flip()