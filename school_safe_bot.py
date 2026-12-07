"""
Школьный Telegram-бот для безопасного общения без раскрытия номера и @username,
с генерацией виртуальных номеров-масок из 195 стран мира.

Установка библиотеки:
    pip install pyTelegramBotAPI

Запуск:
    python school_safe_bot.py
"""

import html
import os
import random
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Optional

import telebot
from telebot import types

# ==========================================
# НАСТРОЙКИ
# ==========================================
# Вставьте токен от @BotFather или задайте переменную окружения BOT_TOKEN
BOT_TOKEN = os.getenv("BOT_TOKEN", "ВСТАВЬТЕ_СЮДА_ТОКЕН_ОТ_BOTFATHER")

# Код школы для защиты от посторонних (поставьте None, чтобы отключить проверку)
SCHOOL_INVITE_CODE: Optional[str] = "SCHOOL2026"

DB_PATH = "school_bot.db"
SPAM_COOLDOWN_SEC = 3  # Защита от флуда: пауза между сообщениями (в секундах)

# 195 стран мира для виртуальных номеров-масок
VIRTUAL_COUNTRIES: list[tuple[str, str, str, str]] = [
    ("AU", "🇦🇺", "Австралия", "+61"),
    ("AT", "🇦🇹", "Австрия", "+43"),
    ("AZ", "🇦🇿", "Азербайджан", "+994"),
    ("AL", "🇦🇱", "Албания", "+355"),
    ("DZ", "🇩🇿", "Алжир", "+213"),
    ("AO", "🇦🇴", "Ангола", "+244"),
    ("AD", "🇦🇩", "Андорра", "+376"),
    ("AG", "🇦🇬", "Антигуа и Барбуда", "+1-268"),
    ("AR", "🇦🇷", "Аргентина", "+54"),
    ("AM", "🇦🇲", "Армения", "+374"),
    ("AF", "🇦🇫", "Афганистан", "+93"),
    ("BS", "🇧🇸", "Багамы", "+1-242"),
    ("BD", "🇧🇩", "Бангладеш", "+880"),
    ("BB", "🇧🇧", "Барбадос", "+1-246"),
    ("BH", "🇧🇭", "Бахрейн", "+973"),
    ("BY", "🇧🇾", "Беларусь", "+375"),
    ("BZ", "🇧🇿", "Белиз", "+501"),
    ("BE", "🇧🇪", "Бельгия", "+32"),
    ("BJ", "🇧🇯", "Бенин", "+229"),
    ("BG", "🇧🇬", "Болгария", "+359"),
    ("BO", "🇧🇴", "Боливия", "+591"),
    ("BA", "🇧🇦", "Босния и Герцеговина", "+387"),
    ("BW", "🇧🇼", "Ботсвана", "+267"),
    ("BR", "🇧🇷", "Бразилия", "+55"),
    ("BN", "🇧🇳", "Бруней", "+673"),
    ("BF", "🇧🇫", "Буркина-Фасо", "+226"),
    ("BI", "🇧🇮", "Бурунди", "+257"),
    ("BT", "🇧🇹", "Бутан", "+975"),
    ("VU", "🇻🇺", "Вануату", "+678"),
    ("VA", "🇻🇦", "Ватикан", "+379"),
    ("GB", "🇬🇧", "Великобритания", "+44"),
    ("HU", "🇭🇺", "Венгрия", "+36"),
    ("VE", "🇻🇪", "Венесуэла", "+58"),
    ("TL", "🇹🇱", "Восточный Тимор", "+670"),
    ("VN", "🇻🇳", "Вьетнам", "+84"),
    ("GA", "🇬🇦", "Габон", "+241"),
    ("HT", "🇭🇹", "Гаити", "+509"),
    ("GY", "🇬🇾", "Гайана", "+592"),
    ("GM", "🇬🇲", "Гамбия", "+220"),
    ("GH", "🇬🇭", "Гана", "+233"),
    ("GT", "🇬🇹", "Гватемала", "+502"),
    ("GN", "🇬🇳", "Гвинея", "+224"),
    ("GW", "🇬🇼", "Гвинея-Бисау", "+245"),
    ("DE", "🇩🇪", "Германия", "+49"),
    ("HN", "🇭🇳", "Гондурас", "+504"),
    ("GD", "🇬🇩", "Гренада", "+1-473"),
    ("GR", "🇬🇷", "Греция", "+30"),
    ("GE", "🇬🇪", "Грузия", "+995"),
    ("DK", "🇩🇰", "Дания", "+45"),
    ("DJ", "🇩🇯", "Джибути", "+253"),
    ("DM", "🇩🇲", "Доминика", "+1-767"),
    ("DO", "🇩🇴", "Доминиканская Республика", "+1-809"),
    ("EG", "🇪🇬", "Египет", "+20"),
    ("ZM", "🇿🇲", "Замбия", "+260"),
    ("ZW", "🇿🇼", "Зимбабве", "+263"),
    ("IL", "🇮🇱", "Израиль", "+972"),
    ("IN", "🇮🇳", "Индия", "+91"),
    ("ID", "🇮🇩", "Индонезия", "+62"),
    ("JO", "🇯🇴", "Иордания", "+962"),
    ("IQ", "🇮🇶", "Ирак", "+964"),
    ("IR", "🇮🇷", "Иран", "+98"),
    ("IE", "🇮🇪", "Ирландия", "+353"),
    ("IS", "🇮🇸", "Исландия", "+354"),
    ("ES", "🇪🇸", "Испания", "+34"),
    ("IT", "🇮🇹", "Италия", "+39"),
    ("YE", "🇾🇪", "Йемен", "+967"),
    ("CV", "🇨🇻", "Кабо-Верде", "+238"),
    ("KZ", "🇰🇿", "Казахстан", "+7"),
    ("KH", "🇰🇭", "Камбоджа", "+855"),
    ("CM", "🇨🇲", "Камерун", "+237"),
    ("CA", "🇨🇦", "Канада", "+1"),
    ("QA", "🇶🇦", "Катар", "+974"),
    ("KE", "🇰🇪", "Кения", "+254"),
    ("CY", "🇨🇾", "Кипр", "+357"),
    ("KI", "🇰🇮", "Кирибати", "+686"),
    ("CN", "🇨🇳", "Китай", "+86"),
    ("CO", "🇨🇴", "Колумбия", "+57"),
    ("KM", "🇰🇲", "Коморы", "+269"),
    ("CG", "🇨🇬", "Конго", "+242"),
    ("CD", "🇨🇩", "ДР Конго", "+243"),
    ("KP", "🇰🇵", "КНДР", "+850"),
    ("KR", "🇰🇷", "Южная Корея", "+82"),
    ("CR", "🇨🇷", "Коста-Рика", "+506"),
    ("CI", "🇨🇮", "Кот-д’Ивуар", "+225"),
    ("CU", "🇨🇺", "Куба", "+53"),
    ("KW", "🇰🇼", "Кувейт", "+965"),
    ("KG", "🇰🇬", "Кыргызстан", "+996"),
    ("LA", "🇱🇦", "Лаос", "+856"),
    ("LV", "🇱🇻", "Латвия", "+371"),
    ("LS", "🇱🇸", "Лесото", "+266"),
    ("LR", "🇱🇷", "Либерия", "+231"),
    ("LB", "🇱🇧", "Ливан", "+961"),
    ("LY", "🇱🇾", "Ливия", "+218"),
    ("LT", "🇱🇹", "Литва", "+370"),
    ("LI", "🇱🇮", "Лихтенштейн", "+423"),
    ("LU", "🇱🇺", "Люксембург", "+352"),
    ("MU", "🇲🇺", "Маврикий", "+230"),
    ("MR", "🇲🇷", "Мавритания", "+222"),
    ("MG", "🇲🇬", "Мадагаскар", "+261"),
    ("MW", "🇲🇼", "Малави", "+265"),
    ("MY", "🇲🇾", "Малайзия", "+60"),
    ("ML", "🇲🇱", "Мали", "+223"),
    ("MV", "🇲🇻", "Мальдивы", "+960"),
    ("MT", "🇲🇹", "Мальта", "+356"),
    ("MA", "🇲🇦", "Марокко", "+212"),
    ("MH", "🇲🇭", "Маршалловы Острова", "+692"),
    ("MX", "🇲🇽", "Мексика", "+52"),
    ("FM", "🇫🇲", "Микронезия", "+691"),
    ("MZ", "🇲🇿", "Мозамбик", "+258"),
    ("MD", "🇲🇩", "Молдова", "+373"),
    ("MC", "🇲🇨", "Монако", "+377"),
    ("MN", "🇲🇳", "Монголия", "+976"),
    ("MM", "🇲🇲", "Мьянма", "+95"),
    ("NA", "🇳🇦", "Намибия", "+264"),
    ("NR", "🇳🇷", "Науру", "+674"),
    ("NP", "🇳🇵", "Непал", "+977"),
    ("NE", "🇳🇪", "Нигер", "+227"),
    ("NG", "🇳🇬", "Нигерия", "+234"),
    ("NL", "🇳🇱", "Нидерланды", "+31"),
    ("NI", "🇳🇮", "Никарагуа", "+505"),
    ("NZ", "🇳🇿", "Новая Зеландия", "+64"),
    ("NO", "🇳🇴", "Норвегия", "+47"),
    ("AE", "🇦🇪", "ОАЭ", "+971"),
    ("OM", "🇴🇲", "Оман", "+968"),
    ("PK", "🇵🇰", "Пакистан", "+92"),
    ("PW", "🇵🇼", "Палау", "+680"),
    ("PS", "🇵🇸", "Палестина", "+970"),
    ("PA", "🇵🇦", "Панама", "+507"),
    ("PG", "🇵🇬", "Папуа — Новая Гвинея", "+675"),
    ("PY", "🇵🇾", "Парагвай", "+595"),
    ("PE", "🇵🇪", "Перу", "+51"),
    ("PL", "🇵🇱", "Польша", "+48"),
    ("PT", "🇵🇹", "Португалия", "+351"),
    ("RU", "🇷🇺", "Россия", "+7"),
    ("RW", "🇷🇼", "Руанда", "+250"),
    ("RO", "🇷🇴", "Румыния", "+40"),
    ("SV", "🇸🇻", "Сальвадор", "+503"),
    ("WS", "🇼🇸", "Самоа", "+685"),
    ("SM", "🇸🇲", "Сан-Марино", "+378"),
    ("ST", "🇸🇹", "Сан-Томе и Принсипи", "+239"),
    ("SA", "🇸🇦", "Саудовская Аравия", "+966"),
    ("MK", "🇲🇰", "Северная Македония", "+389"),
    ("SC", "🇸🇨", "Сейшелы", "+248"),
    ("SN", "🇸🇳", "Сенегал", "+221"),
    ("VC", "🇻🇨", "Сент-Винсент и Гренадины", "+1-784"),
    ("KN", "🇰🇳", "Сент-Китс и Невис", "+1-869"),
    ("LC", "🇱🇨", "Сент-Люсия", "+1-758"),
    ("RS", "🇷🇸", "Сербия", "+381"),
    ("SG", "🇸🇬", "Сингапур", "+65"),
    ("SY", "🇸🇾", "Сирия", "+963"),
    ("SK", "🇸🇰", "Словакия", "+421"),
    ("SI", "🇸🇮", "Словения", "+386"),
    ("US", "🇺🇸", "США", "+1"),
    ("SB", "🇸🇧", "Соломоновы Острова", "+677"),
    ("SO", "🇸🇴", "Сомали", "+252"),
    ("SD", "🇸🇩", "Судан", "+249"),
    ("SR", "🇸🇷", "Суринам", "+597"),
    ("SL", "🇸🇱", "Сьерра-Леоне", "+232"),
    ("TJ", "🇹🇯", "Таджикистан", "+992"),
    ("TH", "🇹🇭", "Таиланд", "+66"),
    ("TZ", "🇹🇿", "Танзания", "+255"),
    ("TG", "🇹🇬", "Того", "+228"),
    ("TO", "🇹🇴", "Тонга", "+676"),
    ("TT", "🇹🇹", "Тринидад и Тобаго", "+1-868"),
    ("TV", "🇹🇻", "Тувалу", "+688"),
    ("TN", "🇹🇳", "Тунис", "+216"),
    ("TM", "🇹🇲", "Туркменистан", "+993"),
    ("TR", "🇹🇷", "Турция", "+90"),
    ("UG", "🇺🇬", "Уганда", "+256"),
    ("UZ", "🇺🇿", "Узбекистан", "+998"),
    ("UA", "🇺🇦", "Украина", "+380"),
    ("UY", "🇺🇾", "Уругвай", "+598"),
    ("FJ", "🇫🇯", "Фиджи", "+679"),
    ("PH", "🇵🇭", "Филиппины", "+63"),
    ("FI", "🇫🇮", "Финляндия", "+358"),
    ("FR", "🇫🇷", "Франция", "+33"),
    ("HR", "🇭🇷", "Хорватия", "+385"),
    ("CF", "🇨🇫", "ЦАР", "+236"),
    ("TD", "🇹🇩", "Чад", "+235"),
    ("ME", "🇲🇪", "Черногория", "+382"),
    ("CZ", "🇨🇿", "Чехия", "+420"),
    ("CL", "🇨🇱", "Чили", "+56"),
    ("CH", "🇨🇭", "Швейцария", "+41"),
    ("SE", "🇸🇪", "Швеция", "+46"),
    ("LK", "🇱🇰", "Шри-Ланка", "+94"),
    ("EC", "🇪🇨", "Эквадор", "+593"),
    ("GQ", "🇬🇶", "Экваториальная Гвинея", "+240"),
    ("ER", "🇪🇷", "Эритрея", "+291"),
    ("SZ", "🇸🇿", "Эсватини", "+268"),
    ("EE", "🇪🇪", "Эстония", "+372"),
    ("ET", "🇪🇹", "Эфиопия", "+251"),
    ("ZA", "🇿🇦", "ЮАР", "+27"),
    ("SS", "🇸🇸", "Южный Судан", "+211"),
    ("JM", "🇯🇲", "Ямайка", "+1-876"),
    ("JP", "🇯🇵", "Япония", "+81"),
]

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# Временное состояние пользователей: user_id -> dict
user_states: dict[int, dict] = {}
# Антиспам: user_id -> timestamp последнего отправленного сообщения
last_message_time: dict[int, float] = {}


