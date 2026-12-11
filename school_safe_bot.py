"""
Школьный Telegram-бот для безопасного общения без раскрытия номера и @username,
с разделами для учеников и учителей, временем приёма учителей и виртуальными
номерами-масками из 195 стран мира.

Установка библиотеки:
    pip install pyTelegramBotAPI

Запуск:
    python school_safe_bot.py
"""

import html
import io
import os
import random
import sqlite3
import struct
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Optional

import telebot
from telebot import types

# ==========================================
# НАСТРОЙКИ
# ==========================================
BOT_TOKEN = os.getenv("BOT_TOKEN", "ВСТАВЬТЕ_СЮДА_ТОКЕН_ОТ_BOTFATHER")
SCHOOL_INVITE_CODE: Optional[str] = os.getenv("SCHOOL_INVITE_CODE", "SCHOOL2026")
TEACHER_INVITE_CODE: Optional[str] = os.getenv("TEACHER_INVITE_CODE", "TEACHER2026")
ADMIN_ID: int = int(os.getenv("ADMIN_ID", "0") or "0")  # Telegram ID админа для одобрения учителей

DB_PATH = "school_bot.db"
SPAM_COOLDOWN_SEC = 3  # Защита от флуда: пауза между сообщениями (в секундах)
PAGE_SIZE = 8  # Сколько человек показывать на одной странице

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

user_states: dict[int, dict] = {}
last_message_time: dict[int, float] = {}


def generate_virtual_phone(country_key: Optional[str] = None) -> str:
    match = next((c for c in VIRTUAL_COUNTRIES if c[0] == country_key), None)
    if not match:
        match = random.choice(VIRTUAL_COUNTRIES)
    _, flag, _, prefix = match
    rand2 = random.randint(10, 89)
    rand4 = random.randint(1000, 9999)
    return f"{flag} {prefix} 0{rand2}-{rand4}"


def strip_image_metadata(data: bytes) -> tuple[bytes, bool]:
    """Удаляет EXIF/GPS/XMP/IPTC метаданные из JPEG и PNG без сторонних библиотек."""
    # JPEG: удаляем APP1 (EXIF/XMP), APP2 (ICC), APP13 (IPTC), COM (комментарии)
    if data.startswith(b"\xff\xd8"):
        out = bytearray(b"\xff\xd8")
        i = 2
        stripped = False
        n = len(data)
        while i < n:
            if data[i] != 0xFF:
                out.extend(data[i:])
                break
            while i < n and data[i] == 0xFF:
                i += 1
            if i >= n:
                break
            marker = data[i]
            i += 1
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7 or marker == 0x01:
                out.extend((0xFF, marker))
                if marker == 0xD9:
                    break
                continue
            if marker == 0xDA:  # Start of Scan — дальше идут сжатые пиксели
                out.extend((0xFF, marker))
                out.extend(data[i:])
                break
            if i + 2 > n:
                out.extend(data[i - 2:])
                break
            seg_len = struct.unpack(">H", data[i:i + 2])[0]
            if seg_len < 2 or i + seg_len > n:
                out.extend(data[i - 2:])
                break
            if marker in (0xE1, 0xE2, 0xED, 0xFE):
                stripped = True
            else:
                out.extend((0xFF, marker))
                out.extend(data[i:i + seg_len])
            i += seg_len
        return bytes(out), stripped

    # PNG: удаляем eXIf, tEXt, zTXt, iTXt, tIME
    png_sig = b"\x89PNG\r\n\x1a\n"
    if data.startswith(png_sig):
        out = bytearray(png_sig)
        i = 8
        stripped = False
        n = len(data)
        while i + 12 <= n:
            chunk_len = struct.unpack(">I", data[i:i + 4])[0]
            chunk_type = data[i + 4:i + 8]
            total = 12 + chunk_len
            if i + total > n:
                out.extend(data[i:])
                break
            if chunk_type in (b"eXIf", b"tEXt", b"zTXt", b"iTXt", b"tIME"):
                stripped = True
            else:
                out.extend(data[i:i + total])
            i += total
            if chunk_type == b"IEND":
                break
        return bytes(out), stripped

    return data, False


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
                account_type TEXT NOT NULL DEFAULT 'student',
                work_hours TEXT NOT NULL DEFAULT '',
                virtual_phone TEXT NOT NULL DEFAULT '',
                is_approved INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
        if "virtual_phone" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN virtual_phone TEXT NOT NULL DEFAULT ''")
        if "account_type" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN account_type TEXT NOT NULL DEFAULT 'student'")
        if "work_hours" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN work_hours TEXT NOT NULL DEFAULT ''")
        if "is_approved" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN is_approved INTEGER NOT NULL DEFAULT 1")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS blocks (
                blocker_id INTEGER NOT NULL,
                blocked_id INTEGER NOT NULL,
                PRIMARY KEY (blocker_id, blocked_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS banned_users (
                user_id INTEGER PRIMARY KEY,
                reason TEXT NOT NULL DEFAULT '',
                banned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS message_links (
                recipient_id INTEGER NOT NULL,
                bot_msg_id INTEGER NOT NULL,
                sender_id INTEGER NOT NULL,
                PRIMARY KEY (recipient_id, bot_msg_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS invite_codes (
                code TEXT PRIMARY KEY,
                role TEXT NOT NULL DEFAULT 'student',
                used_by INTEGER DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def get_user(user_id: int) -> Optional[tuple[int, str, str, str, str, str]]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT user_id, full_name, role_or_class, account_type, work_hours, virtual_phone
            FROM users WHERE user_id = ?
            """,
            (user_id,),
        )
        return cur.fetchone()


def save_user(
    user_id: int,
    full_name: str,
    role_or_class: str,
    account_type: str,
    work_hours: str,
    virtual_phone: str,
    is_approved: int = 1,
) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO users (user_id, full_name, role_or_class, account_type, work_hours, virtual_phone, is_approved)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                full_name = excluded.full_name,
                role_or_class = excluded.role_or_class,
                account_type = excluded.account_type,
                work_hours = excluded.work_hours,
                virtual_phone = excluded.virtual_phone,
                is_approved = excluded.is_approved
            """,
            (user_id, full_name, role_or_class, account_type, work_hours, virtual_phone, is_approved),
        )


def is_user_approved(user_id: int) -> bool:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("SELECT is_approved FROM users WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
        return bool(row and row[0] == 1)


def set_user_approved(user_id: int, approved: int) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("UPDATE users SET is_approved = ? WHERE user_id = ?", (approved, user_id))


def is_banned(user_id: int) -> bool:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("SELECT 1 FROM banned_users WHERE user_id = ?", (user_id,))
        return cur.fetchone() is not None


def ban_user(user_id: int, reason: str = "") -> None:
    delete_user(user_id)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO banned_users (user_id, reason) VALUES (?, ?)",
            (user_id, reason),
        )


def unban_user(user_id: int) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM banned_users WHERE user_id = ?", (user_id,))


def get_admin_stats() -> dict[str, int]:
    with sqlite3.connect(DB_PATH) as conn:
        students = conn.execute(
            "SELECT COUNT(*) FROM users WHERE account_type = 'student' AND is_approved = 1"
        ).fetchone()[0]
        teachers_ok = conn.execute(
            "SELECT COUNT(*) FROM users WHERE account_type = 'teacher' AND is_approved = 1"
        ).fetchone()[0]
        teachers_pending = conn.execute(
            "SELECT COUNT(*) FROM users WHERE account_type = 'teacher' AND is_approved = 0"
        ).fetchone()[0]
        active_codes = conn.execute(
            "SELECT COUNT(*) FROM invite_codes WHERE used_by IS NULL"
        ).fetchone()[0]
        banned = conn.execute("SELECT COUNT(*) FROM banned_users").fetchone()[0]
    return {
        "students": students,
        "teachers_ok": teachers_ok,
        "teachers_pending": teachers_pending,
        "active_codes": active_codes,
        "banned": banned,
    }


def get_pending_teachers() -> list[tuple[int, str, str, str]]:
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(
            """
            SELECT user_id, full_name, role_or_class, work_hours
            FROM users
            WHERE account_type = 'teacher' AND is_approved = 0
            ORDER BY full_name COLLATE NOCASE
            """
        ).fetchall()


def get_banned_list() -> list[tuple[int, str]]:
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(
            "SELECT user_id, reason FROM banned_users ORDER BY banned_at DESC"
        ).fetchall()


def update_virtual_phone(user_id: int, virtual_phone: str) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "UPDATE users SET virtual_phone = ? WHERE user_id = ?",
            (virtual_phone, user_id),
        )


def update_work_hours(user_id: int, work_hours: str) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "UPDATE users SET work_hours = ? WHERE user_id = ?",
            (work_hours, user_id),
        )


def delete_user(user_id: int) -> None:
    user_states.pop(user_id, None)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM blocks WHERE blocker_id = ? OR blocked_id = ?", (user_id, user_id))
        conn.execute("DELETE FROM message_links WHERE recipient_id = ? OR sender_id = ?", (user_id, user_id))


def save_message_link(recipient_id: int, bot_msg_id: int, sender_id: int) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO message_links (recipient_id, bot_msg_id, sender_id) VALUES (?, ?, ?)",
            (recipient_id, bot_msg_id, sender_id),
        )


def get_reply_target(recipient_id: int, bot_msg_id: int) -> Optional[int]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "SELECT sender_id FROM message_links WHERE recipient_id = ? AND bot_msg_id = ?",
            (recipient_id, bot_msg_id),
        )
        row = cur.fetchone()
        return int(row[0]) if row else None


