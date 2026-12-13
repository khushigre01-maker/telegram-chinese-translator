
import os
import logging
from telegram import Update
from telegram.constants import ChatType
from telegram.ext import (
    Application,
    MessageHandler,
    ContextTypes,
    filters,
)
from google import genai

# Configuration
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

ai = genai.Client(api_key=GEMINI_API_KEY)


async def translate_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message

    if not message or not message.text:
        return

    # Never translate bot messages
    if message.from_user and message.from_user.is_bot:
        return

    prompt = f"""
You are an accurate English-Chinese translator.

Detect the language of this message.

Rules:
- If the message is English, translate it into Simplified Chinese.
- If the message is Chinese, translate it into natural English.
- If it is neither English nor Chinese, return exactly SKIP.
- Preserve names, numbers, emojis and meaning.
- Do not explain anything.
- Return only the translation.

Message:
{message.text}
"""

    try:
        response = await ai.aio.models.generate_content(
            model=MODEL,
            contents=prompt
        )

        translated = (response.text or "").strip()

        if not translated or translated.upper() == "SKIP":
            return

        # Telegram message limit: split long translations
        chunks = [
            translated[i:i + 4000]
            for i in range(0, len(translated), 4000)
        ]

        for chunk in chunks:
            await context.bot.send_message(
    chat_id=message.chat_id,
    text=chunk,
    message_thread_id=message.message_thread_id
)

    except Exception:
        logging.exception("Translation failed")


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(
        MessageHandler(
            filters.ChatType.GROUPS
            & filters.TEXT
            & ~filters.COMMAND,
            translate_message
        )
    )

    logging.info("English-Chinese Translator Bot started!")
    app.run_polling()


if __name__ == "__main__":
    main()
