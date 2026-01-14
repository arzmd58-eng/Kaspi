import os
import re
from PIL import Image
import pytesseract
from pdf2image import convert_from_path

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = os.getenv("BOT_TOKEN")


def extract_fields(text: str):
    t = re.sub(r"\s+", " ", text)

    amount = None
    m = re.search(r"(\d{1,3}(?:\s\d{3})*)\s*₸", t)
    if m:
        amount = m.group(1) + " ₸"

    receipt = None
    m = re.search(r"№\s*квитанции\s*([0-9]{10,})", t, re.IGNORECASE)
    if m:
        receipt = m.group(1)

    date_time = None
    m = re.search(r"(\d{2}\.\d{2}\.\d{4}).*?(\d{2}:\d{2})", t)
    if m:
        date_time = f"{m.group(1)} {m.group(2)}"

    receiver = None
    m = re.search(r"([А-ЯЁ][а-яё]+)\s+([А-ЯЁ])\.", t)
    if m:
        receiver = f"{m.group(1)} {m.group(2)}."

    return amount, receipt, receiver, date_time


def ocr_pdf_first_page(pdf_path: str):
    images = convert_from_path(pdf_path, dpi=300, first_page=1, last_page=1)
    img = images[0]
    img_path = "page1.png"
    img.save(img_path, "PNG")
    text = pytesseract.image_to_string(Image.open(img_path), lang="rus+eng")
    return text


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "✅ Kaspi PDF Receipt Checker Bot\n\n"
        "Send Kaspi receipt PDF and I will extract:\n"
        "• Receiver\n• Amount\n• Receipt №\n• Date/Time"
    )


async def handle_pdf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    doc = update.message.document
    file = await doc.get_file()

    pdf_path = f"tmp_{doc.file_unique_id}.pdf"
    await file.download_to_drive(pdf_path)

    await update.message.reply_text("⏳ Reading PDF...")

    try:
        text = ocr_pdf_first_page(pdf_path)
        amount, receipt, receiver, date_time = extract_fields(text)

        reply = "✅ Receipt Details:\n\n"
        reply += f"👤 Receiver: {receiver or 'Not found'}\n"
        reply += f"💰 Amount: {amount or 'Not found'}\n"
        reply += f"🧾 Receipt №: {receipt or 'Not found'}\n"
        reply += f"🕒 Date/Time: {date_time or 'Not found'}\n"

        await update.message.reply_text(reply)

    except Exception as e:
        await update.message.reply_text(f"❌ Error processing PDF: {e}")

    finally:
        if os.path.exists(pdf_path):
            os.remove(pdf_path)
        if os.path.exists("page1.png"):
            os.remove("page1.png")


def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN env variable not set")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Document.PDF, handle_pdf))
    app.run_polling()


if __name__ == "__main__":
    main()