def create_invite_code(role: str = "student") -> str:
    prefix = "TCH" if role == "teacher" else "SCH"
    code = f"{prefix}-{random.randint(1000, 9999)}"
    with sqlite3.connect(DB_PATH) as conn:
        while conn.execute("SELECT 1 FROM invite_codes WHERE code = ?", (code,)).fetchone():
            code = f"{prefix}-{random.randint(1000, 9999)}"
        conn.execute("INSERT INTO invite_codes (code, role) VALUES (?, ?)", (code, role))
    return code


def consume_invite_code(code: str, user_id: int) -> Optional[str]:
    clean = code.strip().upper()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "SELECT role FROM invite_codes WHERE code = ? AND used_by IS NULL",
            (clean,),
        )
        row = cur.fetchone()
        if not row:
            return None
        conn.execute("UPDATE invite_codes SET used_by = ? WHERE code = ?", (user_id, clean))
        return str(row[0])


def list_users_by_type(
    account_type: str,
    exclude_user_id: int,
    role_filter: Optional[str] = None,
) -> list[tuple[int, str, str, str, str, str]]:
    with sqlite3.connect(DB_PATH) as conn:
        if role_filter and role_filter != "ALL":
            return conn.execute(
                """
                SELECT user_id, full_name, role_or_class, account_type, work_hours, virtual_phone
                FROM users
                WHERE user_id != ? AND account_type = ? AND is_approved = 1 AND role_or_class = ?
                ORDER BY full_name
                """,
                (exclude_user_id, account_type, role_filter),
            ).fetchall()
        return conn.execute(
            """
            SELECT user_id, full_name, role_or_class, account_type, work_hours, virtual_phone
            FROM users
            WHERE user_id != ? AND account_type = ? AND is_approved = 1
            ORDER BY full_name
            """,
            (exclude_user_id, account_type),
        ).fetchall()


def list_student_classes(exclude_user_id: int) -> list[str]:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT role_or_class
            FROM users
            WHERE user_id != ? AND account_type = 'student' AND is_approved = 1
            ORDER BY role_or_class
            """,
            (exclude_user_id,),
        ).fetchall()
        return [r[0] for r in rows]


def search_users(
    query: str, exclude_user_id: int, account_type: Optional[str] = None
) -> list[tuple[int, str, str, str, str, str]]:
    q = query.strip().lower()
    if not q:
        return []
    with sqlite3.connect(DB_PATH) as conn:
        if account_type:
            rows = conn.execute(
                """
                SELECT user_id, full_name, role_or_class, account_type, work_hours, virtual_phone
                FROM users WHERE user_id != ? AND account_type = ? AND is_approved = 1
                """,
                (exclude_user_id, account_type),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT user_id, full_name, role_or_class, account_type, work_hours, virtual_phone
                FROM users WHERE user_id != ? AND account_type != 'admin' AND is_approved = 1
                """,
                (exclude_user_id,),
            ).fetchall()
    matches = [row for row in rows if q in row[1].lower() or q in row[2].lower()]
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
# КЛАВИАТУРЫ И ПАГИНАЦИЯ
# ==========================================
def main_menu_kb(user_id: int = 0) -> types.ReplyKeyboardMarkup:
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("👩‍🏫 Учителя", "👨‍🎓 Ученики")
    kb.row("🔍 Поиск по имени", "👤 Мой профиль")
    kb.row("🚫 Чёрный список", "ℹ️ О безопасности")
    if ADMIN_ID and user_id == ADMIN_ID:
        kb.row("🛡️ Админ-панель")
    return kb


def build_admin_panel_view() -> tuple[str, types.InlineKeyboardMarkup]:
    stats = get_admin_stats()
    text_msg = (
        "🛡️ <b>Админ-панель SafeSchool</b>\n\n"
        f"• 👨‍🎓 Учеников в базе: <b>{stats['students']}</b>\n"
        f"• 👩‍🏫 Учителей (одобрено): <b>{stats['teachers_ok']}</b>\n"
        f"• ⏳ Заявок учителей: <b>{stats['teachers_pending']}</b>\n"
        f"• 🎟 Активных одноразовых кодов: <b>{stats['active_codes']}</b>\n"
        f"• 🚫 Забанено в боте: <b>{stats['banned']}</b>\n\n"
        "<i>Ты скрыт из общих списков учеников и учителей, но можешь просматривать всех пользователей через меню и управлять доступом.</i>"
    )
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton(
            f"⏳ Заявки учителей ({stats['teachers_pending']})",
            callback_data="admin_pending",
        )
    )
    kb.add(types.InlineKeyboardButton("🎟 Создать одноразовый код", callback_data="admin_codes"))
    kb.add(
        types.InlineKeyboardButton(
            f"🚫 Бан-лист ({stats['banned']})",
            callback_data="admin_bans",
        )
    )
    kb.add(types.InlineKeyboardButton("🔄 Обновить", callback_data="admin_refresh"))
    return text_msg, kb


def cancel_kb() -> types.ReplyKeyboardMarkup:
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("❌ Отмена")
    return kb


