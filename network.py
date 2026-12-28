"""Мультиплеєр: клас Multiplayer.

Схема роботи:
  - хост (host=True) запускає сервер, приймає до MAX_PLAYERS - 1 клієнтів,
    веде всю ігрову логіку і розсилає стан гри всім клієнтам;
  - клієнт підключається до хоста, надсилає свої рухи/дії та отримує готовий стан гри.
Дані передаються через pickle поверх TCP-сокетів.
"""
import io
import pickle
import socket
import threading

from settings import (
    user_data, ENEMY_PATH, START_MONEY, HOST_PORT, MAX_PLAYERS, WORLD_W, WORLD_H,
    TURRET_POSITIONS, TURRET_COST, MAX_TURRET_LEVEL, SHOP_POS, TURRET_ITEMS,
)
from entities import Turret, Trap
from cheats import generate_codes, redeem


# ----------------------------------------------------------------
# КЛАС Multiplayer
# ----------------------------------------------------------------
class Multiplayer:
    def __init__(self, nick, host=False, host_ip=''):
        self.nick, self.host = nick, host
        # Спільний стан гри
        self.players_data = {}      # {індекс гравця: словник з x, y, money, nick, skin, inventory}
        self.turrets = []
        self.spiders = []
        self.traps = []
        self.webs = []
        # Коди створює лише хост; клієнти отримують їх разом зі станом гри
        self.cheat_codes = generate_codes() if host else []
        self.wave, self.spawned_this_wave, self.last_spawn_time = 1, 0, 0
        self.BASE_HP, self.game_over = 1500, False
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.running = True
        my_skin = user_data.get('current_skin', 'default')

        self.boss_spawned_this_wave = False
        self.data_lock = threading.RLock()   # RLock — дозволяє повторний захват тим самим потоком
        self._send_lock = threading.Lock()   # захищає відправку даних клієнтом від одночасного запису

        self.my_index = 0   # індекс цього гравця (у хоста завжди 0)

        if host:
            # ---- Режим хоста: відкриваємо порт і чекаємо клієнтів в окремому потоці ----
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind(('', HOST_PORT))
            self.sock.listen(MAX_PLAYERS)
            self.clients = []
            self.my_index = 0
            with self.data_lock:
                self.players_data[0] = {
                    'x': ENEMY_PATH[0][0], 'y': ENEMY_PATH[0][1],
                    'money': START_MONEY, 'nick': nick,
                    'skin': my_skin,
                    'inventory': {'spike': 0, 'wall': 0, 'mine': 0, 'ground_spike': 0, 'turbo': 0, 'fire': 0, 'ice': 0}
                }
            threading.Thread(target=self.accept_clients, daemon=True).start()
        else:
            # ---- Режим клієнта: підключаємось до хоста і представляємось ----
            try:
                # Таймаут діє і на саме підключення, щоб невдала спроба не зависала надовго
                self.sock.settimeout(5.0)
                self.sock.connect((host_ip, HOST_PORT))
                # TCP_NODELAY: дії клієнта відправляються без затримки
                self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self.sock.send(pickle.dumps({'nick': nick, 'skin': my_skin}))
                try:
                    # Хост відповідає нашим індексом гравця
                    init_data = pickle.loads(self.sock.recv(1024))
                    self.my_index = init_data.get('your_index', 1)
                    print(f"Client assigned index: {self.my_index}")
                except Exception as error:
                    print(f"Could not get index from server: {error}")
                    self.my_index = 1
                self.sock.settimeout(0.05)
                threading.Thread(target=self.receive_data, daemon=True).start()
            except Exception as error:
                print(f"Connection error: {error}")
                self.running = False

    def close(self):
        """Зупиняє мультиплеєр і закриває сокет."""
        self.running = False
        try:
            self.sock.close()
        except:
            pass

    def accept_clients(self):
        """(Хост) Приймає нових клієнтів, поки не набереться MAX_PLAYERS. Працює в окремому потоці."""
        next_player_index = 1
        while len(self.clients) < MAX_PLAYERS - 1 and self.running:
            try:
                self.sock.settimeout(1.0)
                try:
                    connection, address = self.sock.accept()
                    print(f"Client connected from {address}")
                except socket.timeout:
                    continue

                # TCP_NODELAY: пакети відправляються одразу, менша затримка
                connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self.clients.append(connection)
                try:
                    # Клієнт одразу надсилає нікнейм і скін
                    client_info = pickle.loads(connection.recv(1024))
                    with self.data_lock:
                        self.players_data[next_player_index] = {
                            'x': ENEMY_PATH[0][0], 'y': ENEMY_PATH[0][1],
                            'money': START_MONEY,
                            'nick': client_info['nick'],
                            'skin': client_info.get('skin', 'default'),
                            'inventory': {'spike': 0, 'wall': 0, 'mine': 0, 'ground_spike': 0, 'turbo': 0, 'fire': 0, 'ice': 0}
                        }
                    # Повідомляємо клієнту його індекс і запускаємо потік обробки його повідомлень
                    connection.sendall(pickle.dumps({'your_index': next_player_index}))
                    threading.Thread(target=self.handle_client, args=(connection, next_player_index), daemon=True).start()
                    next_player_index += 1
                except Exception as error:
                    print(f"Error receiving client data: {error}")
                    if connection in self.clients:
                        self.clients.remove(connection)
                    connection.close()
            except Exception as error:
                if self.running:
                    print(f"Accept error: {error}")

    def handle_client(self, connection, player_index):
        """(Хост) Приймає повідомлення від одного клієнта: рух та дії. Працює в окремому потоці."""
        connection.settimeout(0.05)
        buffer = b''    # накопичувач байтів (повідомлення можуть приходити частинами)
        while self.running:
            try:
                try:
                    chunk = connection.recv(4096)
                    if not chunk:
                        break
                    buffer += chunk
                except socket.timeout:
                    pass
                except (EOFError, ConnectionResetError):
                    break
                except Exception as error:
                    print(f"Client {player_index} receive error: {error}")
                    break

                # Розбираємо буфер: у ньому може бути кілька повідомлень підряд
                while buffer:
                    try:
                        stream = io.BytesIO(buffer)
                        message = pickle.load(stream)
                        consumed = stream.tell()
                        buffer = buffer[consumed:]

                        with self.data_lock:
                            if player_index not in self.players_data:
                                break

                            # Рух: зсув гравця в межах світу
                            player = self.players_data[player_index]
                            player['x'] = max(0, min(WORLD_W, player['x'] + message.get('dx', 0)))
                            player['y'] = max(0, min(WORLD_H, player['y'] + message.get('dy', 0)))

                            if 'skin' in message:
                                player['skin'] = message['skin']

                            # Дія (будівництво, покупка тощо), якщо клієнт її надіслав
                            action = message.get('action')
                            target_pos = message.get('target_pos')
                            item_type = message.get('item_type')

                            if action:
                                self.handle_action(player_index, action, target_pos, item_type)
                    except (pickle.UnpicklingError, EOFError):
                        break  # Чекаємо решту даних у наступному кадрі
                    except Exception as error:
                        print(f"Client {player_index} parse error: {error}")
                        buffer = b''
                        break

            except Exception as error:
                print(f"Client {player_index} handler error: {error}")
                break

        # Клієнт відключився: прибираємо його з гри
        with self.data_lock:
            if player_index in self.players_data:
                del self.players_data[player_index]
        if connection in self.clients:
            self.clients.remove(connection)
        try:
            connection.close()
        except:
            pass
        print(f"Client {player_index} disconnected")

    def handle_action(self, player_index, action_type, pos=None, item_type=None):
        """(Хост) Виконує дію гравця: 'build'/'upgrade' (вежа), 'buy_item' (покупка), 'place_trap' (пастка)."""
        with self.data_lock:
            if player_index not in self.players_data:
                return

            player = self.players_data[player_index]

            # Введений гравцем чіт-код (сам код передається в item_type)
            if action_type == 'cheat':
                redeem(self.cheat_codes, player, item_type)

            elif action_type in ['build', 'upgrade']:
                # Гравець має стояти ближче ніж 150 пікселів до місця вежі
                candidates = [pos] if pos else TURRET_POSITIONS
                for candidate_pos in candidates:
                    if ((player['x'] - candidate_pos[0]) ** 2 + (player['y'] - candidate_pos[1]) ** 2) ** 0.5 < 150:
                        found_turret = next((turret for turret in self.turrets if turret.x == candidate_pos[0] and turret.y == candidate_pos[1]), None)
                        if action_type == 'build' and not found_turret and player['money'] >= TURRET_COST:
                            player['money'] -= TURRET_COST
                            self.turrets.append(Turret(candidate_pos, player_index))
                            return
                        elif action_type == 'upgrade' and found_turret and found_turret.level < MAX_TURRET_LEVEL:
                            cost = found_turret.get_upgrade_cost()
                            if player['money'] >= cost:
                                player['money'] -= cost
                                found_turret.level += 1
                                return

            elif action_type == 'buy_item' and item_type:
                # Купувати можна лише біля магазину Артура; в інвентарі максимум 10 штук кожного предмета
                if ((player['x'] - SHOP_POS[0]) ** 2 + (player['y'] - SHOP_POS[1]) ** 2) ** 0.5 < 200:
                    costs = {'mine': 700, 'wall': 450, 'spike': 250, 'ground_spike': 370}
                    # Додаємо ціни предметів покращення з settings
                    costs.update({key: item['price'] for key, item in TURRET_ITEMS.items()})
                    if player['inventory'][item_type] < 10 and player['money'] >= costs.get(item_type, 99999):
                        player['money'] -= costs[item_type]
                        player['inventory'][item_type] += 1

            elif action_type == 'use_item' and pos and item_type in TURRET_ITEMS:
                # Застосування предмета на вежу (кнопка в меню прокачки)
                # Гравець має бути поруч із вежею
                if ((player['x'] - pos[0]) ** 2 + (player['y'] - pos[1]) ** 2) ** 0.5 < 150:
                    turret = next((t for t in self.turrets if t.x == pos[0] and t.y == pos[1]), None)
                    # Вежа існує, предмет є в інвентарі і ще не стоїть на цій вежі
                    if turret and player['inventory'].get(item_type, 0) > 0 and item_type not in turret.boosts:
                        # Покращення лишається на вежі, а предмет зникає з інвентарю
                        turret.boosts.append(item_type)
                        player['inventory'][item_type] -= 1

            elif action_type == 'place_trap' and pos and item_type:
                if player['inventory'].get(item_type, 0) > 0:
                    # Пастку можна ставити лише на дорогу: шукаємо найближчу точку кожного відрізка шляху
                    valid_pos = False
                    for i in range(len(ENEMY_PATH) - 1):
                        point_a, point_b = ENEMY_PATH[i], ENEMY_PATH[i + 1]
                        segment_length_sq = (point_a[0] - point_b[0]) ** 2 + (point_a[1] - point_b[1]) ** 2
                        if segment_length_sq == 0:
                            continue
                        # Проєкція точки pos на відрізок (параметр від 0 до 1)
                        projection_t = max(0, min(1, ((pos[0] - point_a[0]) * (point_b[0] - point_a[0]) + (pos[1] - point_a[1]) * (point_b[1] - point_a[1])) / segment_length_sq))
                        projection = (point_a[0] + projection_t * (point_b[0] - point_a[0]), point_a[1] + projection_t * (point_b[1] - point_a[1]))
                        distance = ((pos[0] - projection[0]) ** 2 + (pos[1] - projection[1]) ** 2) ** 0.5
                        if distance < 60:
                            valid_pos = True
                            break

                    if valid_pos:
                        self.traps.append(Trap(pos[0], pos[1], item_type, player_index))
                        player['inventory'][item_type] -= 1

    def broadcast_all(self):
        """(Хост) Пакує весь стан гри і надсилає кожному клієнту."""
        with self.data_lock:
            try:
                state = pickle.dumps({
                    'players': self.players_data,
                    'turrets': self.turrets,
                    'spiders': self.spiders,
                    'traps': self.traps,
                    'webs': self.webs,
                    'cheat_codes': self.cheat_codes,
                    'BASE_HP': self.BASE_HP,
                    'wave': self.wave,
                    'game_over': self.game_over
                }, protocol=pickle.HIGHEST_PROTOCOL)
            except Exception as error:
                print(f"Pickle error: {error}")
                return

        for client_socket in list(self.clients):
            try:
                client_socket.sendall(state)
            except Exception as error:
                print(f"Broadcast error: {error}")

    def receive_data(self):
        """(Клієнт) Постійно приймає стан гри від хоста. Працює в окремому потоці."""
        buffer = b''
        self.sock.settimeout(0.05)
        while self.running:
            try:
                chunk = self.sock.recv(65536)
                if not chunk:
                    print("Connection closed by server")
                    break

                buffer += chunk

                # У буфері може бути кілька повних пакетів або лише частина одного
                while buffer:
                    try:
                        stream = io.BytesIO(buffer)
                        state = pickle.load(stream)
                        consumed = stream.tell()
                        buffer = buffer[consumed:]

                        # Замінюємо локальний стан тим, що прийшов від хоста
                        with self.data_lock:
                            self.players_data = state['players']
                            self.turrets = state['turrets']
                            self.spiders = state['spiders']
                            self.traps = state.get('traps', [])
                            self.cheat_codes = state.get('cheat_codes', [])
                            self.webs = state.get('webs', [])
                            self.BASE_HP = state['BASE_HP']
                            self.wave = state['wave']
                            self.game_over = state['game_over']
                    except (pickle.UnpicklingError, EOFError):
                        break  # Чекаємо решту пакета
                    except Exception as error:
                        print(f"Receive parse error: {error}")
                        buffer = b''
                        break

            except socket.timeout:
                continue
            except Exception as error:
                if self.running:
                    print(f"Receive error: {error}")
                break

        self.running = False

    def client_send(self, data_dict):
        """(Клієнт) Надсилає хосту словник з рухом/дією."""
        try:
            raw_data = pickle.dumps(data_dict)
            with self._send_lock:
                self.sock.sendall(raw_data)
        except Exception as error:
            print(f"Send error: {error}")