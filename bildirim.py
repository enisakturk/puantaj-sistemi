import requests
import sys

TELEGRAM_TOKEN = "TOKEN_BURAYA"
CHAT_ID = "8682292456"

mesaj = sys.argv[1] if len(sys.argv) > 1 else "Bilinmeyen durum"

try:
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": mesaj}, timeout=5)
except:
    pass
