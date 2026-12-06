import os
import subprocess
import urllib.parse
import urllib.request

CLINICS = [
    {"name": "Herzliya", "id": "42"},
]

DAYS_AHEAD = 300

# Update this template to match the exact usage in the repo's README.md
# Examples:
# "node index.js --clinic {clinic_id} --days {days}"
# "node index.js -c {clinic_id} -d {days}"
# "node index.js {clinic_id} {days}"
COMMAND_TEMPLATE = "node index.js --clinic {clinic_id} --days {days}"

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
    command = COMMAND_TEMPLATE.format(clinic_id=clinic_id, days=DAYS_AHEAD)
    print(f"[{clinic_name}] Running: {command}")

    result = subprocess.run(
        command,
        shell=True,
        capture_output=True,
        text=True,
    )
    output = (result.stdout or "").strip()
    errors = (result.stderr or "").strip()

    print(f"[{clinic_name}] Exit code: {result.returncode}")
    print(f"[{clinic_name}] STDOUT: {output}")
    if errors:
        print(f"[{clinic_name}] STDERR: {errors}")

    if result.returncode != 0 or not output:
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