def generate_virtual_phone(country_key: Optional[str] = None) -> str:
    match = next((c for c in VIRTUAL_COUNTRIES if c[0] == country_key), None)
    if not match:
        match = random.choice(VIRTUAL_COUNTRIES)
    _, flag, _, prefix = match
    rand2 = random.randint(10, 89)
    rand4 = random.randint(1000, 9999)
    return f"{flag} {prefix} 0{rand2}-{rand4}"


# ==========================================
# РАБОТА С БАЗОЙ ДАННЫХ (SQLite)
# ==========================================
def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL,
                role_or_class TEXT NOT NULL,
                virtual_phone TEXT NOT NULL DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Если таблица была создана старой версией без virtual_phone
        cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
        if "virtual_phone" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN virtual_phone TEXT NOT NULL DEFAULT ''")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS blocks (
                blocker_id INTEGER NOT NULL,
                blocked_id INTEGER NOT NULL,
                PRIMARY KEY (blocker_id, blocked_id)
            )
            """
        )


def get_user(user_id: int) -> Optional[tuple[int, str, str, str]]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "SELECT user_id, full_name, role_or_class, virtual_phone FROM users WHERE user_id = ?",
            (user_id,),
        )
        return cur.fetchone()


def save_user(user_id: int, full_name: str, role_or_class: str, virtual_phone: str) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO users (user_id, full_name, role_or_class, virtual_phone)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                full_name = excluded.full_name,
                role_or_class = excluded.role_or_class,
                virtual_phone = excluded.virtual_phone
            """,
            (user_id, full_name, role_or_class, virtual_phone),
        )


