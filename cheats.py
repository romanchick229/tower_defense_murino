"""Чіт-коди: випадкова генерація кодів на одну гру та видача нагород."""
import random
import secrets
import string

from settings import (
    WORLD_W, WORLD_H, SHOP_POS, BASE_POS, TURRET_POSITIONS, TURRET_ITEMS,
    CHEAT_MIN_CODES, CHEAT_MAX_CODES, CHEAT_CODE_LENGTH,
)

# Дозволені символи: великі літери та цифри без схожих між собою (0 і O, 1 та I)
ALPHABET = ''.join(c for c in string.ascii_uppercase + string.digits if c not in '0O1I')

# Можливі нагороди: (що дати, скільки). 'upgrade' означає випадковий предмет прокачки вежі
REWARDS = [
    ('money', 5000),
    ('money', 2000),
    ('upgrade', 3),
    ('wall', 3),
    ('spike', 5),
    ('ground_spike', 2),
    ('mine', 2),
]


def random_position():
    """Випадкова точка, куди гравець може дійти, нижче магазину Артура."""
    while True:
        x = random.randint(200, int(WORLD_W) - 200)
        y = random.randint(int(SHOP_POS[1]) + 200, int(WORLD_H) - 100)
        # Не ховаємо напис під картинкою бази
        under_base = BASE_POS[0] - 200 < x < BASE_POS[0] + 600 and BASE_POS[1] - 100 < y < BASE_POS[1] + 500
        # Не ховаємо напис під вежами
        under_turret = any(abs(x - tx) < 200 and abs(y - ty) < 150 for tx, ty in TURRET_POSITIONS)
        if not under_base and not under_turret:
            return x, y


def generate_codes():
    """Спочатку випадково вибирає кількість кодів, потім нагороду для кожного."""
    count = random.randint(CHEAT_MIN_CODES, CHEAT_MAX_CODES)
    codes = []
    # sample бере різні нагороди, тому два коди не повторюються
    for kind, amount in random.sample(REWARDS, count):
        if kind == 'upgrade':
            kind = random.choice(list(TURRET_ITEMS))    # turbo, fire або ice
        x, y = random_position()
        codes.append({
            # secrets дає непередбачувані символи
            'code': ''.join(secrets.choice(ALPHABET) for _ in range(CHEAT_CODE_LENGTH)),
            'kind': kind, 'amount': amount, 'x': x, 'y': y,
        })
    return codes


def redeem(codes, player, entered):
    """Перевіряє введений код. Якщо він правильний - видає нагороду та видаляє код (одноразовий)."""
    message = "Wrong code"
    for cheat in codes:
        if cheat['code'] == entered:
            kind, amount = cheat['kind'], cheat['amount']
            if kind == 'money':
                player['money'] += amount
                message = f"+${amount}"
            else:
                player['inventory'][kind] = player['inventory'].get(kind, 0) + amount
                name = TURRET_ITEMS[kind]['name'] if kind in TURRET_ITEMS else kind.replace('_', ' ').title()
                message = f"+{amount} {name}"
            codes.remove(cheat)
            break
    # Відповідь гравцю: номер потрібен, щоб помітити навіть однакове повідомлення двічі поспіль
    player['cheat_message'] = message
    player['cheat_message_id'] = player.get('cheat_message_id', 0) + 1