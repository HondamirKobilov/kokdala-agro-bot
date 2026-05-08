import json
import math
from typing import Optional

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.db import (
    create_dehqon,
    get_all_savdogorlar,
    get_dehqon,
    update_dehqon_photos,
    update_dehqon_status,
    upsert_user,
)
from keyboards.keyboards import (
    cancel_kb,
    dehqon_main_kb,
    farmer_contact_kb,
    photo_done_kb,
    role_selection_kb,
    savdogor_list_nav_kb,
    share_location_kb,
    share_phone_kb,
    status_inline_kb,
    trader_contact_kb,
    variety_inline_kb,
)
from states.states import DehqonReg

router = Router()

STATUS_LABELS = {
    "ready": "✅ Tayyor",
    "ripening": "🔄 Pishayotgan",
    "sold": "📦 Sotildi",
    "inactive": "⏸ Faol emas",
}

PAGE_SIZE = 5


def dehqon_profile_text(d: dict) -> str:
    photos = json.loads(d.get("photos") or "[]")
    photo_count = len(photos)
    return (
        f"🌾 <b>Dehqon profili</b>\n\n"
        f"👤 F.I.Sh: <b>{d['full_name']}</b>\n"
        f"📞 Telefon: <b>{d['phone']}</b>\n"
        f"📍 Manzil: <b>{d['address']}</b>\n"
        f"🗺 Lokatsiya: {'✅ Mavjud' if d.get('latitude') else '❌ Kiritilmagan'}\n"
        f"🍉 Nav: <b>{d['watermelon_variety']}</b>\n"
        f"📐 Maydon: <b>{d['field_area']} gektar</b>\n"
        f"⚖️ Kutilayotgan hosil: <b>{d['expected_harvest']} tonna</b>\n"
        f"📅 Tayyor bo'lish sanasi: <b>{d['ready_date']}</b>\n"
        f"📸 Fotosuratlar: <b>{photo_count} ta</b>\n"
        f"📊 Holat: <b>{STATUS_LABELS.get(d['status'], d['status'])}</b>"
    )


# ── Cancel ─────────────────────────────────────────────────────────────────