def update_virtual_phone(user_id: int, virtual_phone: str) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "UPDATE users SET virtual_phone = ? WHERE user_id = ?",
            (virtual_phone, user_id),
        )


def search_users(query: str, exclude_user_id: int) -> list[tuple[int, str, str, str]]:
    q = query.strip().lower()
    if not q:
        return []
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT user_id, full_name, role_or_class, virtual_phone FROM users WHERE user_id != ?",
            (exclude_user_id,),
        ).fetchall()
    matches = [
        row for row in rows
        if q in row[1].lower() or q in row[2].lower()
    ]
    return matches[:15]


def is_blocked(blocker_id: int, blocked_id: int) -> bool:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "SELECT 1 FROM blocks WHERE blocker_id = ? AND blocked_id = ?",
            (blocker_id, blocked_id),
        )
        return cur.fetchone() is not None


def block_user(blocker_id: int, blocked_id: int) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO blocks (blocker_id, blocked_id) VALUES (?, ?)",
            (blocker_id, blocked_id),
        )


def unblock_user(blocker_id: int, blocked_id: int) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "DELETE FROM blocks WHERE blocker_id = ? AND blocked_id = ?",
            (blocker_id, blocked_id),
        )


def get_blocked_users(blocker_id: int) -> list[tuple[int, str, str]]:
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(
            """
            SELECT u.user_id, u.full_name, u.role_or_class
            FROM blocks b
            JOIN users u ON u.user_id = b.blocked_id
            WHERE b.blocker_id = ?
            """,
            (blocker_id,),
        ).fetchall()


