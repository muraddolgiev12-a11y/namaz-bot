import os
import json
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import pytz

CITY_URL = "https://sajda." + "com/ru/prayer-times/russia/ingushetiya-republic-nazran/523064"
TG_API = "https://api.telegram." + "org/bot"
TIMEZONE = "Europe/Moscow"

TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
STATE_FILE = "state.json"

# =====================================================================
# БЛОК АЗКАРОВ И РЕКОМЕНДАЦИЙ — ЗДЕСЬ МОЖНО ДОБАВЛЯТЬ И МЕНЯТЬ ТЕКСТЫ
# =====================================================================
AZKARS = {
    "morning": (
        "🌅 **Утренние азкары:**\n"
        "1. «Асбахна ва асбахаль-мульку лилляхи, валь-хамду лилляхи, ля иляха илляллаху вахдаху ля шарика лях...»\n"
        "2. «Аллахумма бика асбахна, ва бика амсайна, ва бика нахья, ва бика намуту ва иляйкан-нушур».\n"
        "3. Чтение сур Аль-Ихляс, Аль-Фаляк и Ан-Нас (по 3 раза)."
    ),
    "evening": (
        "🌇 **Вечерние азкары:**\n"
        "1. «Амсайна ва амсаль-мульку лилляхи, валь-хамду лилляхи, ля иляха илляллаху вахдаху ля шарика лях...»\n"
        "2. «Аллахумма бика амсайна, ва бика асбахна, ва бика нахья, ва бика намуту ва иляйкаль-масыр».\n"
        "3. Чтение сур Аль-Ихляс, Аль-Фаляк и Ан-Нас (по 3 раза)."
    ),
    "after_prayer": (
        "📿 **Азкары после обязательного намаза:**\n"
        "• «Астагфируллах» (3 раза).\n"
        "• «Аллахумма Антас-Саляму ва минкас-саляму, табаракта йа Заль-Джаляли валь-Икрам».\n"
        "• Субханаллах (33), Альхамдулиллях (33), Аллаху Акбар (34) + Аят аль-Курси."
    ),
    "before_sleep": (
        "🌙 **Подготовка ко сну (чтобы не проспать Тахаджуд):**\n"
        "Сейчас лучшее время завершить дела и лечь спать.\n\n"
        "**Рекомендации перед сном:**\n"
        "• Сделайте омовение (вуду) перед сном.\n"
        "• Прочитайте Аят аль-Курси и последние 2 аята суры Аль-Бакара.\n"
        "• Поставьте будильник за 15–20 минут до времени Тахаджуда и сделайте искреннее намерение встать."
    ),
    "tahajjud": (
        "✨ **Наступило время Тахаджуд-намаза (последняя треть ночи)!**\n\n"
        "**Рекомендации для этого благословенного времени:**\n"
        "• Совершите омовение и начните с 2 легких ракаатов.\n"
        "• Читайте Коран вдумчиво и не торопитесь в поясных и земных поклонах.\n"
        "• Делайте как можно больше дуа — в последнюю треть ночи Всевышний отвечает на мольбы просящих.\n"
        "• Завершите ночную молитву намазом Витр (если не совершили его после Иша) и просите прощения (истигфар) перед Фаджром."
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

    fajr_today = tz.localize(datetime.strptime(f"{today_str} {times['Фаджр']}", "%Y-%m-%d %H:%M"))
    maghrib_today = tz.localize(datetime.strptime(f"{today_str} {times['Магриб']}", "%Y-%m-%d %H:%M"))
    isha_today = tz.localize(datetime.strptime(f"{today_str} {times['Иша']}", "%Y-%m-%d %H:%M"))
    
    fajr_next = fajr_today + timedelta(days=1)
    night_duration = fajr_next - maghrib_today
    
    tahajjud_upcoming = fajr_next - (night_duration / 3)
    tahajjud_today_early = fajr_today - (night_duration / 3)
    sleep_reminder_dt = isha_today + timedelta(hours=1)

    schedule_text = (
        f"🕌 **Время намазов — Назрань ({now.strftime('%d.%m.%Y')}):**\n"
        f"• Фаджр: `{times['Фаджр']}` | Восход: `{times['Восход']}`\n"
        f"• Зухр: `{times['Зухр']}` | Аср: `{times['Аср']}`\n"
        f"• Магриб: `{times['Магриб']}` | Иша: `{times['Иша']}`\n"
        f"• Тахаджуд (последняя 1/3 ночи): `~{tahajjud_upcoming.strftime('%H:%M')}`"
    )

    events = []
    for prayer in ["Фаджр", "Зухр", "Аср", "Магриб", "Иша"]:
        p_dt = tz.localize(datetime.strptime(f"{today_str} {times[prayer]}", "%Y-%m-%d %H:%M"))
        if prayer == "Фаджр":
            azkar = AZKARS["morning"]
        elif prayer == "Аср":
            azkar = AZKARS["evening"]
        else:
            azkar = AZKARS["after_prayer"]
        text = f"⏰ **Наступило время намаза {prayer} ({times[prayer]})**\n\n{schedule_text}\n\n{azkar}"
        events.append((f"{today_str}_{prayer}", p_dt, text))

    sleep_text = (
        f"😴 **Пора готовиться ко сну!**\n"
        f"Начало последней трети ночи сегодня в **`{tahajjud_upcoming.strftime('%H:%M')}`** (Фаджр в `{times['Фаджр']}`).\n\n"
        f"{AZKARS['before_sleep']}"
    )
    events.append((f"{today_str}_SLEEP", sleep_reminder_dt, sleep_text))

    tahajjud_text = (
        f"🌌 **Время Тахаджуд-намаза ({tahajjud_today_early.strftime('%H:%M')})**\n"
        f"До намаза Фаджр (`{times['Фаджр']}`) осталось около {int((fajr_today - tahajjud_today_early).total_seconds() // 60)} минут.\n\n"
        f"{AZKARS['tahajjud']}"
    )
    events.append((f"{today_str}_TAHAJJUD", tahajjud_today_early, tahajjud_text))

    # Событие в 22:56 (по Москве / Назрани) — отправка "1"
    test_dt = tz.localize(datetime.strptime(f"{today_str} 22:56", "%Y-%m-%d %H:%M"))
    events.append((f"{today_str}_TEST_2256", test_dt, "1"))

    for event_key, event_dt, post_text in events:
        diff_minutes = (now - event_dt).total_seconds() / 60
        if 0 <= diff_minutes <= 12:
            if state.get("last_event") != event_key:
                delete_old_message(state.get("last_msg_id"))
                new_msg_id = send_new_message(post_text)
                if new_msg_id:
                    save_state({"last_msg_id": new_msg_id, "last_event": event_key})
                    print(f"Опубликовано: {event_key}")
            break

if __name__ == "__main__":
    main()
