import json
import os
import urllib.parse
import urllib.request

CLINICS = [
    {"name": "Herzliya", "id": "42"},
]

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
MACCABI_COOKIE = os.environ.get("MACCABI_COOKIE", "")
MACCABI_UZLC = os.environ.get("MACCABI_UZLC", "")

API_URL = "https://maccabi-dent.com/wp-admin/admin-ajax.php"


def send_telegram(message: str) -> None:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": message,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=data)
    urllib.request.urlopen(req, timeout=15)


def check_clinic(clinic_name: str, clinic_id: str) -> str | None:
    payload = urllib.parse.urlencode({
        "action": "pz_get_lines",
        "data[macabi_id]": clinic_id,
        "data[service_type]": "hygenist",
        "data[age]": "A",
        "paged": "1",
        "selecteddoc": "",
        "getnearby": "false",
        "updateminicalander": "true",
        "specificdate": "",
        "show_video": "",
        "show_straight_video": "regular",
    }).encode("utf-8")

    headers = {
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "en-US,en;q=0.9,he;q=0.8",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Origin": "https://maccabi-dent.com",
        "Referer": "https://maccabi-dent.com/%D7%94%D7%90%D7%96%D7%95%D7%A8-%D7%94%D7%90%D7%99%D7%A9%D7%99/%D7%AA%D7%99%D7%90%D7%95%D7%9D-%D7%AA%D7%95%D7%A8/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "X-Requested-With": "XMLHttpRequest",
        "Cookie": MACCABI_COOKIE,
    }
    if MACCABI_UZLC:
        headers["uzlc"] = MACCABI_UZLC

    req = urllib.request.Request(API_URL, data=payload, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            status = resp.status
            raw_body = resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        print(f"[{clinic_name}] Request error: {e}")
        return None

    print(f"[{clinic_name}] HTTP Status: {status}")
    print(f"[{clinic_name}] Raw response (first 1500 chars):\n{raw_body[:1500]}")

    try:
        data = json.loads(raw_body)
    except json.JSONDecodeError:
        print(f"[{clinic_name}] Response is not JSON (possibly WAF block or expired session).")
        return None

    lines = data.get("lines") if isinstance(data, dict) else None
    if lines:
        return f"📍 {clinic_name}: נמצאו תורים פנויים! ({len(lines)} תאריכים)"

    return None


def main() -> None:
    found_alerts = []

    for clinic in CLINICS:
        alert = check_clinic(clinic["name"], clinic["id"])
        if alert:
            found_alerts.append(alert)

    if not found_alerts:
        print("Finished check: no lines found or session expired.")
        return

    alert_text = (
        "🦷 התפנה תור לשיננית במכבידנט!\n\n"
        + "\n".join(found_alerts)
        + "\n\nלכניסה לאזור האישי:\n"
        "https://maccabi-dent.com/%D7%94%D7%90%D7%96%D7%95%D7%A8-%D7%94%D7%90%D7%99%D7%A9%D7%99/"
    )
    send_telegram(alert_text)
    print("Telegram alert sent!")


if __name__ == "__main__":
    main()
