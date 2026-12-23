import os
import json
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import pytz

CITY_URL = "https://sajda." + "com/ru/prayer-times/russia/ingushetiya-republic-nazran/523064"
TG_API = "https://api.telegram." + "org/bot"
TIMEZONE = "Europe/Moscow"

TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
STATE_FILE = "state.json"

AZKARS = {
    "morning": (
        "🌅 **Утренний зикр:**\n"
        "«Асбахна ва асбахаль-мульку лилляхи, валь-хамду лилляхи, ля иляха илляллаху вахдаху ля шарика лях...»"
    ),
    "evening": (
        "🌇 **Вечерний зикр:**\n"
        "«Амсайна ва амсаль-мульку лилляхи, валь-хамду лилляхи, ля иляха илляллаху вахдаху ля шарика лях...»"
    ),
    "after_prayer": (
        "📿 **Зикр после намаза:**\n"
        "«Астагфируллах» (3 раза).\n"
        "«Аллахумма Антас-Саляму ва минкас-саляму, табаракта йа Заль-Джаляли валь-Икрам»."
    )
}

def get_prayer_times():
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(CITY_URL, headers=headers, timeout=15)
    soup = BeautifulSoup(response.text, "html.parser")
    
    tz = pytz.timezone(TIMEZONE)
    today_day = str(datetime.now(tz).day)
    
    rows = soup.select("table tr")
    for row in rows:
        cols = [c.text.strip() for c in row.find_all("td")]
        if cols and f" {today_day} " in f" {cols[0]} ":
            return {
                "Фаджр": cols[1],
                "Восход": cols[2],
                "Зухр": cols[3],
                "Аср": cols[4],
                "Магриб": cols[5],
                "Иша": cols[6]
            }
    return None

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {"last_msg_id": None, "last_event": ""}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)

def delete_old_message(msg_id):
    if not msg_id:
        return
    url = f"{TG_API}{TOKEN}/deleteMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "message_id": msg_id})

def send_new_message(text):
    url = f"{TG_API}{TOKEN}/sendMessage"
    res = requests.post(url, json={
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "Markdown"
    }).json()
    return res.get("result", {}).get("message_id")

def main():
    tz = pytz.timezone(TIMEZONE)
    now = datetime.now(tz)
    today_str = now.strftime("%Y-%m-%d")
    
    times = get_prayer_times()
    if not times:
        print("Не удалось получить расписание с сайта")
        return

    state = load_state()
    
    schedule_text = (
        f"🕌 **Время намазов — Назрань ({now.strftime('%d.%m.%Y')}):**\n\n"
        f"• Фаджр: `{times['Фаджр']}`\n"
        f"• Восход: `{times['Восход']}`\n"
        f"• Зухр: `{times['Зухр']}`\n"
        f"• Аср: `{times['Аср']}`\n"
        f"• Магриб: `{times['Магриб']}`\n"
        f"• Иша: `{times['Иша']}`"
    )

    event_key = None
    post_text = None

    for prayer, p_time in times.items():
        if prayer == "Восход":
            continue
        p_dt = tz.localize(datetime.strptime(f"{today_str} {p_time}", "%Y-%m-%d %H:%M"))
        diff_minutes = (now - p_dt).total_seconds() / 60
        
        if 0 <= diff_minutes <= 12:
            event_key = f"{today_str}_{prayer}"
            if prayer == "Фаджр":
                azkar = AZKARS["morning"]
            elif prayer == "Аср":
                azkar = AZKARS["evening"]
            else:
                azkar = AZKARS["after_prayer"]
                
            post_text = f"⏰ **Наступило время намаза {prayer} ({p_time})**\n\n{schedule_text}\n\n{azkar}"
            break

    if event_key and state.get("last_event") != event_key:
        delete_old_message(state.get("last_msg_id"))
        new_msg_id = send_new_message(post_text)
        if new_msg_id:
            save_state({"last_msg_id": new_msg_id, "last_event": event_key})
            print(f"Опубликовано: {event_key}")

if __name__ == "__main__":
    main()