# ==========================================
# КЛАВИАТУРЫ
# ==========================================
def main_menu_kb() -> types.ReplyKeyboardMarkup:
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🔍 Найти человека", "👤 Мой профиль")
    kb.row("🚫 Чёрный список", "ℹ️ О безопасности")
    return kb


def cancel_kb() -> types.ReplyKeyboardMarkup:
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("❌ Отмена")
    return kb


def country_choice_kb() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.row(types.InlineKeyboardButton("🌍 Найти любую страну (195 стран)", callback_data="search_country"))
    kb.row(types.InlineKeyboardButton("🎲 Случайная страна", callback_data="set_country:RANDOM"))
    return kb


def incoming_message_kb(sender_id: int) -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("💬 Ответить", callback_data=f"reply:{sender_id}"),
        types.InlineKeyboardButton("🔓 Открыть мой аккаунт", callback_data=f"reveal:{sender_id}"),
    )
    kb.row(
        types.InlineKeyboardButton("🚫 Заблокировать", callback_data=f"block:{sender_id}")
    )
    return kb


# ==========================================
# КОМАНДЫ И РЕГИСТРАЦИЯ
# ==========================================
@bot.message_handler(commands=["start"])
def handle_start(message: types.Message) -> None:
    user_id = message.from_user.id
    user_states.pop(user_id, None)
    user = get_user(user_id)

    if user:
        _, full_name, role, vphone = user
        bot.send_message(
            message.chat.id,
            f"С возвращением, <b>{html.escape(full_name)}</b> ({html.escape(role)})!\n"
            f"Твой номер-маска: <code>{html.escape(vphone)}</code>",
            reply_markup=main_menu_kb(),
        )
        return

    if SCHOOL_INVITE_CODE:
        user_states[user_id] = {"step": "wait_invite"}
        bot.send_message(
            message.chat.id,
            "Привет! Это школьный бот для безопасного общения.\n"
            "Твой номер телефона и @username скрыты от других пользователей.\n\n"
            "🔐 Для защиты от посторонних введи <b>код школы</b>:",
            reply_markup=types.ReplyKeyboardRemove(),
        )
    else:
        user_states[user_id] = {"step": "wait_name"}
        bot.send_message(
            message.chat.id,
            "Привет! Это школьный бот для безопасного общения.\n"
            "Напиши свои <b>Имя и Фамилию</b> (например: <i>Тимур Алимов</i>):",
            reply_markup=types.ReplyKeyboardRemove(),
        )


