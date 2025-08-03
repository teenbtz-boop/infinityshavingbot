from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)
import re
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime

TOKEN = "8325511640:AAH65Kl1xScKpbwl2Kz9ROtg3fosS6NFI2I"

# Инициализация Google Sheets
SCOPE = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
CREDS = ServiceAccountCredentials.from_json_keyfile_name("credentials.json", SCOPE)
GC = gspread.authorize(CREDS)

# 🟡 Вставь сюда ID своей таблицы:
SHEET = GC.open_by_key("18kRwsoA6ZRk4U8JkpiqTDHtf8Q1b-0JeE2VRJ61LTDA").sheet1

# Инструкция
steps = {
    "1": """🔹 Шаг 1. Подготовь кожу
Умой зону бритья тёплой водой или прими душ — это откроет поры и размягчит волосы.
Нанеси пену или гель для бритья и подожди 30 секунд. Это не маркетинг — это физиология.""",

    "2": """🔹 Шаг 2. Используй чистую и острую бритву
Свежее лезвие — меньше раздражения и микропорезов.
Если бритва начала цеплять или «царапать» — значит, пора менять кассету.""",

    "3": """🔹 Шаг 3. Брейся по направлению роста волос
Так меньше шансов получить раздражение или вросшие волосы.
Нужна идеально гладкая кожа? Можно пройтись повторно — аккуратно, против роста.
Не забывай полоскать лезвие после каждого движения.""",

    "4": """🔹 Шаг 4. Заверши бритьё правильно
Умой кожу прохладной водой — это поможет закрыть поры.
Нанеси успокаивающее средство без спирта: бальзам, гель или крем — то, что тебе подходит.""",

    "tips": """💡 Несколько советов

• Не нажимай сильно — современные бритвы работают и без давления.
• Храни бритву в сухом месте, а не в душе.
• Меняй кассету каждые 5–10 использований.
• Если кожа реагирует — попробуй бриться не каждый день, а через раз."""
}

# Фото
step_images = {
    "1": "https://i.imgur.com/o5Dsfw8.png",
    "2": "https://i.imgur.com/QlGSEkX.png",
    "3": "https://i.imgur.com/nOsMHhF.png"
}

def get_keyboard(step):
    if step in ["1", "2", "3"]:
        next_step = str(int(step) + 1)
        return InlineKeyboardMarkup([
            [InlineKeyboardButton(f"➡️ Продолжить → Шаг {next_step}", callback_data=next_step)]
        ])
    elif step == "4":
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("➡️ Перейти к советам", callback_data="tips")]
        ])
    elif step == "tips":
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("🔁 Вернуться в начало", callback_data="1"),
             InlineKeyboardButton("🛒 Подобрать бритву", callback_data="shop")]
        ])
    else:
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("🔁 Вернуться в начало", callback_data="1")]
        ])

# /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("Приятно познакомиться 👋", callback_data="get_email")]
    ])
    await update.message.reply_text(
        "Привет! Я бот от Infinity, моя цель — сделать бритьё приятным и комфортным процессом для как можно большего количества людей 🙂",
        reply_markup=keyboard
    )

# Кнопки
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    step = query.data
    chat = query.message.chat

    if step == "get_email":
        context.user_data["waiting_for_email"] = True
        await chat.send_message("Введи, пожалуйста, свою почту:")
        return

    if step == "start_steps":
        step = "1"
        await chat.send_photo(photo=step_images[step], caption=steps[step], reply_markup=get_keyboard(step))
        return

    if step == "shop":
        await chat.send_message(
            "🛒 Для подбора бритвы рекомендуем посетить сайт: https://example.com/shavers\n\n"
            "🔁 Вернуться в начало",
            reply_markup=get_keyboard("1")
        )
        return

    text = steps.get(step, "Неизвестный шаг.")
    image = step_images.get(step)

    if image:
        await chat.send_photo(photo=image, caption=text, reply_markup=get_keyboard(step))
    else:
        await chat.send_message(text, reply_markup=get_keyboard(step))

# Сбор email и запись в таблицу
async def email_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("waiting_for_email"):
        email = update.message.text.strip()
        if re.match(r"[^@]+@[^@]+\.[^@]+", email):
            context.user_data["email"] = email
            context.user_data["waiting_for_email"] = False

            # Данные
            username = update.message.from_user.username or ""
            first_name = update.message.from_user.first_name or ""
            timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

            # Добавление строки в таблицу
            SHEET.append_row([email, username, first_name, timestamp])

            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("Начать с Шага 1", callback_data="start_steps")]
            ])
            await update.message.reply_text(
                "Итак, давай я тебе расскажу о том, как сделать процесс бритья приятным:",
                reply_markup=keyboard
            )
        else:
            await update.message.reply_text("Похоже, это не похоже на email 😅 Попробуй ещё раз:")
    else:
        return

# Запуск
if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), email_handler))

    print("Бот запущен...")
    app.run_polling()
