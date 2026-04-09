import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

logging.basicConfig(level=logging.INFO)

TOKEN = "8653333799:AAHmBC3ZdOTOmiTm_7-YXxcFbrlW99QG6mE"
ADMIN_ID = 1264199887
USD_TO_UAH = 45

# =========================
# ✏️ РЕДАГУЄШ ВСЕ ТУТ
# =========================
SHOP = {
    "start_text": "Напиши сюда, что хочешь",

    "info_text": "Напиши сюда информацию",
    "about_text": "Напиши сюда про себя",

    "payment_text": """💳 Реквизиты

💳 Карта:
4444 1111 2222 3333

💰 крипто кошелек:
UQCXQ5gKftBpbd8SToXynLboUHtcErln5YTjcfnIrqBSXWfx""",

    "start_image": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e",

    "products": [
        {
            "id": "p1",
            "name": "🎬 Материал 1",
            "price": 1,
            "desc": "📦 1 видео",
            "image": "https://images.unsplash.com/photo-1517602302552-471fe67acf66",
            "link": "https://example.com/1"
        },
        {
            "id": "p2",
            "name": "🎬 Материал 2",
            "price": 2,
            "desc": "📦 3 видео",
            "image": "https://images.unsplash.com/photo-1492724441997-5dc865305da7",
            "link": "https://example.com/2"
        },
        {
            "id": "p3",
            "name": "👑 Полный доступ",
            "price": 5,
            "desc": "📦 Все видео",
            "image": "https://images.unsplash.com/photo-1504384308090-c894fdcc538d",
            "link": "https://example.com/all"
        }
    ]
}

payments = {}
pending = {}
purchased = {}

# ================= МЕНЮ =================
def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🛒 Каталог", callback_data="catalog")],
        [InlineKeyboardButton("📂 Мои покупки", callback_data="my")],
        [
            InlineKeyboardButton("ℹ️ Информация", callback_data="info"),
            InlineKeyboardButton("📦 О нас", callback_data="about")
        ]
    ])

def back_button():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ Назад", callback_data="back")]
    ])

# ================= START =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_photo(
        photo=SHOP["start_image"],
        caption=SHOP["start_text"],
        reply_markup=main_menu()
    )

# ================= КАТАЛОГ =================
async def catalog(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    keyboard = []

    for product in SHOP["products"]:
        price_uah = product["price"] * USD_TO_UAH

        keyboard.append([
            InlineKeyboardButton(
                f"{product['name']} ({price_uah} грн / {product['price']} USDT)",
                callback_data=product["id"]
            )
        ])

    keyboard.append([InlineKeyboardButton("⬅️ Назад", callback_data="back")])

    await query.message.reply_text(
        "🛒 Выбери товар:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ================= ТОВАР =================
async def product(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    product = next((p for p in SHOP["products"] if p["id"] == query.data), None)

    if not product:
        await query.message.reply_text("❌ Ошибка товара")
        return

    payments[user_id] = product["id"]

    price_uah = product["price"] * USD_TO_UAH

    await query.message.reply_photo(
        photo=product["image"],
        caption=f"""{product['name']}

{product['desc']}

💳 {price_uah} грн
💰 {product['price']} USDT

{SHOP['payment_text']}""",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📤 Я оплатил", callback_data="pay")],
            [InlineKeyboardButton("⬅️ Назад", callback_data="catalog")]
        ])
    )

# ================= ОПЛАТА =================
async def pay(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    if user_id in payments:
        pending[user_id] = payments[user_id]

    await query.message.reply_text(
        "📸 Відправ скрін оплати і чекай підтвердження",
        reply_markup=back_button()
    )

# ================= ФОТО =================
async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id

    if user_id not in pending:
        return

    product_id = pending[user_id]
    product = next((p for p in SHOP["products"] if p["id"] == product_id), None)

    if not product:
        return

    await context.bot.send_photo(
        ADMIN_ID,
        photo=update.message.photo[-1].file_id,
        caption=f"💸 Оплата\nID: {user_id}\nТовар: {product['name']}",
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton("✅ Подтвердить", callback_data=f"ok_{user_id}"),
                InlineKeyboardButton("❌ Отклонить", callback_data=f"no_{user_id}")
            ]
        ])
    )

    await update.message.reply_text(
        "⏳ Ожидай подтверждение",
        reply_markup=back_button()
    )

# ================= ПІДТВЕРДЖЕННЯ =================
async def confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = int(query.data.split("_")[1])

    if user_id not in pending:
        await query.message.reply_text("❌ Пользователь не найден")
        return

    product_id = pending[user_id]
    product = next((p for p in SHOP["products"] if p["id"] == product_id), None)

    if not product:
        return

    purchased.setdefault(user_id, []).append(product_id)

    # ✅ ВИДАЧА ТОВАРУ
    await context.bot.send_message(
        user_id,
        f"✅ Оплата подтверждена!\n\n🎬 Ссылка:\n{product['link']}"
    )

    pending.pop(user_id, None)
    payments.pop(user_id, None)

    await query.message.reply_text("✅ Подтверждено")

# ================= ВІДХИЛЕННЯ =================
async def reject(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = int(query.data.split("_")[1])

    await context.bot.send_message(
        user_id,
        "❌ Оплата отклонена\n\nНажми /start для возврата в меню"
    )

    pending.pop(user_id, None)
    payments.pop(user_id, None)

    await query.message.reply_text("❌ Отклонено")

# ================= МОИ ПОКУПКИ =================
async def my(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    if user_id not in purchased:
        await query.message.reply_text("📂 У тебя нет покупок", reply_markup=back_button())
        return

    text = "📂 Твои покупки:\n\n"
    for pid in purchased[user_id]:
        product = next((p for p in SHOP["products"] if p["id"] == pid), None)
        if product:
            text += f"{product['name']}\n{product['link']}\n\n"

    await query.message.reply_text(text, reply_markup=back_button())

# ================= ІНФО =================
async def info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text(SHOP["info_text"], reply_markup=back_button())

async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text(SHOP["about_text"], reply_markup=back_button())

# ================= НАЗАД =================
async def back(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    await query.message.reply_photo(
        photo=SHOP["start_image"],
        caption=SHOP["start_text"],
        reply_markup=main_menu()
    )

# ================= ЗАПУСК =================
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(catalog, pattern="^catalog$"))
    app.add_handler(CallbackQueryHandler(product, pattern="^p[0-9]+$"))
    app.add_handler(CallbackQueryHandler(pay, pattern="^pay$"))
    app.add_handler(CallbackQueryHandler(confirm, pattern="^ok_"))
    app.add_handler(CallbackQueryHandler(reject, pattern="^no_"))
    app.add_handler(CallbackQueryHandler(my, pattern="^my$"))
    app.add_handler(CallbackQueryHandler(info, pattern="^info$"))
    app.add_handler(CallbackQueryHandler(about, pattern="^about$"))
    app.add_handler(CallbackQueryHandler(back, pattern="^back$"))

    app.add_handler(MessageHandler(filters.PHOTO, photo))

    print("🚀 Бот работает стабильно и без багов")
    app.run_polling()

if __name__ == "__main__":
    main()