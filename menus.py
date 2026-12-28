"""Меню поза грою: магазин скінів і головне меню (HOST / JOIN / SHOP / EXIT)."""
import sys
import threading

import pygame

from settings import (
    screen, SCREEN_WIDTH, SCREEN_HEIGHT, SKINS, user_data, FONT_MEDIUM, FONT_LARGE,
    WHITE, BLACK, GREEN, ELECTRIC, GOLD_COLOR, FONT_SMALL,
)
from utils import save_user_data
from assets import Files
from cache import scaled
from ui import Button, InputBox
from network import Multiplayer
from game import multiplayer_game


def shop_menu():
    """Магазин скінів у головному меню. Виходить у головне меню по кнопці BACK."""
    global user_data
    pygame.mixer.music.stop()

    back_button = Button(20, 20, 150, 60, "BACK", FONT_MEDIUM)
    # Картки скінів розкладаємо сіткою по 3 в ряд
    skin_buttons = []
    skin_keys = list(SKINS.keys())
    # i % 3 - номер стовпчика, i // 3 - номер рядка
    for i, skin_id in enumerate(skin_keys):
        button_x, button_y = SCREEN_WIDTH // 2 - 300 + (i % 3) * 220, 200 + (i // 3) * 250
        skin_buttons.append({'key': skin_id, 'rect': pygame.Rect(button_x, button_y, 200, 230), 'data': SKINS[skin_id]})

    while True:
        screen.fill((30, 30, 30))
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if back_button.clicked(mouse_pos):
                    return
                for skin_button in skin_buttons:
                    if skin_button['rect'].collidepoint(mouse_pos):
                        skin_key, skin_price = skin_button['key'], skin_button['data']['price']
                        if skin_key in user_data['owned_skins']:
                            # Скін уже куплено — вдягаємо
                            user_data['current_skin'] = skin_key
                            save_user_data(user_data)
                        elif user_data['gems'] >= skin_price:
                            # Купуємо за гемси і вдягаємо
                            user_data['gems'] -= skin_price
                            user_data['owned_skins'].append(skin_key)
                            user_data['current_skin'] = skin_key
                            save_user_data(user_data)

        back_button.draw(screen)

        # Шапка: кнопка BACK, кількість валюти та заголовок стоять на одній горизонталі —
        # лінії, що проходить через центр кнопки BACK. Валюта — посередині між BACK і заголовком.
        gems_text = FONT_MEDIUM.render(f"G: {user_data['gems']}", True, GOLD_COLOR)
        title_text = FONT_LARGE.render("SKIN SHOP", True, WHITE)
        header_center_y = back_button.rect.centery
        title_x = SCREEN_WIDTH // 2 - title_text.get_width() // 2
        # Якщо великий напис не влазить у проміжок між BACK і заголовком — беремо менший шрифт
        if gems_text.get_width() > title_x - back_button.rect.right - 40:
            gems_text = FONT_MEDIUM.render(f"G: {user_data['gems']}", True, GOLD_COLOR)
        gems_x = (back_button.rect.right + title_x) // 2 - gems_text.get_width() // 2
        gems_x = max(gems_x, back_button.rect.right + 20)   # на вузьких екранах не наїжджаємо на кнопку
        screen.blit(title_text, (title_x, header_center_y - title_text.get_height() // 2))
        screen.blit(gems_text, (gems_x, header_center_y - gems_text.get_height() // 2))

        for skin_button in skin_buttons:
            rect, skin_key, skin_info = skin_button['rect'], skin_button['key'], skin_button['data']
            # Колір картки: зелений — вдягнений, світліший — при наведенні курсора
            card_color = (0, 100, 0) if skin_key == user_data['current_skin'] else (
                (80, 80, 80) if rect.collidepoint(mouse_pos) else (60, 60, 60))
            pygame.draw.rect(screen, card_color, rect, border_radius=15)
            pygame.draw.rect(screen, WHITE, rect, 2, border_radius=15)

            image = getattr(Files, skin_key, None)
            if image:
                screen.blit(scaled(image, 100, 100), (rect.centerx - 50, rect.y + 20))

            name_text = FONT_MEDIUM.render(skin_info['name'], True, WHITE)
            screen.blit(name_text, (rect.centerx - name_text.get_width() // 2, rect.y + 130))

            # Статус скіна: EQUIPPED (вдягнений) / OWNED (куплений) / ціна
            status_text = "EQUIPPED" if skin_key == user_data['current_skin'] else (
                "OWNED" if skin_key in user_data['owned_skins'] else f"{skin_info['price']} G")
            status_color = GREEN if skin_key == user_data['current_skin'] else (
                ELECTRIC if skin_key in user_data['owned_skins'] else GOLD_COLOR)
            status_surface = FONT_MEDIUM.render(status_text, True, status_color)
            screen.blit(status_surface, (rect.centerx - status_surface.get_width() // 2, rect.y + 170))
        pygame.display.flip()


def connect_to_host(nick, host_ip, result):
    """Спроба під'єднатися до хоста. Працює в окремому потоці, щоб меню не зависало.

    Результат записується в словник result:
      result['session'] — готова сесія, якщо гравець реально під'єднався, або None, якщо ні;
      result['done']    — стає True, коли спроба завершилась (успішно чи ні).
    "Реально під'єднався" = з'єднання встановлено І хост уже надіслав дані про нашого гравця.
    """
    try:
        session = Multiplayer(nick, False, host_ip)
        if session.running:
            # З'єднання є — чекаємо (до 5 секунд), поки хост пришле дані про нашого гравця
            for _ in range(100):
                with session.data_lock:
                    if session.my_index in session.players_data:
                        break
                if not session.running:
                    break
                pygame.time.wait(50)
        with session.data_lock:
            joined = session.running and session.my_index in session.players_data
        if joined:
            result['session'] = session
        else:
            session.close()
            result['session'] = None
    except Exception as error:
        print(f"Join error: {error}")
        result['session'] = None
    finally:
        result['done'] = True


def main_menu():
    """Головне меню: ввід нікнейма та IP, кнопки HOST / JOIN / SHOP / EXIT."""
    pygame.mixer.music.stop()

    center_y = SCREEN_HEIGHT // 2
    buttons = [
        Button(SCREEN_WIDTH // 2 - 150, center_y - 140, 300, 100, "HOST", FONT_LARGE, infl=8),
        Button(SCREEN_WIDTH // 2 - 150, center_y + 20, 300, 100, "JOIN", FONT_LARGE, infl=8),
        Button(SCREEN_WIDTH // 2 - 150, center_y + 260, 300, 100, "EXIT", FONT_LARGE, infl=8),
        Button(SCREEN_WIDTH // 2 - 150, center_y + 140, 300, 100, "SHOP", FONT_LARGE, infl=8),
    ]
    nickname_box = InputBox(SCREEN_WIDTH // 2 - 150, center_y - 200, 300, 50, "Fog")
    # Поле IP стоїть впритул над кнопкою JOIN (її верх — center_y + 20) і виглядає як її продовження
    ip_box = InputBox(SCREEN_WIDTH // 2 - 150, center_y - 30, 300, 50, "127.0.0.1", attached_to_button=True)

    # None — підключення зараз немає; інакше словник зі станом спроби підключення (див. connect_to_host)
    connect_result = None

    while True:
        screen.blit(Files.background, (0, 0))
        # Логотип по центру, його нижній край - над полем нікнейма
        screen.blit(Files.logo, Files.logo.get_rect(midbottom=(SCREEN_WIDTH // 2, center_y - 215)))
        # Підпис автора в правому нижньому куті: спочатку обчислюємо його розмір
        version_rect = FONT_SMALL.size("By noname | beta1.0")
        version_pos = (SCREEN_WIDTH - version_rect[0] - 15, SCREEN_HEIGHT - version_rect[1] - 10)
        # Чорна тінь зі зсувом 2 px, а поверх неї білий текст
        screen.blit(FONT_SMALL.render("By noname | beta1.0", True, BLACK), (version_pos[0] + 2, version_pos[1] + 2))
        screen.blit(FONT_SMALL.render("By noname | beta1.0", True, WHITE), version_pos)
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            nickname_box.handle_event(event)
            ip_box.handle_event(event)
            if event.type == pygame.MOUSEBUTTONDOWN:
                # Поки триває підключення, кнопки HOST / JOIN / SHOP не реагують (EXIT працює завжди)
                if connect_result is None and buttons[0].clicked(mouse_pos):
                    multiplayer_game(nickname_box.text, True)                   # HOST
                if connect_result is None and buttons[1].clicked(mouse_pos):
                    # JOIN: підключаємось у фоновому потоці, а меню показує "Connecting..."
                    connect_result = {'session': None, 'done': False}
                    threading.Thread(target=connect_to_host,
                                     args=(nickname_box.text, ip_box.text, connect_result),
                                     daemon=True).start()
                if buttons[2].clicked(mouse_pos):
                    pygame.quit()
                    sys.exit()                                                  # EXIT
                if connect_result is None and buttons[3].clicked(mouse_pos):
                    shop_menu()                                                 # SHOP

        # Підключення завершилось: якщо вдало — заходимо в гру, якщо ні — просто лишаємось в меню
        if connect_result is not None and connect_result['done']:
            joined_session = connect_result['session']
            connect_result = None
            if joined_session:
                multiplayer_game(nickname_box.text, False, ip_box.text, joined_session)

        nickname_box.draw(screen)
        ip_box.draw(screen)
        for button in buttons:
            button.draw(screen)

        # Сповіщення над кнопками (над полем нікнейма), доки триває підключення
        if connect_result is not None:
            message = FONT_MEDIUM.render("Connecting...", True, WHITE)
            # "Connecting..." виводимо праворуч від кнопки JOIN, щоб не накласти на логотип
            message_pos = (SCREEN_WIDTH // 2 + 170, center_y + 70 - message.get_height() // 2)
            screen.blit(FONT_MEDIUM.render("Connecting...", True, BLACK), (message_pos[0] + 2, message_pos[1] + 2))
            screen.blit(message, message_pos)
        pygame.display.flip()
