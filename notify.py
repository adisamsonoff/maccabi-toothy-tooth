import datetime
import json
import os
import urllib.error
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
    # Telegram caps a single message at 4096 characters
    data = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": message[:4000],
    }).encode("utf-8")
    req = urllib.request.Request(url, data=data)
    urllib.request.urlopen(req, timeout=15)


def format_slots(lines: dict) -> list[str]:
    formatted = []
    # Sort epoch timestamps chronologically so the earliest appointment is first
    for epoch_str in sorted(lines.keys(), key=lambda x: int(x) if str(x).isdigit() else 0):
        date_block = lines[epoch_str]
        if str(epoch_str).isdigit():
            dt = datetime.datetime.fromtimestamp(int(epoch_str), tz=datetime.timezone.utc)
            date_label = dt.strftime("%d/%m/%Y")
        else:
            date_label = str(epoch_str)

        times = []
        if isinstance(date_block, dict):
            for slot in date_block.values():
                if isinstance(slot, dict):
                    t = slot.get("time", "")
                    inner = slot.get("lines") or []
                    doc = inner[0].get("doctor_name", "") if inner and isinstance(inner[0], dict) else ""
                    times.append(f"{t} ({doc})" if doc else t)

        if times:
            formatted.append(f"• {date_label}: {', '.join(times)}")
        else:
            formatted.append(f"• {date_label}")

    return formatted


def check_clinic(clinic_name: str, clinic_id: str) -> tuple[str | None, bool]:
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
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36",
        "X-Requested-With": "XMLHttpRequest",
        "sec-ch-ua": '"Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "Cookie": MACCABI_COOKIE,
    }
    if MACCABI_UZLC:
        headers["uzlc"] = MACCABI_UZLC

    req = urllib.request.Request(API_URL, data=payload, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            status = resp.status
            raw_body = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        print(f"[{clinic_name}] HTTP Error {e.code}: {e.reason}")
        print(f"[{clinic_name}] Full Error Response:\n{err_body[:3000]}")
        return None, True
    except Exception as e:
        print(f"[{clinic_name}] Request error: {e}")
        return None, False

    print(f"[{clinic_name}] HTTP Status: {status}")
    print(f"[{clinic_name}] Full Response:\n{raw_body[:3000]}")

    try:
        data = json.loads(raw_body)
    except json.JSONDecodeError:
        print(f"[{clinic_name}] Non-JSON response (WAF block or expired session).")
        return None, True

    if not isinstance(data, dict):
        # WordPress admin-ajax returns "0" or "-1" when session/nonce is invalid
        print(f"[{clinic_name}] Unexpected response value (likely expired session).")
        return None, True

    lines = data.get("lines")
    if isinstance(lines, dict) and lines:
        slots_list = format_slots(lines)
        return f"📍 {clinic_name} ({len(slots_list)} ימים פנויים):\n" + "\n".join(slots_list), False

    return None, False


def main() -> None:
    if not MACCABI_COOKIE:
        print("ERROR: MACCABI_COOKIE environment variable is empty!")
        return

    found_alerts = []
    session_expired = False

    for clinic in CLINICS:
        alert, expired = check_clinic(clinic["name"], clinic["id"])
        if alert:
            found_alerts.append(alert)
        if expired:
            session_expired = True

    if found_alerts:
        alert_text = (
            "🦷 כל התורים הפנויים לשיננית במכבידנט:\n\n"
            + "\n\n".join(found_alerts)
            + "\n\nלכניסה לאזור האישי:\n"
            "https://maccabi-dent.com/%D7%94%D7%90%D7%96%D7%95%D7%A8-%D7%94%D7%90%D7%99%D7%A9%D7%99/"
        )
        send_telegram(alert_text)
        print("Telegram alert sent!")
    elif session_expired:
        send_telegram("⚠️ הסשן במכבידנט פג תוקף או נחסם — יש להתחבר מחדש ולעדכן את MACCABI_COOKIE.")
        print("Sent session expired alert.")
    else:
        print("Finished check: 0 appointments available.")


if __name__ == "__main__":
    main()