@bot.message_handler(func=lambda m: m.text == "❌ Отмена")
def handle_cancel(message: types.Message) -> None:
    user_states.pop(message.from_user.id, None)
    if get_user(message.from_user.id):
        bot.send_message(message.chat.id, "Действие отменено.", reply_markup=main_menu_kb())
    else:
        bot.send_message(message.chat.id, "Нажми /start, чтобы начать регистрацию.")


# ==========================================
# ОБРАБОТКА КНОПОК МЕНЮ
# ==========================================
@bot.message_handler(func=lambda m: m.text == "🔍 Найти человека")
def handle_search_button(message: types.Message) -> None:
    user_id = message.from_user.id
    if not get_user(user_id):
        handle_start(message)
        return

    user_states[user_id] = {"step": "wait_search"}
    bot.send_message(
        message.chat.id,
        "Введи <b>имя, фамилию или класс</b> человека (например: <i>Артём</i> или <i>9А</i>):",
        reply_markup=cancel_kb(),
    )


@bot.message_handler(func=lambda m: m.text == "👤 Мой профиль")
def handle_profile(message: types.Message) -> None:
    user = get_user(message.from_user.id)
    if not user:
        handle_start(message)
        return

    _, full_name, role, vphone = user
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✏️ Изменить имя/класс", callback_data="edit_profile"))
    kb.add(types.InlineKeyboardButton("🌍 Сменить страну-маску", callback_data="search_country"))
    bot.send_message(
        message.chat.id,
        f"<b>Твой профиль в базе:</b>\n"
        f"• Имя и фамилия: {html.escape(full_name)}\n"
        f"• Класс / роль: {html.escape(role)}\n"
        f"• Виртуальный номер-маска: <b>{html.escape(vphone)}</b>\n\n"
        "Другие пользователи видят только эти данные. "
        "Твой реальный @username и телефон скрыты.",
        reply_markup=kb,
    )