def role_type_kb() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("👨‍🎓 Я ученик", callback_data="reg_role:student"),
        types.InlineKeyboardButton("👩‍🏫 Я учитель", callback_data="reg_role:teacher"),
    )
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
        types.InlineKeyboardButton("🚫 Заблокировать", callback_data=f"block:{sender_id}"),
        types.InlineKeyboardButton("⚠️ Пожаловаться", callback_data=f"report:{sender_id}"),
    )
    return kb


def build_teachers_page(exclude_user_id: int, page: int) -> tuple[str, types.InlineKeyboardMarkup]:
    teachers = list_users_by_type("teacher", exclude_user_id=exclude_user_id)
    if not teachers:
        return (
            "В разделе учителей пока никого нет. Когда учителя зарегистрируются, они появятся здесь вместе со временем приёма.",
            types.InlineKeyboardMarkup(),
        )
    total_pages = max(1, (len(teachers) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = max(0, min(page, total_pages - 1))
    chunk = teachers[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]

    kb = types.InlineKeyboardMarkup()
    lines = [f"<b>👩‍🏫 Раздел учителей</b> (стр. {page + 1}/{total_pages}, всего {len(teachers)}):\n"]
    for t_id, t_name, t_subj, _, t_hours, _ in chunk:
        hours_str = t_hours if t_hours else "время не указано"
        lines.append(f"• <b>{html.escape(t_name)}</b> — {html.escape(t_subj)}\n  🕒 <i>{html.escape(hours_str)}</i>")
        kb.add(
            types.InlineKeyboardButton(
                f"👩‍🏫 {t_name} ({t_subj} • {hours_str})",
                callback_data=f"select:{t_id}",
            )
        )
    nav: list[types.InlineKeyboardButton] = []
    if page > 0:
        nav.append(types.InlineKeyboardButton("⬅️ Назад", callback_data=f"teachers_page:{page - 1}"))
    if page + 1 < total_pages:
        nav.append(types.InlineKeyboardButton("➡️ Вперёд", callback_data=f"teachers_page:{page + 1}"))
    if nav:
        kb.row(*nav)
    return "\n".join(lines), kb


def build_students_page(
    exclude_user_id: int, class_filter: str, page: int
) -> tuple[str, types.InlineKeyboardMarkup]:
    students = list_users_by_type("student", exclude_user_id=exclude_user_id, role_filter=class_filter)
    kb = types.InlineKeyboardMarkup()
    if not students:
        kb.add(types.InlineKeyboardButton("🔙 К выбору класса", callback_data="students_classes"))
        return "В этом разделе пока никого нет.", kb

    total_pages = max(1, (len(students) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = max(0, min(page, total_pages - 1))
    chunk = students[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]

    for s_id, s_name, s_class, _, _, _ in chunk:
        kb.add(
            types.InlineKeyboardButton(
                f"👨‍🎓 {s_name} ({s_class})",
                callback_data=f"select:{s_id}",
            )
        )
    nav: list[types.InlineKeyboardButton] = []
    if page > 0:
        nav.append(
            types.InlineKeyboardButton("⬅️ Назад", callback_data=f"students_list:{class_filter}:{page - 1}")
        )
    if page + 1 < total_pages:
        nav.append(
            types.InlineKeyboardButton("➡️ Вперёд", callback_data=f"students_list:{class_filter}:{page + 1}")
        )
    if nav:
        kb.row(*nav)
    kb.add(types.InlineKeyboardButton("🔙 К выбору класса", callback_data="students_classes"))
    title = "Все ученики" if class_filter == "ALL" else f"Класс {html.escape(class_filter)}"
    return (
        f"<b>👨‍🎓 {title}</b> (стр. {page + 1}/{total_pages}, всего {len(students)}). Выбери, кому написать:",
        kb,
    )


# ==========================================
# КОМАНДЫ И РЕГИСТРАЦИЯ
# ==========================================
@bot.message_handler(commands=["myid"])
def handle_myid(message: types.Message) -> None:
    bot.send_message(
        message.chat.id,
        f"🆔 Твой Telegram ID: <code>{message.from_user.id}</code>\n"
        "Его можно указать в переменной <code>ADMIN_ID</code> на Render, чтобы заявки учителей и жалобы приходили тебе.",
    )


@bot.message_handler(commands=["newcode"])
def handle_newcode(message: types.Message) -> None:
    user_id = message.from_user.id
    if ADMIN_ID == 0:
        bot.send_message(
            message.chat.id,
            "Сначала добавь свой ID в переменную <code>ADMIN_ID</code> на Render (узнать ID можно командой /myid).",
        )
        return
    if user_id != ADMIN_ID:
        bot.send_message(message.chat.id, "⛔ Эта команда доступна только администратору.")
        return

    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("🎟️ Для ученика", callback_data="gen_code:student"),
        types.InlineKeyboardButton("🎟️ Для учителя", callback_data="gen_code:teacher"),
    )
    bot.send_message(
        message.chat.id,
        "Какой одноразовый инвайт-код создать?",
        reply_markup=kb,
    )


def ensure_active_user(message: types.Message) -> bool:
    user_id = message.from_user.id
    if is_banned(user_id):
        bot.send_message(
            message.chat.id,
            "🚫 Ваш доступ к боту ограничен администратором.",
            reply_markup=types.ReplyKeyboardRemove(),
        )
        return False
    if not get_user(user_id):
        handle_start(message)
        return False
    if not is_user_approved(user_id):
        bot.send_message(
            message.chat.id,
            "⏳ Твоя заявка на роль учителя ещё проверяется администратором. Как только её одобрят, придёт уведомление.",
            reply_markup=types.ReplyKeyboardRemove(),
        )
        return False
    return True


@bot.message_handler(commands=["start"])
def handle_start(message: types.Message) -> None:
    user_id = message.from_user.id
    user_states.pop(user_id, None)

    if is_banned(user_id):
        bot.send_message(
            message.chat.id,
            "🚫 Ваш доступ к боту ограничен администратором.",
            reply_markup=types.ReplyKeyboardRemove(),
        )
        return

    user = get_user(user_id)
    if user:
        if not is_user_approved(user_id):
            bot.send_message(
                message.chat.id,
                "⏳ Твоя заявка на роль учителя отправлена и ждёт одобрения администратором.",
                reply_markup=types.ReplyKeyboardRemove(),
            )
            return
        _, full_name, role, acc_type, work_hours, vphone = user
        if acc_type == "admin":
            role_badge = "🛡️ Администратор"
        elif acc_type == "teacher":
            role_badge = "👩‍🏫 Учитель"
        else:
            role_badge = "👨‍🎓 Ученик"
        extra = f"\n🕒 Время приёма: <b>{html.escape(work_hours)}</b>" if work_hours else ""
        bot.send_message(
            message.chat.id,
            f"С возвращением, <b>{html.escape(full_name)}</b> ({role_badge} • {html.escape(role)})!"
            f"{extra}\nТвой номер-маска: <code>{html.escape(vphone)}</code>",
            reply_markup=main_menu_kb(user_id),
        )
        return

    if ADMIN_ID and user_id == ADMIN_ID:
        admin_name = (message.from_user.full_name or "Администратор").strip() or "Администратор"
        vphone = generate_virtual_phone()
        save_user(user_id, admin_name, "Администратор", "admin", "", vphone, is_approved=1)
        bot.send_message(
            message.chat.id,
            f"👑 Привет, <b>{html.escape(admin_name)}</b>! Ты автоматически вошёл как <b>Администратор</b>.\n\n"
            "• Тебя нет в общих списках учеников и учителей.\n"
            "• Внизу появилась кнопка <b>🛡️ Админ-панель</b> для статистики, заявок, кодов и бан-листа.",
            reply_markup=main_menu_kb(user_id),
        )
        return

    if SCHOOL_INVITE_CODE:
        user_states[user_id] = {"step": "wait_invite"}
        bot.send_message(
            message.chat.id,
            "Привет! Это школьный бот для безопасного общения.\n"
            "Твой номер телефона и @username скрыты от других пользователей.\n\n"
            "🔐 Введи <b>код школы</b> или одноразовый инвайт-код:",
            reply_markup=types.ReplyKeyboardRemove(),
        )
    else:
        user_states[user_id] = {"step": "wait_account_type"}
        bot.send_message(
            message.chat.id,
            "Привет! Выбери свой раздел для регистрации:",
            reply_markup=role_type_kb(),
        )


@bot.message_handler(func=lambda m: m.text == "❌ Отмена")
def handle_cancel(message: types.Message) -> None:
    user_states.pop(message.from_user.id, None)
    if get_user(message.from_user.id):
        bot.send_message(message.chat.id, "Действие отменено.", reply_markup=main_menu_kb(message.from_user.id))
    else:
        bot.send_message(message.chat.id, "Нажми /start, чтобы начать регистрацию.")


# ==========================================
# РАЗДЕЛЫ: УЧИТЕЛЯ, УЧЕНИКИ, ПОИСК, ПРОФИЛЬ
# ==========================================
@bot.message_handler(func=lambda m: m.text == "👩‍🏫 Учителя")
def handle_teachers_section(message: types.Message) -> None:
    if not ensure_active_user(message):
        return
    text_msg, kb = build_teachers_page(message.from_user.id, page=0)
    bot.send_message(message.chat.id, text_msg, reply_markup=kb if kb.keyboard else main_menu_kb(message.from_user.id))


@bot.message_handler(func=lambda m: m.text == "👨‍🎓 Ученики")
def handle_students_section(message: types.Message) -> None:
    user_id = message.from_user.id
    if not ensure_active_user(message):
        return

    classes = list_student_classes(exclude_user_id=user_id)
    if not classes:
        bot.send_message(message.chat.id, "В разделе учеников пока никого нет.", reply_markup=main_menu_kb(user_id))
        return

    if len(classes) == 1:
        text_msg, kb = build_students_page(user_id, "ALL", page=0)
        bot.send_message(message.chat.id, text_msg, reply_markup=kb)
        return

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("👥 Все ученики", callback_data="students_list:ALL:0"))
    row: list[types.InlineKeyboardButton] = []
    for cls in classes[:24]:
        row.append(types.InlineKeyboardButton(f"🏫 {cls}", callback_data=f"students_list:{cls}:0"))
        if len(row) == 3:
            kb.row(*row)
            row = []
    if row:
        kb.row(*row)
    bot.send_message(
        message.chat.id,
        "<b>👨‍🎓 Выбери класс</b> или посмотри всех учеников:",
        reply_markup=kb,
    )


@bot.message_handler(func=lambda m: m.text == "🔍 Поиск по имени")
def handle_search_button(message: types.Message) -> None:
    user_id = message.from_user.id
    if not ensure_active_user(message):
        return

    user_states[user_id] = {"step": "wait_search"}
    bot.send_message(
        message.chat.id,
        "Введи <b>имя, фамилию, класс или предмет</b> (например: <i>Артём</i>, <i>9А</i> или <i>Физика</i>):",
        reply_markup=cancel_kb(),
    )


@bot.message_handler(func=lambda m: m.text == "👤 Мой профиль")
def handle_profile(message: types.Message) -> None:
    if not ensure_active_user(message):
        return
    user = get_user(message.from_user.id)

    _, full_name, role, acc_type, work_hours, vphone = user
    if acc_type == "admin":
        role_label = "🛡️ Администратор (скрыт из списков)"
        field_label = "Статус"
    elif acc_type == "teacher":
        role_label = "👩‍🏫 Учитель"
        field_label = "Предмет"
    else:
        role_label = "👨‍🎓 Ученик"
        field_label = "Класс"
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✏️ Изменить данные / роль", callback_data="edit_profile"))
    if acc_type == "teacher":
        kb.add(types.InlineKeyboardButton("🕒 Изменить время приёма", callback_data="edit_hours"))
    kb.add(types.InlineKeyboardButton("🌍 Сменить страну-маску", callback_data="search_country"))
    kb.add(types.InlineKeyboardButton("🗑️ Удалить мой профиль", callback_data="delete_me"))

    hours_line = f"\n• Время приёма: <b>{html.escape(work_hours)}</b>" if acc_type == "teacher" else ""
    bot.send_message(
        message.chat.id,
        f"<b>Твой профиль в базе:</b>\n"
        f"• Раздел: {role_label}\n"
        f"• Имя и фамилия: {html.escape(full_name)}\n"
        f"• {field_label}: {html.escape(role)}"
        f"{hours_line}\n"
        f"• Виртуальный номер-маска: <b>{html.escape(vphone)}</b>\n\n"
        "Другие пользователи видят только эти данные. "
        "Твой реальный @username и телефон скрыты.",
        reply_markup=kb,
    )


@bot.message_handler(func=lambda m: m.text == "🛡️ Админ-панель")
def handle_admin_panel(message: types.Message) -> None:
    user_id = message.from_user.id
    if not (ADMIN_ID and user_id == ADMIN_ID):
        bot.send_message(message.chat.id, "⛔ Доступно только администратору.", reply_markup=main_menu_kb(user_id))
        return
    text_msg, kb = build_admin_panel_view()
    bot.send_message(message.chat.id, text_msg, reply_markup=kb)


@bot.message_handler(func=lambda m: m.text == "🚫 Чёрный список")
def handle_blacklist(message: types.Message) -> None:
    user_id = message.from_user.id
    if not ensure_active_user(message):
        return

    blocked = get_blocked_users(user_id)
    if not blocked:
        bot.send_message(message.chat.id, "Твой чёрный список пуст.", reply_markup=main_menu_kb(user_id))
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
        "1. Ученики и учителя разделены по своим разделам; роль учителя защищена отдельным кодом и проверкой администратора.\n"
        "2. Бот никогда не показывает твой реальный телефон и @username (только виртуальный номер-маску).\n"
        "3. При пересылке фото и изображений бот автоматически вырезает EXIF-метаданные и геолокацию.\n"
        "4. Ответить можно свайпом или кнопкой; открыть свой аккаунт можно только вручную.\n"
        "5. Любого спамера можно заблокировать или отправить жалобу администратору.",
        reply_markup=main_menu_kb(message.from_user.id),
    )


# ==========================================
# INLINE-КНОПКИ
# ==========================================
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call: types.CallbackQuery) -> None:
    user_id = call.from_user.id
    data = call.data or ""

    if data.startswith("gen_code:"):
        if not ADMIN_ID or user_id != ADMIN_ID:
            bot.answer_callback_query(call.id, "Только для администратора.", show_alert=True)
            return
        role = data.split(":", 1)[1]
        code = create_invite_code(role)
        bot.answer_callback_query(call.id, "Код создан!")
        role_txt = "учителя" if role == "teacher" else "ученика"
        bot.edit_message_text(
            f"🎟️ Одноразовый код для {role_txt}: <code>{code}</code>\n"
            "Он автоматически станет недействительным после первого использования.",
            call.message.chat.id,
            call.message.message_id,
        )
        return

    if data.startswith("teachers_page:"):
        page = int(data.split(":", 1)[1])
        text_msg, kb = build_teachers_page(user_id, page)
        bot.answer_callback_query(call.id)
        bot.edit_message_text(text_msg, call.message.chat.id, call.message.message_id, reply_markup=kb)
        return

    if data == "students_classes":
        classes = list_student_classes(exclude_user_id=user_id)
        bot.answer_callback_query(call.id)
        if not classes:
            bot.edit_message_text("В разделе учеников пока никого нет.", call.message.chat.id, call.message.message_id)
            return
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("👥 Все ученики", callback_data="students_list:ALL:0"))
        row: list[types.InlineKeyboardButton] = []
        for cls in classes[:24]:
            row.append(types.InlineKeyboardButton(f"🏫 {cls}", callback_data=f"students_list:{cls}:0"))
            if len(row) == 3:
                kb.row(*row)
                row = []
        if row:
            kb.row(*row)
        bot.edit_message_text(
            "<b>👨‍🎓 Выбери класс</b> или посмотри всех учеников:",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=kb,
        )
        return

    if data.startswith("students_list:"):
        _, class_filter, page_str = data.split(":", 2)
        text_msg, kb = build_students_page(user_id, class_filter, int(page_str))
        bot.answer_callback_query(call.id)
        bot.edit_message_text(text_msg, call.message.chat.id, call.message.message_id, reply_markup=kb)
        return

    if data.startswith("reg_role:"):
        acc_type = data.split(":", 1)[1]
        bot.answer_callback_query(call.id)
        if acc_type == "teacher" and TEACHER_INVITE_CODE and user_id != ADMIN_ID:
            user_states[user_id] = {"step": "wait_teacher_code"}
            kb = types.InlineKeyboardMarkup()
            kb.add(types.InlineKeyboardButton("👨‍🎓 Я ученик (вернуться)", callback_data="reg_role:student"))
            bot.send_message(
                call.message.chat.id,
                "🔐 Для регистрации в разделе учителей введи специальный <b>код учителя</b>:",
                reply_markup=kb,
            )
            return

        user_states[user_id] = {"step": "wait_name", "account_type": acc_type}
        label = "учителя" if acc_type == "teacher" else "ученика"
        bot.send_message(
            call.message.chat.id,
            f"Регистрация {label}. Напиши свои <b>Имя и Фамилию</b>:",
            reply_markup=cancel_kb() if get_user(user_id) else types.ReplyKeyboardRemove(),
        )
        return

    if data.startswith("approve_teacher:"):
        if ADMIN_ID and user_id != ADMIN_ID:
            bot.answer_callback_query(call.id, "Только администратор может одобрять заявки.", show_alert=True)
            return
        target_id = int(data.split(":", 1)[1])
        target = get_user(target_id)
        if not target:
            bot.answer_callback_query(call.id, "Заявка уже неактуальна.")
            return
        set_user_approved(target_id, 1)
        bot.answer_callback_query(call.id, "Учитель одобрен!")
        bot.edit_message_text(
            f"✅ Учитель <b>{html.escape(target[1])}</b> ({html.escape(target[2])}) одобрен.",
            call.message.chat.id,
            call.message.message_id,
        )
        try:
            bot.send_message(
                target_id,
                "🎉 Ваша заявка одобрена администратором! Теперь вы в разделе <b>👩‍🏫 Учителя</b>.",
                reply_markup=main_menu_kb(target_id),
            )
            bot.send_message(
                target_id,
                "Хотите выбрать другую страну для маскировки?",
                reply_markup=country_choice_kb(),
            )
        except Exception:
            pass
        return

    if data.startswith("reject_teacher:"):
        if ADMIN_ID and user_id != ADMIN_ID:
            bot.answer_callback_query(call.id, "Только администратор может отклонять заявки.", show_alert=True)
            return
        target_id = int(data.split(":", 1)[1])
        target = get_user(target_id)
        delete_user(target_id)
        bot.answer_callback_query(call.id, "Заявка отклонена.")
        name_txt = html.escape(target[1]) if target else str(target_id)
        bot.edit_message_text(
            f"❌ Заявка <b>{name_txt}</b> отклонена и удалена.",
            call.message.chat.id,
            call.message.message_id,
        )
        try:
            bot.send_message(
                target_id,
                "❌ Заявка на роль учителя отклонена администратором. Нажми /start, чтобы зарегистрироваться как ученик.",
                reply_markup=types.ReplyKeyboardRemove(),
            )
        except Exception:
            pass
        return

    if data.startswith("report:"):
        target_id = int(data.split(":", 1)[1])
        reporter = get_user(user_id)
        target = get_user(target_id)
        bot.answer_callback_query(call.id, "Жалоба отправлена администратору.", show_alert=True)
        if ADMIN_ID:
            rep_name = html.escape(reporter[1]) if reporter else f"ID {user_id}"
            tgt_name = f"{html.escape(target[1])} ({html.escape(target[2])})" if target else f"ID {target_id}"
            msg_preview = html.escape((call.message.text or call.message.caption or "")[:350])
            admin_kb = types.InlineKeyboardMarkup()
            admin_kb.row(
                types.InlineKeyboardButton("🚫 Забанить в боте", callback_data=f"admin_ban:{target_id}"),
                types.InlineKeyboardButton("✅ Оставить", callback_data="dismiss_report"),
            )
            try:
                bot.send_message(
                    ADMIN_ID,
                    f"⚠️ <b>Жалоба на пользователя</b>\n"
                    f"• От кого: {rep_name} (<code>{user_id}</code>)\n"
                    f"• На кого: <b>{tgt_name}</b> (<code>{target_id}</code>)\n\n"
                    f"<i>Текст сообщения:</i>\n{msg_preview}",
                    reply_markup=admin_kb,
                )
            except Exception:
                pass
        return

    if data == "admin_refresh":
        if not (ADMIN_ID and user_id == ADMIN_ID):
            bot.answer_callback_query(call.id, "Только для администратора.", show_alert=True)
            return
        text_msg, kb = build_admin_panel_view()
        bot.answer_callback_query(call.id, "Обновлено")
        bot.edit_message_text(text_msg, call.message.chat.id, call.message.message_id, reply_markup=kb)
        return

    if data == "admin_codes":
        if not (ADMIN_ID and user_id == ADMIN_ID):
            bot.answer_callback_query(call.id, "Только для администратора.", show_alert=True)
            return
        kb = types.InlineKeyboardMarkup()
        kb.row(
            types.InlineKeyboardButton("🎟️ Для ученика", callback_data="gen_code:student"),
            types.InlineKeyboardButton("🎟️ Для учителя", callback_data="gen_code:teacher"),
        )
        kb.add(types.InlineKeyboardButton("⬅️ Назад в панель", callback_data="admin_refresh"))
        bot.answer_callback_query(call.id)
        bot.edit_message_text(
            "Какой одноразовый инвайт-код создать?",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=kb,
        )
        return

    if data == "admin_pending":
        if not (ADMIN_ID and user_id == ADMIN_ID):
            bot.answer_callback_query(call.id, "Только для администратора.", show_alert=True)
            return
        pending = get_pending_teachers()
        kb = types.InlineKeyboardMarkup()
        if not pending:
            kb.add(types.InlineKeyboardButton("⬅️ Назад в панель", callback_data="admin_refresh"))
            bot.answer_callback_query(call.id)
            bot.edit_message_text(
                "⏳ Ожидающих заявок учителей сейчас нет.",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=kb,
            )
            return
        lines = ["⏳ <b>Заявки учителей на одобрение:</b>\n"]
        for t_id, t_name, t_subj, t_hours in pending[:10]:
            lines.append(f"• <b>{html.escape(t_name)}</b> ({html.escape(t_subj)}, {html.escape(t_hours)})")
            kb.row(
                types.InlineKeyboardButton(f"✅ {t_name[:14]}", callback_data=f"approve_teacher:{t_id}"),
                types.InlineKeyboardButton(f"❌ {t_name[:14]}", callback_data=f"reject_teacher:{t_id}"),
            )
        kb.add(types.InlineKeyboardButton("⬅️ Назад в панель", callback_data="admin_refresh"))
        bot.answer_callback_query(call.id)
        bot.edit_message_text("\n".join(lines), call.message.chat.id, call.message.message_id, reply_markup=kb)
        return

    if data == "admin_bans":
        if not (ADMIN_ID and user_id == ADMIN_ID):
            bot.answer_callback_query(call.id, "Только для администратора.", show_alert=True)
            return
        bans = get_banned_list()
        kb = types.InlineKeyboardMarkup()
        if not bans:
            kb.add(types.InlineKeyboardButton("⬅️ Назад в панель", callback_data="admin_refresh"))
            bot.answer_callback_query(call.id)
            bot.edit_message_text(
                "🚫 Список забаненных пуст.",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=kb,
            )
            return
        lines = ["🚫 <b>Забаненные пользователи:</b>\n"]
        for b_id, b_reason in bans[:15]:
            reason_txt = html.escape(b_reason or "Без причины")
            lines.append(f"• <code>{b_id}</code> — {reason_txt}")
            kb.add(types.InlineKeyboardButton(f"🔓 Разбанить {b_id}", callback_data=f"admin_unban:{b_id}"))
        kb.add(types.InlineKeyboardButton("⬅️ Назад в панель", callback_data="admin_refresh"))
        bot.answer_callback_query(call.id)
        bot.edit_message_text("\n".join(lines), call.message.chat.id, call.message.message_id, reply_markup=kb)
        return

    if data.startswith("admin_unban:"):
        if not (ADMIN_ID and user_id == ADMIN_ID):
            bot.answer_callback_query(call.id, "Только для администратора.", show_alert=True)
            return
        target_id = int(data.split(":", 1)[1])
        unban_user(target_id)
        bot.answer_callback_query(call.id, "Пользователь разбанен.")
        bans = get_banned_list()
        kb = types.InlineKeyboardMarkup()
        if not bans:
            kb.add(types.InlineKeyboardButton("⬅️ Назад в панель", callback_data="admin_refresh"))
            bot.edit_message_text(
                "🚫 Список забаненных пуст.",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=kb,
            )
            return
        lines = ["🚫 <b>Забаненные пользователи:</b>\n"]
        for b_id, b_reason in bans[:15]:
            lines.append(f"• <code>{b_id}</code> — {html.escape(b_reason or 'Без причины')}")
            kb.add(types.InlineKeyboardButton(f"🔓 Разбанить {b_id}", callback_data=f"admin_unban:{b_id}"))
        kb.add(types.InlineKeyboardButton("⬅️ Назад в панель", callback_data="admin_refresh"))
        bot.edit_message_text("\n".join(lines), call.message.chat.id, call.message.message_id, reply_markup=kb)
        return

    if data.startswith("admin_ban:"):
        if ADMIN_ID and user_id != ADMIN_ID:
            bot.answer_callback_query(call.id, "Только для администратора.", show_alert=True)
            return
        target_id = int(data.split(":", 1)[1])
        ban_user(target_id, "Жалоба от пользователя")
        bot.answer_callback_query(call.id, "Пользователь заблокирован в боте.")
        bot.edit_message_text(
            f"🚫 Пользователь <code>{target_id}</code> забанен и удалён из списков.",
            call.message.chat.id,
            call.message.message_id,
        )
        return

    if data == "dismiss_report":
        bot.answer_callback_query(call.id, "Жалоба закрыта.")
        bot.edit_message_text(
            "✅ Жалоба рассмотрена (без блокировки).",
            call.message.chat.id,
            call.message.message_id,
        )
        return

    if data == "edit_profile":
        user_states[user_id] = {"step": "wait_account_type"}
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            "Выбери свой раздел:",
            reply_markup=role_type_kb(),
        )
        return

    if data == "delete_me":
        delete_user(user_id)
        bot.answer_callback_query(call.id, "Профиль удалён из базы.")
        bot.send_message(
            call.message.chat.id,
            "🗑️ Твой профиль полностью удалён из списка. Чтобы вернуться позже, нажми /start.",
            reply_markup=types.ReplyKeyboardRemove(),
        )
        return

    if data == "edit_hours":
        user_states[user_id] = {"step": "wait_edit_hours"}
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            "🕒 Введи новое <b>время приёма</b> (например: <i>Пн–Пт 14:00–17:00</i>):",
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
            reply_markup=main_menu_kb(user_id),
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

        _, target_name, target_role, target_type, target_hours, _ = target
        user_states[user_id] = {"step": "wait_msg_text", "target_id": target_id}
        bot.answer_callback_query(call.id)
        hours_hint = (
            f"\n🕒 Время приёма учителя: <b>{html.escape(target_hours)}</b>"
            if target_type == "teacher" and target_hours
            else ""
        )
        bot.send_message(
            call.message.chat.id,
            f"Напиши сообщение (или отправь фото, файл, ГС или кружок) для <b>{html.escape(target_name)}</b> ({html.escape(target_role)}):"
            f"{hours_hint}\n<i>Твой реальный @username останется скрытым, а метаданные фото будут очищены.</i>",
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

        _, my_name, my_role, _, _, _ = me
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
# ДОСТАВКА СООБЩЕНИЙ, ФОТО И ДОКУМЕНТОВ
# ==========================================
def deliver_content(message: types.Message, target_id: int) -> None:
    user_id = message.from_user.id
    now = time.time()
    if now - last_message_time.get(user_id, 0) < SPAM_COOLDOWN_SEC:
        bot.send_message(
            message.chat.id,
            f"⏳ Не так быстро! Подожди {SPAM_COOLDOWN_SEC} сек. перед следующим сообщением.",
        )
        return

    sender = get_user(user_id)
    if not sender or not is_user_approved(user_id):
        ensure_active_user(message)
        return

    if is_blocked(target_id, user_id):
        user_states.pop(user_id, None)
        bot.send_message(
            message.chat.id,
            "Этот пользователь заблокировал получение сообщений от тебя.",
            reply_markup=main_menu_kb(user_id),
        )
        return

    _, sender_name, sender_role, sender_type, _, sender_vphone = sender
    if sender_type == "admin":
        sender_icon = "🛡️"
    elif sender_type == "teacher":
        sender_icon = "👩‍🏫"
    else:
        sender_icon = "👨‍🎓"
    header = (
        f"📩 <b>Новое сообщение</b>\n"
        f"От: {sender_icon} <b>{html.escape(sender_name)}</b> ({html.escape(sender_role)})\n"
        f"Маска: <code>{html.escape(sender_vphone)}</code>"
    )
    kb = incoming_message_kb(user_id)

    try:
        if message.content_type == "text":
            sent = bot.send_message(
                target_id,
                f"{header}\n\n{html.escape((message.text or '').strip())}",
                reply_markup=kb,
            )
            extra_note = ""
        elif message.content_type == "photo":
            file_info = bot.get_file(message.photo[-1].file_id)
            raw_bytes = bot.download_file(file_info.file_path)
            clean_bytes, _ = strip_image_metadata(raw_bytes)
            bio = io.BytesIO(clean_bytes)
            bio.name = "photo.jpg"
            cap = (message.caption or "").strip()
            cap_text = f"\n\n{html.escape(cap)}" if cap else ""
            sent = bot.send_photo(
                target_id,
                bio,
                caption=f"{header}{cap_text}\n\n🛡️ <i>EXIF-метаданные очищены</i>",
                reply_markup=kb,
            )
            extra_note = " Метаданные фото очищены."
        elif message.content_type == "document":
            doc = message.document
            if doc.file_size and doc.file_size > 15 * 1024 * 1024:
                bot.send_message(message.chat.id, "Файл слишком большой (максимум 15 МБ).")
                return
            file_info = bot.get_file(doc.file_id)
            raw_bytes = bot.download_file(file_info.file_path)
            clean_bytes, stripped = strip_image_metadata(raw_bytes)
            bio = io.BytesIO(clean_bytes)
            bio.name = doc.file_name or "file"
            cap = (message.caption or "").strip()
            cap_text = f"\n\n{html.escape(cap)}" if cap else ""
            meta_tag = "\n\n🛡️ <i>Метаданные очищены</i>" if stripped else ""
            sent = bot.send_document(
                target_id,
                bio,
                caption=f"{header}{cap_text}{meta_tag}",
                reply_markup=kb,
            )
            extra_note = " Метаданные очищены." if stripped else ""
        elif message.content_type == "voice":
            sent = bot.send_voice(
                target_id,
                message.voice.file_id,
                caption=f"{header}\n\n🎤 <i>Голосовое сообщение</i>",
                reply_markup=kb,
            )
            extra_note = ""
        elif message.content_type == "video_note":
            header_msg = bot.send_message(
                target_id,
                f"{header}\n\n🎥 <i>Видео-кружок ниже:</i>",
            )
            save_message_link(target_id, header_msg.message_id, user_id)
            sent = bot.send_video_note(
                target_id,
                message.video_note.file_id,
                reply_markup=kb,
            )
            extra_note = ""
        else:
            bot.send_message(message.chat.id, "Можно отправлять текст, фото, файлы, голосовые и видео-кружки.")
            return

        save_message_link(target_id, sent.message_id, user_id)
        last_message_time[user_id] = now
        user_states.pop(user_id, None)
        bot.send_message(
            message.chat.id,
            f"✅ Отправлено! Твой реальный аккаунт остался скрытым.{extra_note}\n"
            "<i>Подсказка: собеседник может ответить тебе обычным свайпом по сообщению.</i>",
            reply_markup=main_menu_kb(user_id),
        )
    except telebot.apihelper.ApiTelegramException as e:
        user_states.pop(user_id, None)
        if e.error_code == 403:
            delete_user(target_id)
        bot.send_message(
            message.chat.id,
            "Пользователь удалил или остановил бота — его профиль убран из списка.",
            reply_markup=main_menu_kb(user_id),
        )
    except Exception:
        user_states.pop(user_id, None)
        bot.send_message(
            message.chat.id,
            "Не удалось доставить сообщение.",
            reply_markup=main_menu_kb(user_id),
        )


def resolve_swipe_target(message: types.Message) -> Optional[int]:
    if not message.reply_to_message:
        return None
    return get_reply_target(message.from_user.id, message.reply_to_message.message_id)


@bot.message_handler(content_types=["photo", "document", "voice", "video_note"])
def handle_media_messages(message: types.Message) -> None:
    user_id = message.from_user.id
    state = user_states.get(user_id)
    if state and state.get("step") == "wait_msg_text":
        deliver_content(message, state["target_id"])
        return

    swipe_target = resolve_swipe_target(message)
    if swipe_target:
        deliver_content(message, swipe_target)
        return

    if ensure_active_user(message):
        bot.send_message(
            message.chat.id,
            "Чтобы отправить фото, файл, ГС или кружок, сначала выбери получателя (или свайпни входящее сообщение для ответа).",
            reply_markup=main_menu_kb(user_id),
        )


# ==========================================
# ПОШАГОВЫЙ ВВОД
# ==========================================
@bot.message_handler(content_types=["text"])
def handle_text_steps(message: types.Message) -> None:
    user_id = message.from_user.id
    text = (message.text or "").strip()
    state = user_states.get(user_id)

    if not state:
        swipe_target = resolve_swipe_target(message)
        if swipe_target:
            deliver_content(message, swipe_target)
            return
        if not ensure_active_user(message):
            return
        bot.send_message(
            message.chat.id,
            "Выбери действие на клавиатуре ниже (или свайпни любое входящее сообщение, чтобы ответить).",
            reply_markup=main_menu_kb(user_id),
        )
        return

    step = state.get("step")

    if step == "wait_invite":
        if text == SCHOOL_INVITE_CODE:
            user_states[user_id] = {"step": "wait_account_type"}
            bot.send_message(
                message.chat.id,
                "✅ Код принят!\nТеперь выбери свой раздел:",
                reply_markup=role_type_kb(),
            )
            return
        one_time_role = consume_invite_code(text, user_id)
        if one_time_role == "teacher":
            user_states[user_id] = {"step": "wait_name", "account_type": "teacher"}
            bot.send_message(
                message.chat.id,
                "✅ Одноразовый код учителя принят!\nРегистрация учителя. Напиши свои <b>Имя и Фамилию</b>:",
                reply_markup=types.ReplyKeyboardRemove(),
            )
            return
        if one_time_role == "student":
            user_states[user_id] = {"step": "wait_name", "account_type": "student"}
            bot.send_message(
                message.chat.id,
                "✅ Одноразовый код ученика принят!\nНапиши свои <b>Имя и Фамилию</b>:",
                reply_markup=types.ReplyKeyboardRemove(),
            )
            return
        bot.send_message(message.chat.id, "❌ Неверный или уже использованный код. Попробуй ещё раз:")
        return

    if step == "wait_account_type":
        bot.send_message(
            message.chat.id,
            "Нажми на одну из кнопок ниже (Ученик или Учитель):",
            reply_markup=role_type_kb(),
        )
        return

    if step == "wait_teacher_code":
        if text == TEACHER_INVITE_CODE:
            user_states[user_id] = {"step": "wait_name", "account_type": "teacher"}
            bot.send_message(
                message.chat.id,
                "✅ Код учителя принят!\nРегистрация учителя. Напиши свои <b>Имя и Фамилию</b>:",
                reply_markup=cancel_kb() if get_user(user_id) else types.ReplyKeyboardRemove(),
            )
        else:
            kb = types.InlineKeyboardMarkup()
            kb.add(types.InlineKeyboardButton("👨‍🎓 Я ученик (вернуться)", callback_data="reg_role:student"))
            bot.send_message(
                message.chat.id,
                "❌ Неверный код учителя. Попробуй ещё раз или перейди в раздел учеников:",
                reply_markup=kb,
            )
        return

    if step == "wait_name":
        if len(text) < 3 or len(text) > 60:
            bot.send_message(message.chat.id, "Введи корректные Имя и Фамилию (от 3 до 60 символов):")
            return
        acc_type = state.get("account_type", "student")
        user_states[user_id] = {"step": "wait_role", "full_name": text, "account_type": acc_type}
        if acc_type == "teacher":
            bot.send_message(
                message.chat.id,
                "Отлично! Укажи свой <b>предмет</b> (например: <i>Учитель физики</i>):",
            )
        else:
            bot.send_message(
                message.chat.id,
                "Отлично! Укажи свой <b>класс</b> (например: <i>9Б</i>):",
            )
        return

    if step == "wait_role":
        if len(text) < 2 or len(text) > 40:
            bot.send_message(message.chat.id, "Укажи корректное значение (от 2 до 40 символов):")
            return
        acc_type = state.get("account_type", "student")
        if acc_type == "teacher":
            user_states[user_id] = {
                "step": "wait_teacher_hours",
                "full_name": state["full_name"],
                "account_type": "teacher",
                "role_or_class": text,
            }
            bot.send_message(
                message.chat.id,
                "🕒 Укажи <b>удобное время приёма</b>, когда ученики могут тебе писать (например: <i>Пн–Пт 14:00–17:00</i>):",
            )
            return

        full_name = state["full_name"]
        existing = get_user(user_id)
        vphone = existing[5] if (existing and existing[5]) else generate_virtual_phone()
        save_user(user_id, full_name, text, "student", "", vphone)
        user_states.pop(user_id, None)
        bot.send_message(
            message.chat.id,
            f"✅ Готово! Ты в разделе <b>👨‍🎓 Ученики</b> как <b>{html.escape(full_name)}</b> ({html.escape(text)}).\n"
            f"Твой виртуальный номер-маска: <b>{html.escape(vphone)}</b>",
            reply_markup=main_menu_kb(user_id),
        )
        bot.send_message(
            message.chat.id,
            "Хочешь выбрать другую страну для маскировки?",
            reply_markup=country_choice_kb(),
        )
        return

    if step == "wait_teacher_hours":
        if len(text) < 3 or len(text) > 60:
            bot.send_message(message.chat.id, "Укажи время приёма (от 3 до 60 символов, например: <i>Пн–Пт 14:00–17:00</i>):")
            return
        full_name = state["full_name"]
        role_or_class = state["role_or_class"]
        existing = get_user(user_id)
        vphone = existing[5] if (existing and existing[5]) else generate_virtual_phone()
        needs_admin = ADMIN_ID != 0 and user_id != ADMIN_ID
        save_user(
            user_id,
            full_name,
            role_or_class,
            "teacher",
            text,
            vphone,
            is_approved=0 if needs_admin else 1,
        )
        user_states.pop(user_id, None)

        if needs_admin:
            admin_kb = types.InlineKeyboardMarkup()
            admin_kb.row(
                types.InlineKeyboardButton("✅ Одобрить", callback_data=f"approve_teacher:{user_id}"),
                types.InlineKeyboardButton("❌ Отклонить", callback_data=f"reject_teacher:{user_id}"),
            )
            uname = f"@{html.escape(message.from_user.username)}" if message.from_user.username else f"ID {user_id}"
            try:
                bot.send_message(
                    ADMIN_ID,
                    f"📝 <b>Новая заявка на роль учителя</b>\n"
                    f"• Имя: <b>{html.escape(full_name)}</b>\n"
                    f"• Предмет: {html.escape(role_or_class)}\n"
                    f"• Время приёма: {html.escape(text)}\n"
                    f"• Telegram: {uname}",
                    reply_markup=admin_kb,
                )
            except Exception:
                pass
            bot.send_message(
                message.chat.id,
                "⏳ <b>Заявка отправлена администратору!</b>\n"
                "Как только администратор подтвердит роль учителя, вы появитесь в списке и получите уведомление.",
                reply_markup=types.ReplyKeyboardRemove(),
            )
            return

        bot.send_message(
            message.chat.id,
            f"✅ Готово! Вы в разделе <b>👩‍🏫 Учителя</b> как <b>{html.escape(full_name)}</b> ({html.escape(role_or_class)}).\n"
            f"🕒 Время приёма: <b>{html.escape(text)}</b>\n"
            f"Виртуальный номер-маска: <b>{html.escape(vphone)}</b>",
            reply_markup=main_menu_kb(message.from_user.id),
        )
        bot.send_message(
            message.chat.id,
            "Хотите выбрать другую страну для маскировки?",
            reply_markup=country_choice_kb(),
        )
        return

    if step == "wait_edit_hours":
        if len(text) < 3 or len(text) > 60:
            bot.send_message(message.chat.id, "Укажи корректное время приёма (от 3 до 60 символов):")
            return
        update_work_hours(user_id, text)
        user_states.pop(user_id, None)
        bot.send_message(
            message.chat.id,
            f"✅ Время приёма обновлено: <b>{html.escape(text)}</b>",
            reply_markup=main_menu_kb(user_id),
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
                "Никого не нашлось. Попробуй ввести только имя, класс или предмет.",
                reply_markup=main_menu_kb(user_id),
            )
            return

        kb = types.InlineKeyboardMarkup()
        for r_id, r_name, r_role, r_type, r_hours, _ in results:
            icon = "👩‍🏫" if r_type == "teacher" else "👨‍🎓"
            hours_tag = f" • 🕒 {r_hours}" if (r_type == "teacher" and r_hours) else ""
            kb.add(
                types.InlineKeyboardButton(
                    f"{icon} {r_name} ({r_role}{hours_tag})",
                    callback_data=f"select:{r_id}",
                )
            )
        bot.send_message(
            message.chat.id,
            f"Найдено пользователей: <b>{len(results)}</b>. Выбери, кому написать:",
            reply_markup=kb,
        )
        bot.send_message(message.chat.id, "Или выбери действие в меню:", reply_markup=main_menu_kb(message.from_user.id))
        return

    if step == "wait_msg_text":
        deliver_content(message, state["target_id"])


@bot.my_chat_member_handler()
def handle_my_chat_member(update: types.ChatMemberUpdated) -> None:
    """Автоматически удаляет пользователя из базы, если он удалил/остановил бота."""
    if update.chat.type == "private" and update.new_chat_member.status in ("kicked", "left"):
        delete_user(update.from_user.id)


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

        def do_HEAD(self) -> None:
            self.send_response(200)
            self.end_headers()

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
    bot.infinity_polling(skip_pending=True, allowed_updates=["message", "callback_query", "my_chat_member"])
