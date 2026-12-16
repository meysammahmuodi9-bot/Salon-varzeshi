enter file contents here
import os
import json
import time
import urllib.request
import urllib.parse

TOKEN = os.getenv("BALE_TOKEN")
API = f"https://tapi.bale.ai/bot{TOKEN}/"

DATA_FILE = "reservations.json"
users = {}

def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def send(chat_id, text):
    data = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text
    }).encode()
    req = urllib.request.Request(API + "sendMessage", data=data)
    urllib.request.urlopen(req, timeout=20)

def handle(chat_id, text):
    text = text.strip()
    data = load_data()

    if text in ["/start", "شروع"]:
        users[chat_id] = {"step": "name"}
        send(chat_id, "به سامانه رزرو سالن ورزشی شهید ابراهیم هادی خوش آمدید.\nنام و نام خانوادگی خود را وارد کنید:")
        return

    if text == "/cancel":
        users.pop(chat_id, None)
        send(chat_id, "فرایند لغو شد.")
        return

    if chat_id not in users:
        send(chat_id, "برای شروع دستور /start را بفرستید.")
        return

    u = users[chat_id]
    if u["step"] == "name":
        u["name"] = text
        u["step"] = "phone"
        send(chat_id, "شماره تماس خود را وارد کنید:")
    elif u["step"] == "phone":
        if not text.isdigit() or len(text) < 10:
            send(chat_id, "شماره تماس معتبر وارد کنید:")
            return
        u["phone"] = text
        u["step"] = "team"
        send(chat_id, "نام تیم را وارد کنید یا بنویسید: بدون نام")
    elif u["step"] == "team":
        u["team"] = text
        u["step"] = "date"
        send(chat_id, "تاریخ رزرو را وارد کنید (مثلاً 1405/10/25):")
    elif u["step"] == "date":
        u["date"] = text
        u["step"] = "hour"
        send(chat_id, "ساعت شروع را وارد کنید (بین 8 تا 24):")
    elif u["step"] == "hour":
        try:
            hour = int(text)
            if hour < 8 or hour > 24:
                raise ValueError()
        except ValueError:
            send(chat_id, "ساعت باید عددی بین 8 تا 24 باشد:")
            return

        u["hour"] = hour
        u["step"] = "duration"
        send(chat_id, "مدت رزرو چند ساعت است؟ عدد ساعت را وارد کنید:")
    elif u["step"] == "duration":
        try:
            duration = int(text)
            if duration < 1 or duration > 17:
                raise ValueError()
        except ValueError:
            send(chat_id, "مدت رزرو باید عددی بین 1 تا 17 باشد:")
            return

        start = u["hour"]
        end = start + duration
        if end > 25:
            send(chat_id, "این رزرو از ساعت 1 شب عبور می‌کند. ساعت دیگری انتخاب کنید.")
            u["step"] = "hour"
            return

        key = u["date"]
        data.setdefault(key, [])

        for r in data[key]:
            if start < r["end"] and end > r["start"]:
                send(chat_id, "این زمان قبلاً رزرو یا مسدود شده است. /start را بزنید.")
                users.pop(chat_id, None)
                return

        reservation = {
            "name": u["name"],
            "phone": u["phone"],
            "team": u["team"],
            "start": start,
            "end": end,
            "status": "رزرو"
        }
        data[key].append(reservation)
        save_data(data)

        send(chat_id, f"درخواست شما ثبت شد.\nنام: {u['name']}\nتیم: {u['team']}\nتاریخ: {key}\nساعت: {start} تا {end}\nوضعیت: رزرو")
        users.pop(chat_id, None)

def main():
    if not TOKEN:
        raise RuntimeError("BALE_TOKEN تنظیم نشده است")

    offset = None
    while True:
        try:
            url = API + "getUpdates?timeout=30"
            if offset is not None:
                url += f"&offset={offset}"

            with urllib.request.urlopen(url, timeout=40) as response:
                result = json.loads(response.read().decode())

            for update in result.get("result", []):
                offset = update["update_id"] + 1
                message = update.get("message", {})
                chat = message.get("chat", {})
                text = message.get("text", "")

                if chat.get("id") is not None and text:
                    handle(str(chat["id"]), text)

        except Exception as e:
            print("Error:", e)
            time.sleep(5)

if __name__ == "__main__":
    main()