@bot.message_handler(func=lambda m: m.text == "🚫 Чёрный список")
def handle_blacklist(message: types.Message) -> None:
    user_id = message.from_user.id
    if not get_user(user_id):
        handle_start(message)
        return

    blocked = get_blocked_users(user_id)
    if not blocked:
        bot.send_message(message.chat.id, "Твой чёрный список пуст.", reply_markup=main_menu_kb())
        return

    kb = types.InlineKeyboardMarkup()
    for b_id, b_name, b_role in blocked:
        kb.add(
            types.InlineKeyboardButton(
                f"Разблокировать: {b_name} ({b_role})",
                callback_data=f"unblock:{b_id}",
            )
        )
    bot.send_message(
        message.chat.id,
        "Заблокированные пользователи не могут писать тебе через бота:",
        reply_markup=kb,
    )


@bot.message_handler(func=lambda m: m.text == "ℹ️ О безопасности")
def handle_about_security(message: types.Message) -> None:
    bot.send_message(
        message.chat.id,
        "<b>Как работает защита данных в боте:</b>\n"
        "1. В базе хранятся только твоё имя, класс/роль, ID и виртуальный номер-маска.\n"
        "2. Бот никогда не показывает твой реальный телефон и @username.\n"
        "3. Передать свой аккаунт можно только вручную по кнопке «Открыть мой аккаунт».\n"
        "4. Любого спамера можно сразу заблокировать одной кнопкой.",
        reply_markup=main_menu_kb(),
    )


