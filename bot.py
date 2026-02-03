import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, filters, ContextTypes
import requests
import PyPDF2
import io

# --- CONFIG ---
TELEGRAM_TOKEN = "7624817327:AAEdT9-Imj9teThzSAUiInt1HQdcaZ5lIHU"
HUGGINGFACE_SUMMARY_API = "https://api-inference.huggingface.co/models/facebook/bart-large-cnn"

# --- LOGGING ---
logging.basicConfig(level=logging.INFO)

# --- SUMMARIZER FUNCTION ---
def summarize_text(text):
    """
    Summarize text using HuggingFace free API
    """
    payload = {"inputs": text[:4000]}  # HF free API allows ~4000 chars
    try:
        response = requests.post(HUGGINGFACE_SUMMARY_API, json=payload, timeout=20)
        data = response.json()
        if isinstance(data, list) and "summary_text" in data[0]:
            return data[0]["summary_text"]
        else:
            return None
    except Exception as e:
        print("Error summarizing:", e)
        return None

# --- SPLIT LONG TEXT INTO CHUNKS ---
def split_text(text, chunk_size=2000):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end
    return chunks

# --- PDF HANDLER ---
async def handle_pdf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("PDF received. Extracting text... ⏳")
    try:
        file = await update.message.document.get_file()
        file_bytes = await file.download_as_bytearray()
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
        text = ""
        for page in pdf_reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"

        if not text.strip():
            await update.message.reply_text("⚠️ Could not extract text from this PDF. It might be scanned or image-based.")
            return

        await update.message.reply_text("Text extracted! Summarizing in chunks... ⏳")
        
        chunks = split_text(text)
        summaries = []
        for i, chunk in enumerate(chunks):
            summary = summarize_text(chunk)
            if summary:
                summaries.append(summary)
            else:
                summaries.append("[Could not summarize this chunk]")
        
        final_summary = "\n\n".join(summaries)
        if len(final_summary) > 4000:
            final_summary = final_summary[:4000] + "\n\n[Summary truncated due to length]"

        await update.message.reply_text(f"📄 Summary:\n\n{final_summary}")

    except Exception as e:
        print("Error handling PDF:", e)
        await update.message.reply_text("❌ An error occurred while processing this PDF.")

# --- START COMMAND ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Send me a PDF and I will summarize it! ✅")

# --- MAIN BOT SETUP ---
def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Document.PDF, handle_pdf))
    print("Bot running...")
    app.run_polling()

if __name__ == "__main__":
    main()
