import json
import math
from typing import Optional

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, KeyboardButton, Message, ReplyKeyboardMarkup

from database.db import (
    create_savdogor,
    get_all_dehqonlar,
    get_dehqon,
    get_savdogor,
    search_dehqonlar,
    upsert_user,
)
from keyboards.keyboards import (
    cancel_kb,
    dehqon_list_nav_kb,
    farmer_contact_kb,
    role_selection_kb,
    savdogor_main_kb,
    share_location_kb,
    share_phone_kb,
    truck_type_inline_kb,
)
from states.states import SavdogorReg, SearchState

router = Router()

STATUS_LABELS = {
    "ready": "✅ Tayyor",
    "ripening": "🔄 Pishayotgan",
    "sold": "📦 Sotildi",
    "inactive": "⏸ Faol emas",
}

PAGE_SIZE = 5


def savdogor_profile_text(s: dict) -> str:
    return (
        f"🚛 <b>Savdogor profili</b>\n\n"
        f"👤 F.I.Sh: <b>{s['full_name']}</b>\n"
        f"📞 Telefon: <b>{s['phone']}</b>\n"
        f"📍 Hudud/Davlat: <b>{s['region']}</b>\n"
        f"⚖️ Yuk sig'imi: <b>{s['capacity']} tonna</b>\n"
        f"🚚 Mashina turi: <b>{s['truck_type']}</b>\n"
        f"🏁 Yo'nalish: <b>{s['destination']}</b>"
    )


def dehqon_card_text(d: dict) -> str:
    photos = json.loads(d.get("photos") or "[]")
    return (
        f"🌾 <b>{d['full_name']}</b>\n"
        f"📞 Tel: {d['phone']}\n"
        f"📍 Manzil: {d['address']}\n"
        f"🗺 Geo: {'✅' if d.get('latitude') else '—'}\n"
        f"🍉 Nav: <b>{d['watermelon_variety']}</b>\n"
        f"📐 Maydon: <b>{d['field_area']} ga</b>\n"
        f"⚖️ Hosil: <b>{d['expected_harvest']} tonna</b>\n"
        f"📅 Tayyor: <b>{d['ready_date']}</b>\n"
        f"📸 Rasmlar: {len(photos)} ta\n"
        f"📊 Holat: <b>{STATUS_LABELS.get(d['status'], d['status'])}</b>"
    )


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return R * 2 * math.asin(math.sqrt(a))


# ── Role selection ─────────────────────────────────────────────────────────

@router.message(F.text == "🚛 Savdogor")
async def savdogor_role_selected(message: Message, state: FSMContext) -> None:
    await state.clear()
    await upsert_user(message.from_user.id, message.from_user.username or "", "savdogor")

    savdogor = await get_savdogor(message.from_user.id)
    if savdogor:
        await message.answer(
            f"Xush kelibsiz, <b>{savdogor['full_name']}</b>! 🚛",
            reply_markup=savdogor_main_kb(),
        )
        return

    await message.answer(
        "🚛 <b>Savdogor sifatida ro'yxatdan o'tish</b>\n\n"
        "Bir necha savollarga javob bering.",
        reply_markup=cancel_kb(),
    )
    await message.answer("1️⃣ <b>Ism, familiya va sharifingizni kiriting (F.I.Sh):</b>")
    await state.set_state(SavdogorReg.full_name)


# ── Registration FSM ───────────────────────────────────────────────────────

