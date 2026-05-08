from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

# ── Reply keyboards ────────────────────────────────────────────────────────

def role_selection_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🌾 Dehqon"), KeyboardButton(text="🚛 Savdogor")]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def share_phone_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Telefon raqamni ulashish", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def share_location_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📍 Lokatsiyani ulashish", request_location=True)],
            [KeyboardButton(text="⏭ O'tkazib yuborish")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def photo_done_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Tugatish")],
            [KeyboardButton(text="⏭ O'tkazib yuborish")],
        ],
        resize_keyboard=True,
    )


def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def dehqon_main_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🌾 Mening profilim"), KeyboardButton(text="🔄 Holat yangilash")],
            [KeyboardButton(text="🚛 Savdogorlar ro'yxati"), KeyboardButton(text="📸 Rasm yuklash")],
            [KeyboardButton(text="♻️ Qayta ro'yxatdan o'tish"), KeyboardButton(text="ℹ️ Yordam")],
        ],
        resize_keyboard=True,
    )


def savdogor_main_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔍 Mahsulot qidirish"), KeyboardButton(text="✅ Tayyor hosillar")],
            [KeyboardButton(text="🌾 Barcha dehqonlar"), KeyboardButton(text="📍 Yaqin dehqonlar")],
            [KeyboardButton(text="👤 Mening profilim"), KeyboardButton(text="ℹ️ Yordam")],
        ],
        resize_keyboard=True,
    )


def remove_kb() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


# ── Inline keyboards ───────────────────────────────────────────────────────

VARIETIES = [
    ("🍉 Crimson Sweet", "Crimson Sweet"),
    ("🍉 Sugar Baby", "Sugar Baby"),
    ("🍉 Charleston Gray", "Charleston Gray"),
    ("🍉 Jubilee", "Jubilee"),
    ("🍉 Boshqa nav", "Boshqa"),
]

TRUCK_TYPES = [
    ("🚛 Oddiy yuk mashinasi", "Oddiy yuk mashinasi"),
    ("❄️ Sovutgichli", "Sovutgichli"),
    ("🚚 Ochiq platforma", "Ochiq platforma"),
    ("🚐 Boshqa", "Boshqa"),
]

STATUS_LIST = [
    ("✅ Tayyor (yig'ishga tayyor)", "ready"),
    ("🔄 Pishayotgan", "ripening"),
    ("📦 Sotildi", "sold"),
    ("⏸ Faol emas", "inactive"),
]


def variety_inline_kb() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=name, callback_data=f"variety:{val}")]
        for name, val in VARIETIES
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def truck_type_inline_kb() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=name, callback_data=f"truck:{val}")]
        for name, val in TRUCK_TYPES
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def status_inline_kb() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=name, callback_data=f"status:{val}")]
        for name, val in STATUS_LIST
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def farmer_contact_kb(telegram_id: int, phone: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💬 Telegram orqali bog'lanish", url=f"tg://user?id={telegram_id}")],
            [InlineKeyboardButton(text=f"📞 {phone}", callback_data="noop")],
        ]
    )


def trader_contact_kb(telegram_id: int, phone: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💬 Telegram orqali bog'lanish", url=f"tg://user?id={telegram_id}")],
            [InlineKeyboardButton(text=f"📞 {phone}", callback_data="noop")],
        ]
    )


def dehqon_list_nav_kb(page: int, total_pages: int) -> InlineKeyboardMarkup:
    buttons: list[list[InlineKeyboardButton]] = []
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"dpage:{page - 1}"))
    nav_row.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"dpage:{page + 1}"))
    if nav_row:
        buttons.append(nav_row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def savdogor_list_nav_kb(page: int, total_pages: int) -> InlineKeyboardMarkup:
    buttons: list[list[InlineKeyboardButton]] = []
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"spage:{page - 1}"))
    nav_row.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"spage:{page + 1}"))
    if nav_row:
        buttons.append(nav_row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)
