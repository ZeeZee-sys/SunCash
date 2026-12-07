import asyncio
import json
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import (
    ChatJoinRequest,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

# ================== НАСТРОЙКИ ==================
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

MAIN_CHANNEL_URL = "https://t.me/+7up7VHpTqjlmZTRi"   # основной канал
MANAGER_URL = ""                              # ссылка на менеджера (добавим позже)

BANNER_START = os.path.join(os.path.dirname(os.path.abspath(__file__)), "start.jpg.jpg")            # баннер 1: «Жми /start»
BANNER_APPROVED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "approved.jpg.jpg")      # баннер 2: «Заявка одобрена»

PENDING_FILE = "/data/pending.json" if os.path.isdir("/data") else "pending.json"                 # хранит заявки на вход: user_id -> [chat_id, ...]
# ===============================================

TEXT_START = (
    "🔐 Нажми /start, чтобы 👇\n\n"
    "<blockquote>• Подтвердить вход в канал «SunCash»\n"
    "• Забрать гайд по подработке: онлайн-задачи без вложений, "
    "ориентир по доходу — 3 000–5 000 ₽ за вечер</blockquote>\n\n"
    "<i>Нажимая /start, ты соглашаешься получать сообщения от бота.</i>"
)

TEXT_APPROVED = (
    "🔐 <b>Заявка в «SunCash» одобрена!</b>\n\n"
    "Рады видеть тебя в проекте, где можно подрабатывать на простых онлайн-заданиях.\n\n"
    "<blockquote>Без курсов, обучения и вложений: берёшь задание, "
    "делаешь пару несложных шагов и получаешь выплату на карту.</blockquote>\n\n"
    "На одно задание уходит примерно 20 минут. Обычно это регистрация в сервисах, "
    "подключение бесплатных подписок, оформление карт и другие простые действия.\n\n"
    "• <b>30+ заданий</b> на выбор, средняя оплата — около 1 000 ₽\n"
    "• <b>3–5 тысяч рублей за вечер</b> — реалистичный ориентир при активной работе, "
    "точный результат зависит от того, сколько заданий ты выполнишь\n\n"
    "Готов начать? Переходи в основной канал, там ты найдёшь первые задания и условия 👇"
)

logging.basicConfig(level=logging.INFO)
bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()


# ---------- хранилище заявок ----------
def load_pending() -> dict:
    if os.path.exists(PENDING_FILE):
        with open(PENDING_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_pending(data: dict) -> None:
    with open(PENDING_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)


# ---------- помощники ----------
async def send_with_banner(chat_id: int, banner: str, text: str, kb=None):
    if os.path.exists(banner):
        await bot.send_photo(chat_id, FSInputFile(banner), caption=text, reply_markup=kb)
    else:
        await bot.send_message(chat_id, text, reply_markup=kb)


def approved_keyboard() -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text="🚀 Перейти в SunCash", url=MAIN_CHANNEL_URL)]]
    if MANAGER_URL:
        rows.append([InlineKeyboardButton(text="💬 Написать менеджеру", url=MANAGER_URL)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ---------- хендлеры ----------
@dp.chat_join_request()
async def on_join_request(req: ChatJoinRequest):
    """Пользователь подал заявку в канал: запоминаем и просим нажать /start."""
    pending = load_pending()
    chats = pending.setdefault(str(req.from_user.id), [])
    if req.chat.id not in chats:
        chats.append(req.chat.id)
    save_pending(pending)

    try:
        await send_with_banner(req.user_chat_id, BANNER_START, TEXT_START)
    except Exception as e:
        logging.warning("Не удалось написать пользователю %s: %s", req.from_user.id, e)


@dp.message(CommandStart())
async def on_start(message: Message):
    """После /start одобряем заявку(и) и отправляем приветствие."""
    pending = load_pending()
    for chat_id in pending.pop(str(message.from_user.id), []):
        try:
            await bot.approve_chat_join_request(chat_id, message.from_user.id)
        except Exception as e:
            logging.warning("Не удалось одобрить заявку: %s", e)
    save_pending(pending)

    await send_with_banner(message.chat.id, BANNER_APPROVED, TEXT_APPROVED, approved_keyboard())


async def main():
    await dp.start_polling(bot, allowed_updates=["message", "chat_join_request"])


if __name__ == "__main__":
    asyncio.run(main())