@router.message(SavdogorReg.full_name)
async def process_full_name(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 3:
        await message.answer("❗ To'liq ism kiriting (kamida 3 ta harf).")
        return
    await state.update_data(full_name=message.text.strip())
    await message.answer("2️⃣ <b>Telefon raqamingizni ulashing:</b>", reply_markup=share_phone_kb())
    await state.set_state(SavdogorReg.phone)


@router.message(SavdogorReg.phone, F.contact)
async def process_phone_contact(message: Message, state: FSMContext) -> None:
    phone = message.contact.phone_number
    if not phone.startswith("+"):
        phone = "+" + phone
    await state.update_data(phone=phone)
    await _ask_region(message, state)


@router.message(SavdogorReg.phone)
async def process_phone_text(message: Message, state: FSMContext) -> None:
    if not message.text:
        await message.answer("❗ Telefon raqamingizni ulashing.", reply_markup=share_phone_kb())
        return
    phone = message.text.strip().replace(" ", "")
    if not phone.startswith("+"):
        phone = "+998" + phone.lstrip("0")
    await state.update_data(phone=phone)
    await _ask_region(message, state)


async def _ask_region(message: Message, state: FSMContext) -> None:
    await message.answer(
        "3️⃣ <b>Qaysi hududdan yoki davlatdan ekansiz?</b>\n"
        "<i>Misol: Toshkent, Rossiya, Qozog'iston</i>",
        reply_markup=cancel_kb(),
    )
    await state.set_state(SavdogorReg.region)


@router.message(SavdogorReg.region)
async def process_region(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 2:
        await message.answer("❗ Hududni kiriting.")
        return
    await state.update_data(region=message.text.strip())
    await message.answer(
        "4️⃣ <b>Necha tonna yuk olasiz?</b>\n"
        "<i>Misol: 20</i>",
        reply_markup=cancel_kb(),
    )
    await state.set_state(SavdogorReg.capacity)


@router.message(SavdogorReg.capacity)
async def process_capacity(message: Message, state: FSMContext) -> None:
    try:
        cap = float(message.text.replace(",", "."))
        if cap <= 0 or cap > 10000:
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        await message.answer("❗ To'g'ri son kiriting. Misol: 20")
        return
    await state.update_data(capacity=cap)
    await message.answer("5️⃣ <b>Yuk mashinasi turini tanlang:</b>", reply_markup=truck_type_inline_kb())
    await state.set_state(SavdogorReg.truck_type)


@router.callback_query(SavdogorReg.truck_type, F.data.startswith("truck:"))
async def process_truck_type(callback: CallbackQuery, state: FSMContext) -> None:
    truck = callback.data.split(":", 1)[1]
    await state.update_data(truck_type=truck)
    await callback.message.answer(
        "6️⃣ <b>Mahsulotni qaysi viloyat yoki davlatga olib borasiz?</b>\n"
        "<i>Misol: Toshkent, Rossiya (Moskva), Qozog'iston</i>",
        reply_markup=cancel_kb(),
    )
    await state.set_state(SavdogorReg.destination)
    await callback.answer()


@router.message(SavdogorReg.destination)
async def process_destination(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 2:
        await message.answer("❗ Yo'nalishni kiriting.")
        return
    data = await state.get_data()
    await state.clear()

    savdogor_data = {
        "telegram_id": message.from_user.id,
        "full_name": data["full_name"],
        "phone": data["phone"],
        "region": data["region"],
        "capacity": data["capacity"],
        "truck_type": data["truck_type"],
        "destination": message.text.strip(),
    }
    await create_savdogor(savdogor_data)
    await message.answer(
        "🎉 <b>Ro'yxatdan muvaffaqiyatli o'tdingiz!</b>\n\n"
        + savdogor_profile_text(savdogor_data),
        reply_markup=savdogor_main_kb(),
    )


# ── Main menu ──────────────────────────────────────────────────────────────

async def _require_savdogor(message: Message) -> Optional[dict]:
    s = await get_savdogor(message.from_user.id)
    if not s:
        await message.answer(
            "❗ Siz ro'yxatdan o'tmagansiz. «🚛 Savdogor» tugmasini bosing.",
            reply_markup=role_selection_kb(),
        )
    return s


@router.message(F.text == "👤 Mening profilim")
async def show_profile(message: Message) -> None:
    s = await _require_savdogor(message)
    if not s:
        return
    await message.answer(savdogor_profile_text(s), reply_markup=savdogor_main_kb())


@router.message(F.text == "✅ Tayyor hosillar")
async def ready_harvests(message: Message) -> None:
    await _require_savdogor(message)
    dehqonlar = await get_all_dehqonlar(status="ready")
    if not dehqonlar:
        await message.answer("❌ Hozircha tayyor holda mahsulot yo'q.")
        return
    total_pages = math.ceil(len(dehqonlar) / PAGE_SIZE)
    await _send_dehqon_page(message, dehqonlar, page=0, total_pages=total_pages)


@router.message(F.text == "🌾 Barcha dehqonlar")
async def all_farmers(message: Message) -> None:
    await _require_savdogor(message)
    dehqonlar = await get_all_dehqonlar()
    if not dehqonlar:
        await message.answer("❌ Hozircha ro'yxatdan o'tgan dehqonlar yo'q.")
        return
    total_pages = math.ceil(len(dehqonlar) / PAGE_SIZE)
    await _send_dehqon_page(message, dehqonlar, page=0, total_pages=total_pages)


async def _send_dehqon_page(
    message: Message, dehqonlar: list, page: int, total_pages: int
) -> None:
    start = page * PAGE_SIZE
    chunk = dehqonlar[start: start + PAGE_SIZE]

    for d in chunk:
        text = dehqon_card_text(d)
        kb = farmer_contact_kb(d["telegram_id"], d["phone"])
        photos = json.loads(d.get("photos") or "[]")
        if photos:
            await message.answer_photo(photos[0], caption=text, reply_markup=kb)
        else:
            await message.answer(text, reply_markup=kb)

    if total_pages > 1:
        await message.answer(
            f"Sahifa {page + 1}/{total_pages}",
            reply_markup=dehqon_list_nav_kb(page, total_pages),
        )


@router.callback_query(F.data.startswith("dpage:"))
async def dehqon_page_nav(callback: CallbackQuery) -> None:
    page = int(callback.data.split(":")[1])
    dehqonlar = await get_all_dehqonlar()
    total_pages = math.ceil(len(dehqonlar) / PAGE_SIZE)
    await callback.message.delete()
    await _send_dehqon_page(callback.message, dehqonlar, page, total_pages)
    await callback.answer()


@router.message(F.text == "🔍 Mahsulot qidirish")
async def search_products(message: Message, state: FSMContext) -> None:
    await _require_savdogor(message)
    await state.set_state(SearchState.variety)
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🍉 Crimson Sweet"), KeyboardButton(text="🍉 Sugar Baby")],
            [KeyboardButton(text="🍉 Boshqa"), KeyboardButton(text="🔍 Hammasi")],
            [KeyboardButton(text="❌ Bekor qilish")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await message.answer("🔍 Qaysi navni qidiryapsiz?", reply_markup=kb)


@router.message(SearchState.variety)
async def process_search_variety(message: Message, state: FSMContext) -> None:
    await state.clear()
    variety = None if message.text == "🔍 Hammasi" else message.text.replace("🍉 ", "").strip()

    dehqonlar = await search_dehqonlar(variety=variety)
    if not dehqonlar:
        await message.answer(
            "❌ Natija topilmadi. Boshqa nav tanlang yoki «🌾 Barcha dehqonlar»ni ko'ring.",
            reply_markup=savdogor_main_kb(),
        )
        return

    total_pages = math.ceil(len(dehqonlar) / PAGE_SIZE)
    await message.answer(
        f"✅ <b>{len(dehqonlar)} ta natija topildi</b>",
        reply_markup=savdogor_main_kb(),
    )
    await _send_dehqon_page(message, dehqonlar, page=0, total_pages=total_pages)


@router.message(F.text == "📍 Yaqin dehqonlar")
async def nearby_farmers(message: Message, state: FSMContext) -> None:
    s = await _require_savdogor(message)
    if not s:
        return
    await state.set_state(SearchState.location_search)
    await message.answer(
        "📍 Lokatsiyangizni ulashing — yaqin atrofdagi dehqonlarni topamiz.",
        reply_markup=share_location_kb(),
    )


@router.message(SearchState.location_search, F.location)
async def process_nearby_location(message: Message, state: FSMContext) -> None:
    await state.clear()
    lat = message.location.latitude
    lon = message.location.longitude

    all_dehqonlar = await get_all_dehqonlar()
    with_geo = [d for d in all_dehqonlar if d.get("latitude") and d.get("longitude")]

    if not with_geo:
        await message.answer(
            "❌ Lokatsiya ma'lumoti bo'lgan dehqonlar topilmadi.",
            reply_markup=savdogor_main_kb(),
        )
        return

    for d in with_geo:
        d["_dist"] = _haversine(lat, lon, d["latitude"], d["longitude"])

    with_geo.sort(key=lambda x: x["_dist"])
    nearby = [d for d in with_geo if d["_dist"] <= 100][:10]

    if not nearby:
        await message.answer(
            "❌ 100 km ichida lokatsiya ulashgan dehqon topilmadi.",
            reply_markup=savdogor_main_kb(),
        )
        return

    await message.answer(
        f"✅ <b>{len(nearby)} ta yaqin dehqon topildi:</b>",
        reply_markup=savdogor_main_kb(),
    )
    for d in nearby:
        dist_km = round(d["_dist"], 1)
        text = dehqon_card_text(d) + f"\n📏 Masofa: <b>~{dist_km} km</b>"
        photos = json.loads(d.get("photos") or "[]")
        kb = farmer_contact_kb(d["telegram_id"], d["phone"])
        if photos:
            await message.answer_photo(photos[0], caption=text, reply_markup=kb)
        else:
            await message.answer(text, reply_markup=kb)


@router.message(SearchState.location_search, F.text == "⏭ O'tkazib yuborish")
async def skip_nearby_location(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Bekor qilindi.", reply_markup=savdogor_main_kb())


@router.message(SearchState.location_search)
async def nearby_no_location(message: Message) -> None:
    await message.answer(
        "❗ «📍 Lokatsiyani ulashish» tugmasini bosing.",
        reply_markup=share_location_kb(),
    )


@router.message(F.text == "ℹ️ Yordam")
async def help_savdogor(message: Message) -> None:
    await message.answer(
        "📖 <b>Yordam — Savdogor</b>\n\n"
        "🔍 <b>Mahsulot qidirish</b> — nav bo'yicha qidiring\n"
        "✅ <b>Tayyor hosillar</b> — hozir tayyor mahsulotlar\n"
        "🌾 <b>Barcha dehqonlar</b> — barcha ro'yxatdan o'tganlarga ko'ring\n"
        "📍 <b>Yaqin dehqonlar</b> — lokatsiya asosida qidiring\n"
        "👤 <b>Mening profilim</b> — profilingizni ko'ring\n\n"
        "❓ Muammo bo'lsa: @kokdala_agro_admin",
        reply_markup=savdogor_main_kb(),
    )
