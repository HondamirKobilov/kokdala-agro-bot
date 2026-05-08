from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from database.db import get_dehqon, get_savdogor, get_user
from keyboards.keyboards import dehqon_main_kb, role_selection_kb, savdogor_main_kb

router = Router()

WELCOME_TEXT = (
    "🌿 <b>Ko'kdala Agro Market</b> ga xush kelibsiz!\n\n"
    "Bu bot Ko'kdala tumanidagi dehqonlar va savdogorlarni "
    "birlashtiruvchi raqamli platforma.\n\n"
    "Rolingizni tanlang:\n"
    "🌾 <b>Dehqon</b> — tarvuz mahsulotingizni joylashtiring\n"
    "🚛 <b>Savdogor</b> — kerakli mahsulotni toping"
)


@router.message(CommandStart())
async def start_handler(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = await get_user(message.from_user.id)

    if user and user.get("role") == "dehqon":
        dehqon = await get_dehqon(message.from_user.id)
        if dehqon:
            await message.answer(
                f"Qaytib keldingiz, <b>{dehqon['full_name']}</b>! 🌾\n"
                "Asosiy menyudasiz.",
                reply_markup=dehqon_main_kb(),
            )
            return

    if user and user.get("role") == "savdogor":
        savdogor = await get_savdogor(message.from_user.id)
        if savdogor:
            await message.answer(
                f"Qaytib keldingiz, <b>{savdogor['full_name']}</b>! 🚛\n"
                "Asosiy menyudasiz.",
                reply_markup=savdogor_main_kb(),
            )
            return

    await message.answer(WELCOME_TEXT, reply_markup=role_selection_kb())
