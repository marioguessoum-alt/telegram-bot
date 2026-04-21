from datetime import datetime
import os

from openpyxl import Workbook, load_workbook
from telegram import (
    Update,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

CLIENT, PHONE, TYPE, COMMUNE, SECTION, GROUP, LOCATION, PAYMENT = range(8)

BOT_TOKEN = "YOUR_TOKEN_HERE"
GROUP_CHAT_ID = -1003947869912

FILE_NAME = "clients.xlsx"

if not os.path.exists(FILE_NAME):
    wb = Workbook()
    ws = wb.active
    ws.title = "Clients"
    ws.append(["ID", "Client", "Phone", "Type", "Commune", "Section", "Group", "Location", "Payment", "Worker", "Time"])
    wb.save(FILE_NAME)


def save_to_excel(row):
    wb = load_workbook(FILE_NAME)
    ws = wb.active
    ws.append(row)
    wb.save(FILE_NAME)


def build_maps_link(lat, lon):
    if lat and lon:
        return f"https://www.google.com/maps?q={lat},{lon}"
    return None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 مرحبا\nأدخل اسم الزبون:")
    return CLIENT


async def groupid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    await update.message.reply_text(f"🆔 ID هذا الدردشة هو:\n{chat_id}")


async def client(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["client"] = update.message.text.strip()
    await update.message.reply_text("📞 أدخل رقم الهاتف:")
    return PHONE


async def phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["phone"] = update.message.text.strip()

    keyboard = [
        ["4300", "تقييم"],
        ["خبرة", "توتيد"],
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)

    await update.message.reply_text("📂 اختر نوع العملية:", reply_markup=reply_markup)
    return TYPE


async def type_operation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["type"] = update.message.text.strip()

    await update.message.reply_text(
        "📍 أدخل البلدية:",
        reply_markup=ReplyKeyboardRemove(),
    )
    return COMMUNE


async def commune(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["commune"] = update.message.text.strip()
    await update.message.reply_text("📑 أدخل القسم:")
    return SECTION


async def section(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["section"] = update.message.text.strip()
    await update.message.reply_text("📦 أدخل مجموعة الملكية:")
    return GROUP


async def group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["group"] = update.message.text.strip()
    await update.message.reply_text("📌 أرسل الموقع (GPS أو اكتب: lat,lon):")
    return LOCATION


async def location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lat = ""
    lon = ""
    loc = ""

    if update.message.location:
        lat = str(update.message.location.latitude)
        lon = str(update.message.location.longitude)
        loc = f"{lat},{lon}"
    else:
        loc = update.message.text.strip()
        if "," in loc:
            parts = [p.strip() for p in loc.split(",")]
            if len(parts) >= 2:
                lat, lon = parts[0], parts[1]

    context.user_data["location"] = loc
    context.user_data["lat"] = lat
    context.user_data["lon"] = lon

    maps_link = build_maps_link(lat, lon)
    if maps_link:
        keyboard = [[InlineKeyboardButton("🗺️ فتح الموقع في Google Maps", url=maps_link)]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text("📍 تم استلام الموقع", reply_markup=reply_markup)
    else:
        await update.message.reply_text("📍 تم استلام الموقع")

    await update.message.reply_text("💰 أدخل مبلغ الدفع:")
    return PAYMENT


async def payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["payment"] = update.message.text.strip()
    data = context.user_data

    wb = load_workbook(FILE_NAME)
    ws = wb.active
    dossier_id = ws.max_row

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    worker_name = f"{update.effective_user.first_name} {update.effective_user.last_name or ''}".strip()

    save_to_excel([
        dossier_id,
        data.get("client", ""),
        data.get("phone", ""),
        data.get("type", ""),
        data.get("commune", ""),
        data.get("section", ""),
        data.get("group", ""),
        data.get("location", ""),
        data.get("payment", ""),
        worker_name,
        now,
    ])

    maps_link = build_maps_link(data.get("lat", ""), data.get("lon", ""))

    buttons = []
    if maps_link:
        buttons.append([InlineKeyboardButton("🗺️ فتح الموقع", url=maps_link)])
    buttons.append([InlineKeyboardButton("✅ تمت المعالجة", callback_data=f"done_{dossier_id}")])
    reply_markup = InlineKeyboardMarkup(buttons)

    summary = (
        f"📥 عملية جديدة\n\n"
        f"👷 العامل: {worker_name}\n"
        f"⏱️ الوقت: {now}\n\n"
        f"📁 رقم الملف: Dossier #{dossier_id}\n\n"
        f"📂 النوع: {data.get('type', '')}\n"
        f"👤 الزبون: {data.get('client', '')}\n"
        f"📞 الهاتف: {data.get('phone', '')}\n"
        f"📍 البلدية: {data.get('commune', '')}\n"
        f"📑 القسم: {data.get('section', '')}\n"
        f"📦 المجموعة: {data.get('group', '')}\n"
        f"📌 الموقع: {data.get('location', '')}\n"
        f"💰 الدفع: {data.get('payment', '')}"
    )

    await update.message.reply_text(summary, reply_markup=reply_markup)

    if GROUP_CHAT_ID is not None:
        try:
            await context.bot.send_message(
                chat_id=GROUP_CHAT_ID,
                text=summary,
                reply_markup=reply_markup,
            )
        except Exception as e:
            await update.message.reply_text(f"⚠️ لم أستطع الإرسال إلى المجموعة:\n{e}")

    return ConversationHandler.END


async def mark_done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = query.message.text
    if "✅ تمت المعالجة" not in text:
        text += "\n\n✅ تمت المعالجة"

    await query.edit_message_text(text=text)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ تم الإلغاء", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END


def main():
    app = ApplicationBuilder().token("8631348476:AAE21RVnO6M2LkaZ28OWWuZDfVrRmFUHTC4").build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            CLIENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, client)],
            PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, phone)],
            TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, type_operation)],
            COMMUNE: [MessageHandler(filters.TEXT & ~filters.COMMAND, commune)],
            SECTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, section)],
            GROUP: [MessageHandler(filters.TEXT & ~filters.COMMAND, group)],
            LOCATION: [
                MessageHandler(filters.LOCATION, location),
                MessageHandler(filters.TEXT & ~filters.COMMAND, location),
            ],
            PAYMENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, payment)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(CommandHandler("groupid", groupid))
    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(mark_done, pattern=r"^done_"))

    app.run_polling()


if __name__ == "__main__":
    main()