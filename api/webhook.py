
import os
import json
import urllib.request
from http.server import BaseHTTPRequestHandler
from google import genai

def translate(text):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=(
            "You are an English-Chinese group translator. "
            "If the input is English, translate it into Simplified Chinese. "
            "If the input is Chinese, translate it into natural English. "
            "If it is neither English nor Chinese, output exactly SKIP. "
            "Return only the translation, no explanations.\n\n"
            + text
        )
    )
    return (response.text or "").strip()

def send_message(chat_id, text):
    token = os.environ["TELEGRAM_TOKEN"]
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = json.dumps({
        "chat_id": chat_id,
        "text": text[:4000]
    }).encode()

    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json"}
    )
    urllib.request.urlopen(req, timeout=15).read()

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Translator is running")

    def do_POST(self):
        try:
            secret = os.getenv("WEBHOOK_SECRET")
            if secret and self.headers.get(
                "X-Telegram-Bot-Api-Secret-Token"
            ) != secret:
                self.send_response(403)
                self.end_headers()
                return

            length = int(self.headers.get("Content-Length", 0))
            update = json.loads(self.rfile.read(length))

            message = update.get("message", {})
            text = message.get("text", "")
            chat = message.get("chat", {})

            if (
                text
                and chat.get("type") in ("group", "supergroup")
                and not message.get("from", {}).get("is_bot")
                and not text.startswith("/")
            ):
                result = translate(text)
                if result and result != "SKIP":
                    send_message(chat["id"], result)

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")

        except Exception as e:
            print("Webhook error:", str(e))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
