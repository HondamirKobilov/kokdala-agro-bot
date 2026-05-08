from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from config import ADMIN_IDS
from database.db import get_all_dehqonlar, get_all_savdogorlar, get_stats

router = Router()


class BroadcastState(StatesGroup):
    text = State()


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@router.message(Command("admin"))
async def admin_panel(message: Message) -> None:
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqlari yo'q!")
        return

    stats = await get_stats()
    await message.answer(
        "👨‍💼 <b>Admin Panel — Ko'kdala Agro Bot</b>\n\n"
        "📊 <b>Statistika:</b>\n"
        f"🌾 Dehqonlar: <b>{stats['dehqonlar']}</b>\n"
        f"🚛 Savdogorlar: <b>{stats['savdogorlar']}</b>\n"
        f"✅ Tayyor hosillar: <b>{stats['ready']}</b>\n"
        f"🔄 Pishayotgan: <b>{stats['ripening']}</b>\n"
        f"📦 Sotilgan: <b>{stats['sold']}</b>\n\n"
        "🛠 <b>Buyruqlar:</b>\n"
        "/stats — batafsil statistika\n"
        "/alldehqon — barcha dehqonlar ro'yxati\n"
        "/allsavdogor — barcha savdogorlar ro'yxati\n"
        "/broadcast — hamma foydalanuvchilarga xabar yuborish"
    )


@router.message(Command("stats"))
async def admin_stats(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return
    stats = await get_stats()
    await message.answer(
        f"📊 <b>Batafsil statistika</b>\n\n"
        f"Jami dehqonlar: <b>{stats['dehqonlar']}</b>\n"
        f"Jami savdogorlar: <b>{stats['savdogorlar']}</b>\n"
        f"Tayyor hosillar: <b>{stats['ready']}</b>\n"
        f"Pishayotgan: <b>{stats['ripening']}</b>\n"
        f"Sotilgan: <b>{stats['sold']}</b>"
    )


@router.message(Command("alldehqon"))
async def admin_all_dehqon(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return
    dehqonlar = await get_all_dehqonlar()
    if not dehqonlar:
        await message.answer("Dehqonlar yo'q.")
        return
    lines = [f"{i + 1}. {d['full_name']} | {d['phone']} | {d['watermelon_variety']} | {d['status']}"
             for i, d in enumerate(dehqonlar)]
    text = "\n".join(lines)
    for chunk_start in range(0, len(text), 4000):
        await message.answer(text[chunk_start: chunk_start + 4000])


@router.message(Command("allsavdogor"))
async def admin_all_savdogor(message: Message) -> None:
    if not is_admin(message.from_user.id):
        return
    savdogorlar = await get_all_savdogorlar()
    if not savdogorlar:
        await message.answer("Savdogorlar yo'q.")
        return
    lines = [f"{i + 1}. {s['full_name']} | {s['phone']} | {s['region']} | {s['capacity']}t"
             for i, s in enumerate(savdogorlar)]
    text = "\n".join(lines)
    for chunk_start in range(0, len(text), 4000):
        await message.answer(text[chunk_start: chunk_start + 4000])


@router.message(Command("broadcast"))
async def broadcast_start(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return
    await state.set_state(BroadcastState.text)
    await message.answer("✍️ Yubormoqchi bo'lgan xabar matnini kiriting:")


@router.message(BroadcastState.text)
async def broadcast_send(message: Message, state: FSMContext) -> None:
    await state.clear()
    if not message.text:
        await message.answer("❗ Faqat matn xabar qabul qilinadi.")
        return

    dehqonlar = await get_all_dehqonlar()
    savdogorlar = await get_all_savdogorlar()

    all_ids = list({d["telegram_id"] for d in dehqonlar} | {s["telegram_id"] for s in savdogorlar})
    sent = failed = 0

    for tg_id in all_ids:
        try:
            await message.bot.send_message(tg_id, f"📢 <b>E'lon:</b>\n\n{message.text}")
            sent += 1
        except Exception:
            failed += 1

    await message.answer(f"✅ Xabar yuborildi: {sent} ta\n❌ Yuborilmadi: {failed} ta")
