#!/usr/bin/env python3
import os
import logging
import tempfile
import requests
from telegram import Update, Document
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ------------------- Encoding Logic (adapted) -------------------

def encode_vbs_content(source: str, chunk_size: int = 200) -> str:
    """
    Takes the source VBS content (string) and returns the encoded VBS script.
    """
    if not source:
        raise ValueError("Source content is empty")

    # Convert to 3-digit decimal codes
    encoded = ''.join(f"{ord(c):03d}" for c in source)

    # Split into chunks
    chunks = [encoded[i:i+chunk_size] for i in range(0, len(encoded), chunk_size)]
    if not chunks:
        raise ValueError("Encoded string is empty")

    # Build VBS lines
    lines = []
    lines.append("' vbndjdnm")
    lines.append("Option Explicit")
    lines.append("Dim mni")
    lines.append(f'mni = "{chunks[0]}"')
    for chunk in chunks[1:]:
        lines.append(f'mni = mni & "{chunk}"')
    lines.append("")
    lines.append('Dim mnc:mnc=""')
    lines.append("Dim mne")
    lines.append("For mne=1 To Len(mni) Step 3")
    lines.append("    mnc=mnc&ChrW(CLng(Mid(mni,mne,3)))")
    lines.append("Next")
    lines.append("Execute mnc")

    return "\n".join(lines)

# ------------------- Telegram Bot Handlers -------------------

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "👋 Send me a direct URL to a VBS script (or any text file) and I'll encode it into a VBS wrapper.\n"
        "Example: `https://example.com/script.vbs`"
    )

async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    url = update.message.text.strip()

    # Basic URL validation
    if not (url.startswith("http://") or url.startswith("https://")):
        await update.message.reply_text("❌ Please send a valid URL starting with http:// or https://")
        return

    await update.message.reply_text("⏳ Downloading and encoding...")

    try:
        # 1. Download content
        response = requests.get(url, timeout=30)
        response.raise_for_status()          # Raise on HTTP errors
        content = response.text              # Assume text (VBS)
        if not content:
            await update.message.reply_text("❌ The URL returned empty content.")
            return

        # 2. Encode
        encoded_vbs = encode_vbs_content(content)

        # 3. Write to a temporary file
        with tempfile.NamedTemporaryFile(mode="w", suffix=".vbs", delete=False, encoding="utf-8") as tmp:
            tmp.write(encoded_vbs)
            tmp_path = tmp.name

        # 4. Send the file
        with open(tmp_path, "rb") as f:
            await update.message.reply_document(
                document=f,
                filename="encoded.vbs",
                caption="✅ Encoded VBS file ready!"
            )

        # 5. Cleanup
        os.unlink(tmp_path)

    except requests.exceptions.RequestException as e:
        logger.error(f"Download error: {e}")
        await update.message.reply_text(f"❌ Failed to download the URL: {e}")
    except ValueError as e:
        logger.error(f"Encoding error: {e}")
        await update.message.reply_text(f"❌ Encoding failed: {e}")
    except Exception as e:
        logger.exception("Unexpected error")
        await update.message.reply_text(f"❌ An unexpected error occurred: {e}")

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error(f"Update {update} caused error {context.error}")

# ------------------- Main -------------------

def main() -> None:
    # Replace with your bot token from BotFather
    TOKEN = "YOUR_BOT_TOKEN_HERE"

    # Create the Application
    app = Application.builder().token(TOKEN).build()

    # Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_url))
    app.add_error_handler(error_handler)

    # Start polling
    print("🤖 Bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