# ==========================================
# INLINE-КНОПКИ
# ==========================================
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call: types.CallbackQuery) -> None:
    user_id = call.from_user.id
    data = call.data or ""

    if data == "edit_profile":
        user_states[user_id] = {"step": "wait_name"}
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            "Введи новые <b>Имя и Фамилию</b>:",
            reply_markup=cancel_kb(),
        )
        return

    if data == "search_country":
        user_states[user_id] = {"step": "wait_country_query"}
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            "🌍 Напиши название <b>любой страны</b> или телефонный код (например: <i>Япония</i>, <i>Франция</i>, <i>+998</i>):",
            reply_markup=cancel_kb(),
        )
        return

    if data.startswith("set_country:"):
        key = data.split(":", 1)[1]
        user = get_user(user_id)
        if not user:
            bot.answer_callback_query(call.id, "Сначала зарегистрируйся через /start.")
            return
        new_phone = generate_virtual_phone(None if key == "RANDOM" else key)
        update_virtual_phone(user_id, new_phone)
        user_states.pop(user_id, None)
        bot.answer_callback_query(call.id, "Номер-маска обновлён!")
        bot.send_message(
            call.message.chat.id,
            f"🎭 Новый виртуальный номер-маска выдан: <b>{html.escape(new_phone)}</b>",
            reply_markup=main_menu_kb(),
        )
        return

    if data.startswith("select:") or data.startswith("reply:"):
        target_id = int(data.split(":", 1)[1])
        target = get_user(target_id)
        if not target:
            bot.answer_callback_query(call.id, "Пользователь не найден.", show_alert=True)
            return

        if is_blocked(target_id, user_id):
            bot.answer_callback_query(
                call.id, "Этот пользователь ограничил получение сообщений от вас.", show_alert=True
            )
            return

        _, target_name, target_role, _ = target
        user_states[user_id] = {"step": "wait_msg_text", "target_id": target_id}
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            f"Напиши сообщение для <b>{html.escape(target_name)}</b> ({html.escape(target_role)}):\n"
            "<i>Твой реальный @username останется скрытым.</i>",
            reply_markup=cancel_kb(),
        )
        return

    if data.startswith("reveal:"):
        target_id = int(data.split(":", 1)[1])
        me = get_user(user_id)
        if not me:
            bot.answer_callback_query(call.id, "Сначала зарегистрируйся через /start.")
            return

        if is_blocked(target_id, user_id):
            bot.answer_callback_query(call.id, "Невозможно отправить контакт.", show_alert=True)
            return

        _, my_name, my_role, _ = me
        if call.from_user.username:
            contact_text = f"@{html.escape(call.from_user.username)}"
        else:
            contact_text = f'<a href="tg://user?id={user_id}">открыть профиль Telegram</a>'

        try:
            bot.send_message(
                target_id,
                f"🔓 <b>{html.escape(my_name)}</b> ({html.escape(my_role)}) "
                f"решил(а) открыть свой аккаунт для общения:\n{contact_text}",
            )
            bot.answer_callback_query(call.id, "Твой аккаунт отправлен собеседнику!", show_alert=True)
        except Exception:
            bot.answer_callback_query(call.id, "Не удалось доставить контакт.", show_alert=True)
        return

    if data.startswith("block:"):
        target_id = int(data.split(":", 1)[1])
        block_user(user_id, target_id)
        bot.answer_callback_query(call.id, "Пользователь заблокирован.", show_alert=True)
        return

    if data.startswith("unblock:"):
        target_id = int(data.split(":", 1)[1])
        unblock_user(user_id, target_id)
        bot.answer_callback_query(call.id, "Пользователь разблокирован.", show_alert=True)
        bot.edit_message_text(
            "Пользователь убран из чёрного списка.",
            call.message.chat.id,
            call.message.message_id,
        )
        return