@router.message(F.text == "❌ Bekor qilish")
async def cancel_handler(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Bekor qilindi.", reply_markup=role_selection_kb())


# ── Role selection ─────────────────────────────────────────────────────────

@router.message(F.text == "🌾 Dehqon")
async def dehqon_role_selected(message: Message, state: FSMContext) -> None:
    await state.clear()
    await upsert_user(message.from_user.id, message.from_user.username or "", "dehqon")

    dehqon = await get_dehqon(message.from_user.id)
    if dehqon:
        await message.answer(
            f"Xush kelibsiz, <b>{dehqon['full_name']}</b>! 🌾",
            reply_markup=dehqon_main_kb(),
        )
        return

    await message.answer(
        "🌾 <b>Dehqon sifatida ro'yxatdan o'tish</b>\n\n"
        "Bir necha savollarga javob bering. Bekor qilish uchun «❌ Bekor qilish» tugmasini bosing.",
        reply_markup=cancel_kb(),
    )
    await message.answer("1️⃣ <b>Ism, familiya va sharifingizni kiriting (F.I.Sh):</b>")
    await state.set_state(DehqonReg.full_name)


# ── Registration FSM ───────────────────────────────────────────────────────

@router.message(DehqonReg.full_name)
async def process_full_name(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 3:
        await message.answer("❗ Iltimos, to'liq ism kiriting (kamida 3 ta harf).")
        return
    await state.update_data(full_name=message.text.strip())
    await message.answer(
        "2️⃣ <b>Telefon raqamingizni ulashing:</b>",
        reply_markup=share_phone_kb(),
    )
    await state.set_state(DehqonReg.phone)


@router.message(DehqonReg.phone, F.contact)
async def process_phone_contact(message: Message, state: FSMContext) -> None:
    phone = message.contact.phone_number
    if not phone.startswith("+"):
        phone = "+" + phone
    await state.update_data(phone=phone)
    await message.answer(
        "3️⃣ <b>Dala manzilingizni kiriting</b>\n"
        "<i>Misol: Ko'kdala tumani, Guliston qishlog'i, 5-dala</i>",
        reply_markup=cancel_kb(),
    )
    await state.set_state(DehqonReg.address)


@router.message(DehqonReg.phone)
async def process_phone_text(message: Message, state: FSMContext) -> None:
    if not message.text:
        await message.answer("❗ Iltimos, telefon raqamingizni ulashing.", reply_markup=share_phone_kb())
        return
    phone = message.text.strip().replace(" ", "")
    if not (phone.startswith("+") or phone.startswith("9") or phone.startswith("0")):
        await message.answer("❗ Noto'g'ri format. Misol: +998901234567", reply_markup=share_phone_kb())
        return
    if not phone.startswith("+"):
        phone = "+998" + phone.lstrip("0")
    await state.update_data(phone=phone)
    await message.answer(
        "3️⃣ <b>Dala manzilingizni kiriting</b>\n"
        "<i>Misol: Ko'kdala tumani, Guliston qishlog'i, 5-dala</i>",
        reply_markup=cancel_kb(),
    )
    await state.set_state(DehqonReg.address)


@router.message(DehqonReg.address)
async def process_address(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 5:
        await message.answer("❗ Manzilni to'liqroq kiriting.")
        return
    await state.update_data(address=message.text.strip())
    await message.answer(
        "4️⃣ <b>Dala lokatsiyasini ulashing</b>\n"
        "<i>Bu savdogorlarga sizni oson topishga yordam beradi.</i>",
        reply_markup=share_location_kb(),
    )
    await state.set_state(DehqonReg.location)


@router.message(DehqonReg.location, F.location)
async def process_location(message: Message, state: FSMContext) -> None:
    await state.update_data(
        latitude=message.location.latitude,
        longitude=message.location.longitude,
    )
    await _ask_variety(message, state)


@router.message(DehqonReg.location, F.text == "⏭ O'tkazib yuborish")
async def skip_location(message: Message, state: FSMContext) -> None:
    await state.update_data(latitude=None, longitude=None)
    await _ask_variety(message, state)


@router.message(DehqonReg.location)
async def location_wrong(message: Message, state: FSMContext) -> None:
    await message.answer(
        "❗ «📍 Lokatsiyani ulashish» tugmasini bosing yoki o'tkazib yuboring.",
        reply_markup=share_location_kb(),
    )


async def _ask_variety(message: Message, state: FSMContext) -> None:
    await state.set_state(DehqonReg.watermelon_variety)
    await message.answer(
        "5️⃣ <b>Tarvuz navini tanlang:</b>",
        reply_markup=variety_inline_kb(),
    )


@router.callback_query(DehqonReg.watermelon_variety, F.data.startswith("variety:"))
async def process_variety(callback: CallbackQuery, state: FSMContext) -> None:
    variety = callback.data.split(":", 1)[1]
    await state.update_data(watermelon_variety=variety)
    await callback.message.answer(
        "6️⃣ <b>Ekin maydonini kiriting (gektarda):</b>\n"
        "<i>Misol: 5.5</i>",
        reply_markup=cancel_kb(),
    )
    await state.set_state(DehqonReg.field_area)
    await callback.answer()


@router.message(DehqonReg.field_area)
async def process_field_area(message: Message, state: FSMContext) -> None:
    try:
        area = float(message.text.replace(",", "."))
        if area <= 0 or area > 10000:
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        await message.answer("❗ To'g'ri son kiriting. Misol: 5.5")
        return
    await state.update_data(field_area=area)
    await message.answer(
        "7️⃣ <b>Kutilayotgan hosil miqdorini kiriting (tonnada):</b>\n"
        "<i>Misol: 80</i>",
        reply_markup=cancel_kb(),
    )
    await state.set_state(DehqonReg.expected_harvest)


@router.message(DehqonReg.expected_harvest)
async def process_expected_harvest(message: Message, state: FSMContext) -> None:
    try:
        harvest = float(message.text.replace(",", "."))
        if harvest <= 0 or harvest > 100000:
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        await message.answer("❗ To'g'ri son kiriting. Misol: 80")
        return
    await state.update_data(expected_harvest=harvest)
    await message.answer(
        "8️⃣ <b>Mahsulot qachon tayyor bo'ladi?</b>\n"
        "<i>Misol: 2024-yil 15-iyul yoki Iyulning birinchi haftasi</i>",
        reply_markup=cancel_kb(),
    )
    await state.set_state(DehqonReg.ready_date)


@router.message(DehqonReg.ready_date)
async def process_ready_date(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 3:
        await message.answer("❗ Sanani kiriting. Misol: 2024-yil 15-iyul")
        return
    await state.update_data(ready_date=message.text.strip())
    await message.answer(
        "9️⃣ <b>Dala fotosuratlarini yuboring</b>\n"
        "Bir nechta rasm yuborishingiz mumkin (max 10 ta).\n"
        "Tugatgach «✅ Tugatish» tugmasini bosing.",
        reply_markup=photo_done_kb(),
    )
    await state.update_data(photos=[])
    await state.set_state(DehqonReg.photos)


@router.message(DehqonReg.photos, F.photo)
async def collect_photo(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    photos: list = data.get("photos", [])
    if len(photos) >= 10:
        await message.answer("❗ Maksimal 10 ta rasm yuborish mumkin. «✅ Tugatish» tugmasini bosing.")
        return
    file_id = message.photo[-1].file_id
    photos.append(file_id)
    await state.update_data(photos=photos)
    await message.answer(f"✅ Rasm qabul qilindi ({len(photos)} ta). Davom eting yoki «✅ Tugatish» bosing.")


@router.message(DehqonReg.photos, F.text.in_({"✅ Tugatish", "⏭ O'tkazib yuborish"}))
async def finish_registration(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.clear()

    dehqon_data = {
        "telegram_id": message.from_user.id,
        "full_name": data["full_name"],
        "phone": data["phone"],
        "address": data["address"],
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "watermelon_variety": data["watermelon_variety"],
        "field_area": data["field_area"],
        "expected_harvest": data["expected_harvest"],
        "ready_date": data["ready_date"],
        "photos": data.get("photos", []),
        "status": "ripening",
    }
    await create_dehqon(dehqon_data)

    await message.answer(
        "🎉 <b>Ro'yxatdan muvaffaqiyatli o'tdingiz!</b>\n\n" + dehqon_profile_text(dehqon_data),
        reply_markup=dehqon_main_kb(),
    )

    # Send stored photos if any
    photos = dehqon_data.get("photos", [])
    if photos:
        await message.answer("📸 Sizning rasmlari:")
        for fid in photos:
            await message.answer_photo(fid)


@router.message(DehqonReg.photos)
async def photos_invalid(message: Message, state: FSMContext) -> None:
    await message.answer(
        "❗ Rasm yuboring yoki tugatish uchun «✅ Tugatish» tugmasini bosing.",
        reply_markup=photo_done_kb(),
    )


# ── Main menu handlers ─────────────────────────────────────────────────────

async def _require_dehqon(message: Message) -> Optional[dict]:
    dehqon = await get_dehqon(message.from_user.id)
    if not dehqon:
        await message.answer(
            "❗ Siz ro'yxatdan o'tmagansiz. «🌾 Dehqon» tugmasini bosib ro'yxatdan o'ting.",
            reply_markup=role_selection_kb(),
        )
    return dehqon


@router.message(F.text == "🌾 Mening profilim")
async def show_profile(message: Message, state: FSMContext) -> None:
    dehqon = await _require_dehqon(message)
    if not dehqon:
        return
    await message.answer(dehqon_profile_text(dehqon), reply_markup=dehqon_main_kb())

    photos = json.loads(dehqon.get("photos") or "[]")
    if photos:
        await message.answer("📸 Dala rasmlari:")
        for fid in photos:
            await message.answer_photo(fid)


@router.message(F.text == "🔄 Holat yangilash")
async def ask_status_update(message: Message, state: FSMContext) -> None:
    dehqon = await _require_dehqon(message)
    if not dehqon:
        return
    await message.answer(
        f"Joriy holat: <b>{STATUS_LABELS.get(dehqon['status'], dehqon['status'])}</b>\n\n"
        "Yangi holatni tanlang:",
        reply_markup=status_inline_kb(),
    )


@router.callback_query(F.data.startswith("status:"))
async def process_status_update(callback: CallbackQuery, state: FSMContext) -> None:
    dehqon = await get_dehqon(callback.from_user.id)
    if not dehqon:
        await callback.answer("Siz dehqon sifatida ro'yxatdan o'tmagansiz!", show_alert=True)
        return
    new_status = callback.data.split(":", 1)[1]
    await update_dehqon_status(callback.from_user.id, new_status)
    label = STATUS_LABELS.get(new_status, new_status)
    await callback.message.edit_text(f"✅ Holat yangilandi: <b>{label}</b>")
    await callback.answer(f"Holat: {label}")


@router.message(F.text == "📸 Rasm yuklash")
async def upload_photos_menu(message: Message, state: FSMContext) -> None:
    dehqon = await _require_dehqon(message)
    if not dehqon:
        return
    await state.update_data(photos=json.loads(dehqon.get("photos") or "[]"))
    await state.set_state(DehqonReg.photos)
    await message.answer(
        "📸 Yangi rasm(lar) yuboring. Tugatgach «✅ Tugatish» bosing.",
        reply_markup=photo_done_kb(),
    )


@router.message(F.text == "♻️ Qayta ro'yxatdan o'tish")
async def re_register(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "♻️ Profilingizni yangilash uchun qayta ro'yxatdan o'tamiz.\n\n"
        "1️⃣ <b>Ism, familiya va sharifingizni kiriting (F.I.Sh):</b>",
        reply_markup=cancel_kb(),
    )
    await state.set_state(DehqonReg.full_name)


@router.message(F.text == "🚛 Savdogorlar ro'yxati")
async def list_savdogorlar(message: Message, state: FSMContext) -> None:
    await _require_dehqon(message)
    savdogorlar = await get_all_savdogorlar()
    if not savdogorlar:
        await message.answer("❌ Hozircha ro'yxatdan o'tgan savdogorlar yo'q.")
        return

    total = len(savdogorlar)
    total_pages = math.ceil(total / PAGE_SIZE)
    await _send_savdogor_page(message, savdogorlar, page=0, total_pages=total_pages)


async def _send_savdogor_page(
    message: Message, savdogorlar: list, page: int, total_pages: int
) -> None:
    start = page * PAGE_SIZE
    chunk = savdogorlar[start: start + PAGE_SIZE]

    for s in chunk:
        text = (
            f"🚛 <b>{s['full_name']}</b>\n"
            f"📍 Hudud: {s['region']}\n"
            f"⚖️ Sig'im: {s['capacity']} tonna\n"
            f"🚚 Mashina: {s['truck_type']}\n"
            f"🏁 Yo'nalish: {s['destination']}"
        )
        await message.answer(text, reply_markup=trader_contact_kb(s["telegram_id"], s["phone"]))

    if total_pages > 1:
        await message.answer(
            f"Sahifa {page + 1}/{total_pages}",
            reply_markup=savdogor_list_nav_kb(page, total_pages),
        )


@router.callback_query(F.data.startswith("spage:"))
async def savdogor_page_nav(callback: CallbackQuery) -> None:
    page = int(callback.data.split(":")[1])
    savdogorlar = await get_all_savdogorlar()
    total_pages = math.ceil(len(savdogorlar) / PAGE_SIZE)
    await callback.message.delete()
    await _send_savdogor_page(callback.message, savdogorlar, page, total_pages)
    await callback.answer()


@router.message(F.text == "ℹ️ Yordam")
async def help_dehqon(message: Message) -> None:
    await message.answer(
        "📖 <b>Yordam — Dehqon</b>\n\n"
        "🌾 <b>Mening profilim</b> — dala va mahsulot ma'lumotlaringiz\n"
        "🔄 <b>Holat yangilash</b> — tarvuz pishganligini yangilang\n"
        "📸 <b>Rasm yuklash</b> — yangi dala rasmlari qo'shing\n"
        "🚛 <b>Savdogorlar ro'yxati</b> — barcha savdogorlarni ko'ring\n"
        "♻️ <b>Qayta ro'yxatdan o'tish</b> — ma'lumotlaringizni yangilang\n\n"
        "❓ Muammo bo'lsa: @kokdala_agro_admin",
        reply_markup=dehqon_main_kb(),
    )


@router.callback_query(F.data == "noop")
async def noop_callback(callback: CallbackQuery) -> None:
    await callback.answer()
