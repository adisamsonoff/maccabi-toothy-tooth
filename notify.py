import os
import subprocess
import urllib.parse
import urllib.request

# Add as many clinics as you want to monitor
CLINICS = [
    {"name": "תל אביב - מתחם שוק בצלאל", "id": "1"},
    {"name": "רמת השרון", "id": "10"},
    {"name": "הרצליה", "id": "42"},
]

# Number of days ahead to search
DAYS_AHEAD = 300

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


def check_clinic(clinic_name: str, clinic_id: str) -> str | None:
    # Adjust --clinic / --days if the repo's README uses different flag names
    command = f"node index.js --clinic {clinic_id} --days {DAYS_AHEAD}"
    result = subprocess.run(
        command,
        shell=True,
        capture_output=True,
        text=True,
    )
    output = (result.stdout or "").strip()
    print(f"[{clinic_name}] Tool output:", output)

    if not output:
        return None

    no_slots_phrases = ["no appointments", "not found", "אין תורים", "0 appointments"]
    if any(phrase in output.lower() for phrase in no_slots_phrases):
        return None

    return f"📍 {clinic_name}:\n{output}"


def main() -> None:
    found_alerts = []

    for clinic in CLINICS:
        alert = check_clinic(clinic["name"], clinic["id"])
        if alert:
            found_alerts.append(alert)

    if not found_alerts:
        print("No available appointments found across all clinics.")
        return

    alert_text = (
        "🦷 התפנה תור לשיננית במכבידנט!\n\n"
        + "\n\n".join(found_alerts)
        + "\n\nלכניסה לאזור האישי:\n"
        "https://maccabi-dent.com/%D7%94%D7%90%D7%96%D7%95%D7%A8-%D7%94%D7%90%D7%99%D7%A9%D7%99/"
    )
    send_telegram(alert_text)
    print("Telegram alert sent!")


if __name__ == "__main__":
    main()
