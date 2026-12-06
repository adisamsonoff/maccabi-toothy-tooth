import os
import subprocess
import urllib.parse
import urllib.request

# הדביקי כאן את פקודת ההרצה מה-README עם מספר הסניף שלך
COMMAND = "node index.js --1"

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def send_telegram(message: str) -> None:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": message,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=data)
    urllib.request.urlopen(req, timeout=15)


def main() -> None:
    result = subprocess.run(
        COMMAND,
        shell=True,
        capture_output=True,
        text=True,
    )
    output = (result.stdout or "").strip()
    print("Tool output:", output)

    if not output:
        return

    # סינון מצבים שבהם הכלי מדפיס שאין תורים פנויים
    no_slots_phrases = ["no appointments", "not found", "אין תורים", "0 appointments"]
    if any(phrase in output.lower() for phrase in no_slots_phrases):
        print("No available appointments found.")
        return

    alert_text = (
        f"🦷 התפנה תור לשיננית במכבידנט!\n\n"
        f"{output}\n\n"
        f"לכניסה לאזור האישי:\n"
        f"https://maccabi-dent.com/%D7%94%D7%90%D7%96%D7%95%D7%A8-%D7%94%D7%90%D7%99%D7%A9%D7%99/"
    )
    send_telegram(alert_text)
    print("Telegram alert sent!")


if __name__ == "__main__":
    main()
