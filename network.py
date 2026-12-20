import io
import pickle
import socket
import threading

from settings import (
    user_data, PATH, START_MONEY, HOST_PORT, MAX_PLAYERS, WORLD_W, WORLD_H,
    TURRET_POSITIONS, TURRET_COST, MAX_TURRET_LEVEL, SHOP_POS,
)
from entities import Turret, Trap


# ----------------------------------------------------------------
# КЛАС Multiplayer
# ----------------------------------------------------------------
class Multiplayer:
    def __init__(self, nick, host=False, host_ip=''):
        self.nick, self.host = nick, host
        self.players_data = {}
        self.turrets = []
        self.spiders = []
        self.traps = []
        self.webs = []
        self.wave, self.spawned_this_wave, self.last_spawn_time = 1, 0, 0
        self.BASE_HP, self.game_over = 1500, False
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.running = True
        my_skin = user_data.get('current_skin', 'default')

        self.boss_spawned_this_wave = False
        self.data_lock = threading.RLock()   # RLock — дозволяє повторний захват тим самим потоком
        self._send_lock = threading.Lock()

        self.my_index = 0

        if host:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind(('', HOST_PORT))
            self.sock.listen(MAX_PLAYERS)
            self.clients = []
            self.my_index = 0
            with self.data_lock:
                self.players_data[0] = {
                    'x': PATH[0][0], 'y': PATH[0][1],
                    'money': START_MONEY, 'nick': nick,
                    'skin': my_skin,
                    'inventory': {'spike': 0, 'wall': 0, 'mine': 0, 'ground_spike': 0}
                }
            threading.Thread(target=self.accept_clients, daemon=True).start()
        else:
            try:
                self.sock.connect((host_ip, HOST_PORT))
                self.sock.settimeout(5.0)
                self.sock.send(pickle.dumps({'nick': nick, 'skin': my_skin}))
                try:
                    init_data = pickle.loads(self.sock.recv(1024))
                    self.my_index = init_data.get('your_index', 1)
                    print(f"Client assigned index: {self.my_index}")
                except Exception as e:
                    print(f"Could not get index from server: {e}")
                    self.my_index = 1
                self.sock.settimeout(0.05)
                threading.Thread(target=self.receive_data, daemon=True).start()
            except Exception as e:
                print(f"Connection error: {e}")
                self.running = False

    def close(self):
        self.running = False
        try:
            self.sock.close()
        except:
            pass

    def accept_clients(self):
        idx = 1
        while len(self.clients) < MAX_PLAYERS - 1 and self.running:
            try:
                self.sock.settimeout(1.0)
                try:
                    conn, addr = self.sock.accept()
                    print(f"Client connected from {addr}")
                except socket.timeout:
                    continue

                self.clients.append(conn)
                try:
                    ci = pickle.loads(conn.recv(1024))
                    with self.data_lock:
                        self.players_data[idx] = {
                            'x': PATH[0][0], 'y': PATH[0][1],
                            'money': START_MONEY,
                            'nick': ci['nick'],
                            'skin': ci.get('skin', 'default'),
                            'inventory': {'spike': 0, 'wall': 0, 'mine': 0, 'ground_spike': 0}
                        }
                    conn.sendall(pickle.dumps({'your_index': idx}))
                    threading.Thread(target=self.handle_client, args=(conn, idx), daemon=True).start()
                    idx += 1
                except Exception as e:
                    print(f"Error receiving client data: {e}")
                    if conn in self.clients:
                        self.clients.remove(conn)
                    conn.close()
            except Exception as e:
                if self.running:
                    print(f"Accept error: {e}")

    def handle_client(self, conn, idx):
        conn.settimeout(0.05)
        buffer = b''
        while self.running:
            try:
                try:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    buffer += chunk
                except socket.timeout:
                    pass
                except (EOFError, ConnectionResetError):
                    break
                except Exception as e:
                    print(f"Client {idx} receive error: {e}")
                    break

                while buffer:
                    try:
                        f = io.BytesIO(buffer)
                        data = pickle.load(f)
                        consumed = f.tell()
                        buffer = buffer[consumed:]

                        with self.data_lock:
                            if idx not in self.players_data:
                                break

                            p = self.players_data[idx]
                            p['x'] = max(0, min(WORLD_W, p['x'] + data.get('dx', 0)))
                            p['y'] = max(0, min(WORLD_H, p['y'] + data.get('dy', 0)))

                            if 'skin' in data:
                                p['skin'] = data['skin']

                            act = data.get('action')
                            target = data.get('target_pos')
                            item_type = data.get('item_type')

                            if act:
                                self.handle_action(idx, act, target, item_type)
                    except (pickle.UnpicklingError, EOFError):
                        break  # Чекаємо решту даних у наступному кадрі
                    except Exception as e:
                        print(f"Client {idx} parse error: {e}")
                        buffer = b''
                        break

                self.broadcast_all()

            except Exception as e:
                print(f"Client {idx} handler error: {e}")
                break

        with self.data_lock:
            if idx in self.players_data:
                del self.players_data[idx]
        if conn in self.clients:
            self.clients.remove(conn)
        try:
            conn.close()
        except:
            pass
        print(f"Client {idx} disconnected")

    def handle_action(self, idx, action_type, pos=None, item_type=None):
        with self.data_lock:
            if idx not in self.players_data:
                return

            p = self.players_data[idx]

            if action_type in ['build', 'upgrade']:
                candidates = [pos] if pos else TURRET_POSITIONS
                for cp in candidates:
                    if ((p['x'] - cp[0]) ** 2 + (p['y'] - cp[1]) ** 2) ** 0.5 < 150:
                        ft = next((t for t in self.turrets if t.x == cp[0] and t.y == cp[1]), None)
                        if action_type == 'build' and not ft and p['money'] >= TURRET_COST:
                            p['money'] -= TURRET_COST
                            self.turrets.append(Turret(cp, idx))
                            return
                        elif action_type == 'upgrade' and ft and ft.level < MAX_TURRET_LEVEL:
                            cost = ft.get_upgrade_cost()
                            if p['money'] >= cost:
                                p['money'] -= cost
                                ft.level += 1
                                return

            elif action_type == 'buy_item' and item_type:
                if ((p['x'] - SHOP_POS[0]) ** 2 + (p['y'] - SHOP_POS[1]) ** 2) ** 0.5 < 200:
                    costs = {'mine': 700, 'wall': 450, 'spike': 250, 'ground_spike': 370}
                    if p['inventory'][item_type] < 10 and p['money'] >= costs.get(item_type, 99999):
                        p['money'] -= costs[item_type]
                        p['inventory'][item_type] += 1

            elif action_type == 'place_trap' and pos and item_type:
                if p['inventory'].get(item_type, 0) > 0:
                    valid_pos = False
                    for i in range(len(PATH) - 1):
                        p1, p2 = PATH[i], PATH[i + 1]
                        l2 = (p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2
                        if l2 == 0: continue
                        t = max(0, min(1, ((pos[0] - p1[0]) * (p2[0] - p1[0]) + (pos[1] - p1[1]) * (p2[1] - p1[1])) / l2))
                        proj = (p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1]))
                        dist = ((pos[0] - proj[0]) ** 2 + (pos[1] - proj[1]) ** 2) ** 0.5
                        if dist < 60:
                            valid_pos = True
                            break

                    if valid_pos:
                        self.traps.append(Trap(pos[0], pos[1], item_type, idx))
                        p['inventory'][item_type] -= 1

    def broadcast_all(self):
        with self.data_lock:
            try:
                state = pickle.dumps({
                    'players': self.players_data,
                    'turrets': self.turrets,
                    'spiders': self.spiders,
                    'traps': self.traps,
                    'webs': self.webs,
                    'BASE_HP': self.BASE_HP,
                    'wave': self.wave,
                    'game_over': self.game_over
                })
            except Exception as e:
                print(f"Pickle error: {e}")
                return

        for c in list(self.clients):
            try:
                c.sendall(state)
            except Exception as e:
                print(f"Broadcast error: {e}")

    def receive_data(self):
        buffer = b''
        self.sock.settimeout(0.05)
        while self.running:
            try:
                chunk = self.sock.recv(65536)
                if not chunk:
                    print("Connection closed by server")
                    break

                buffer += chunk

                while buffer:
                    try:
                        f = io.BytesIO(buffer)
                        d = pickle.load(f)
                        consumed = f.tell()
                        buffer = buffer[consumed:]

                        with self.data_lock:
                            self.players_data = d['players']
                            self.turrets = d['turrets']
                            self.spiders = d['spiders']
                            self.traps = d.get('traps', [])
                            self.webs = d.get('webs', [])
                            self.BASE_HP = d['BASE_HP']
                            self.wave = d['wave']
                            self.game_over = d['game_over']
                    except (pickle.UnpicklingError, EOFError):
                        break  # Чекаємо решту пакета
                    except Exception as e:
                        print(f"Receive parse error: {e}")
                        buffer = b''
                        break

            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"Receive error: {e}")
                break

        self.running = False

    def client_send(self, data_dict):
        try:
            raw = pickle.dumps(data_dict)
            with self._send_lock:
                self.sock.sendall(raw)
        except Exception as e:
            print(f"Send error: {e}")