# ==========================================
# ПОШАГОВЫЙ ВВОД
# ==========================================
@bot.message_handler(content_types=["text"])
def handle_text_steps(message: types.Message) -> None:
    user_id = message.from_user.id
    text = (message.text or "").strip()
    state = user_states.get(user_id)

    if not state:
        if not get_user(user_id):
            handle_start(message)
        else:
            bot.send_message(
                message.chat.id,
                "Выбери действие на клавиатуре ниже.",
                reply_markup=main_menu_kb(),
            )
        return

    step = state.get("step")

    if step == "wait_invite":
        if text == SCHOOL_INVITE_CODE:
            user_states[user_id] = {"step": "wait_name"}
            bot.send_message(
                message.chat.id,
                "✅ Код принят!\nТеперь напиши свои <b>Имя и Фамилию</b>:",
            )
        else:
            bot.send_message(message.chat.id, "❌ Неверный код. Попробуй ещё раз:")
        return

    if step == "wait_name":
        if len(text) < 3 or len(text) > 60:
            bot.send_message(message.chat.id, "Введи корректные Имя и Фамилию (от 3 до 60 символов):")
            return
        user_states[user_id] = {"step": "wait_role", "full_name": text}
        bot.send_message(
            message.chat.id,
            "Отлично! Теперь укажи свой <b>класс</b> (например: <i>9Б</i>) "
            "или <b>должность</b> для учителей (например: <i>Учитель физики</i>):",
        )
        return

    if step == "wait_role":
        if len(text) < 2 or len(text) > 40:
            bot.send_message(message.chat.id, "Укажи класс или роль (от 2 до 40 символов):")
            return
        full_name = state["full_name"]
        existing = get_user(user_id)
        vphone = existing[3] if (existing and existing[3]) else generate_virtual_phone()
        save_user(user_id, full_name, text, vphone)
        user_states.pop(user_id, None)
        bot.send_message(
            message.chat.id,
            f"✅ Готово! Ты в базе как <b>{html.escape(full_name)}</b> ({html.escape(text)}).\n"
            f"Твой виртуальный номер-маска: <b>{html.escape(vphone)}</b>",
            reply_markup=main_menu_kb(),
        )
        bot.send_message(
            message.chat.id,
            "Хочешь выбрать другую страну для маскировки?",
            reply_markup=country_choice_kb(),
        )
        return

    if step == "wait_country_query":
        q = text.lower()
        matches = [
            c for c in VIRTUAL_COUNTRIES
            if q in c[2].lower() or q in c[3].lower() or q == c[0].lower()
        ][:12]
        if not matches:
            bot.send_message(
                message.chat.id,
                "Страна не найдена. Попробуй ввести другое название (например: <i>США</i>, <i>Корея</i>, <i>Турция</i>):",
            )
            return
        kb = types.InlineKeyboardMarkup()
        for key, flag, name, prefix in matches:
            kb.add(types.InlineKeyboardButton(f"{flag} {name} ({prefix})", callback_data=f"set_country:{key}"))
        user_states.pop(user_id, None)
        bot.send_message(
            message.chat.id,
            f"Найдено стран: <b>{len(matches)}</b>. Нажми на нужную:",
            reply_markup=kb,
        )
        return

    if step == "wait_search":
        results = search_users(text, exclude_user_id=user_id)
        user_states.pop(user_id, None)
        if not results:
            bot.send_message(
                message.chat.id,
                "Никого не нашлось. Попробуй ввести только имя или фамилию.",
                reply_markup=main_menu_kb(),
            )
            return

        kb = types.InlineKeyboardMarkup()
        for r_id, r_name, r_role, _ in results:
            kb.add(
                types.InlineKeyboardButton(
                    f"{r_name} ({r_role})",
                    callback_data=f"select:{r_id}",
                )
            )
        bot.send_message(
            message.chat.id,
            f"Найдено пользователей: <b>{len(results)}</b>. Выбери, кому написать:",
            reply_markup=kb,
        )
        bot.send_message(message.chat.id, "Или выбери действие в меню:", reply_markup=main_menu_kb())
        return

    if step == "wait_msg_text":
        now = time.time()
        if now - last_message_time.get(user_id, 0) < SPAM_COOLDOWN_SEC:
            bot.send_message(
                message.chat.id,
                f"⏳ Не так быстро! Подожди {SPAM_COOLDOWN_SEC} сек. перед следующим сообщением.",
            )
            return

        target_id = state["target_id"]
        sender = get_user(user_id)
        if not sender:
            handle_start(message)
            return

        if is_blocked(target_id, user_id):
            user_states.pop(user_id, None)
            bot.send_message(
                message.chat.id,
                "Этот пользователь заблокировал получение сообщений от тебя.",
                reply_markup=main_menu_kb(),
            )
            return

        _, sender_name, sender_role, sender_vphone = sender
        try:
            bot.send_message(
                target_id,
                f"📩 <b>Новое сообщение</b>\n"
                f"От: <b>{html.escape(sender_name)}</b> ({html.escape(sender_role)})\n"
                f"Маска: <code>{html.escape(sender_vphone)}</code>\n\n"
                f"{html.escape(text)}",
                reply_markup=incoming_message_kb(user_id),
            )
            last_message_time[user_id] = now
            user_states.pop(user_id, None)
            bot.send_message(
                message.chat.id,
                "✅ Сообщение отправлено! Твой реальный аккаунт остался скрытым.",
                reply_markup=main_menu_kb(),
            )
        except Exception:
            user_states.pop(user_id, None)
            bot.send_message(
                message.chat.id,
                "Не удалось доставить сообщение (возможно, пользователь остановил бота).",
                reply_markup=main_menu_kb(),
            )


def start_health_server() -> None:
    """Лёгкий HTTP-сервер для облачных хостингов (Render/Koyeb), требующих открытый PORT."""
    port = os.getenv("PORT")
    if not port:
        return

    class HealthHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"SchoolSafeBot is running")

        def log_message(self, format: str, *args: object) -> None:
            return

    server = HTTPServer(("0.0.0.0", int(port)), HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


if __name__ == "__main__":
    if BOT_TOKEN == "ВСТАВЬТЕ_СЮДА_ТОКЕН_ОТ_BOTFATHER":
        print("⚠️  Укажите токен бота в переменной BOT_TOKEN внутри файла или в окружении!")
    init_db()
    start_health_server()
    print("Бот запущен...")
    bot.infinity_polling(skip_pending=True)
