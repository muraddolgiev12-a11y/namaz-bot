import os
import sys
import json
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import pytz

TG_API = "https://api.telegram." + "org/bot"
TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
STATE_FILE = "state.json"

CITIES = {
    "nazran": {
        "name": "Назрань",
        "url": "https://sajda." + "com/ru/prayer-times/russia/ingushetiya-republic-nazran/523064",
        "tz": "Europe/Moscow"
    },
    "moscow": {
        "name": "Москва",
        "url": "https://sajda." + "com/ru/prayer-times/russia/moscow/524901",
        "tz": "Europe/Moscow"
    }
}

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
        "• Поставьте будильник за 15–20 минут до времени Тахаджуда."
    ),
    "tahajjud": (
        "✨ **Наступило время Тахаджуд-намаза (последняя треть ночи)!**\n\n"
        "**Рекомендации для этого времени:**\n"
        "• Совершите омовение и начните с 2 легких ракаатов.\n"
        "• Читайте Коран вдумчиво и не торопитесь в поклонах.\n"
        "• Делайте как можно больше дуа — в последнюю треть ночи Всевышний отвечает на мольбы."
    )
}

def get_pinned_keyboard(active_city):
    city_name = CITIES.get(active_city, CITIES["nazran"])["name"]
    return {
        "inline_keyboard": [[
            {"text": f"📍 Город: {city_name} (нажмите для смены)", "callback_data": "open_location"}
        ]]
    }

def get_location_keyboard(active_city):
    n_label = "✅ Назрань" if active_city == "nazran" else "🕌 Назрань"
    m_label = "✅ Москва" if active_city == "moscow" else "🏙 Москва"
    return {
        "inline_keyboard": [[
            {"text": n_label, "callback_data": "setcity_nazran"},
            {"text": m_label, "callback_data": "setcity_moscow"}
        ]]
    }

def get_city_data(city_key):
    city = CITIES.get(city_key, CITIES["nazran"])
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(city["url"], headers=headers, timeout=15)
    soup = BeautifulSoup(response.text, "html.parser")
    
    tz = pytz.timezone(city["tz"])
    now = datetime.now(tz)
    today_day = str(now.day)
    today_str = now.strftime("%Y-%m-%d")
    
    times = None
    for row in soup.select("table tr"):
        cols = [c.text.strip() for c in row.find_all("td")]
        if cols and f" {today_day} " in f" {cols[0]} ":
            times = {
                "Фаджр": cols[1], "Восход": cols[2], "Зухр": cols[3],
                "Аср": cols[4], "Магриб": cols[5], "Иша": cols[6]
            }
            break
    if not times:
        return None

    fajr_today = tz.localize(datetime.strptime(f"{today_str} {times['Фаджр']}", "%Y-%m-%d %H:%M"))
    maghrib_today = tz.localize(datetime.strptime(f"{today_str} {times['Магриб']}", "%Y-%m-%d %H:%M"))
    isha_today = tz.localize(datetime.strptime(f"{today_str} {times['Иша']}", "%Y-%m-%d %H:%M"))
    
    fajr_next = fajr_today + timedelta(days=1)
    night_duration = fajr_next - maghrib_today
    tahajjud_upcoming = fajr_next - (night_duration / 3)
    tahajjud_today_early = fajr_today - (night_duration / 3)
    sleep_reminder_dt = isha_today + timedelta(hours=1)

    schedule_text = (
        f"🕌 **Время намазов — {city['name']} ({now.strftime('%d.%m.%Y')}):**\n"
        f"• Фаджр: `{times['Фаджр']}` | Восход: `{times['Восход']}`\n"
        f"• Зухр: `{times['Зухр']}` | Аср: `{times['Аср']}`\n"
        f"• Магриб: `{times['Магриб']}` | Иша: `{times['Иша']}`\n"
        f"• Тахаджуд (последняя 1/3 ночи): `~{tahajjud_upcoming.strftime('%H:%M')}`"
    )
    return {
        "city_name": city["name"], "tz": tz, "now": now, "today_str": today_str,
        "times": times, "schedule_text": schedule_text,
        "fajr_today": fajr_today, "tahajjud_upcoming": tahajjud_upcoming,
        "tahajjud_today_early": tahajjud_today_early, "sleep_reminder_dt": sleep_reminder_dt
    }

def build_post_text(city_key, event_type):
    data = get_city_data(city_key)
    if not data:
        return "Ошибка загрузки расписания"
    times = data["times"]
    sched = data["schedule_text"]
    
    if event_type in ["Фаджр", "Зухр", "Аср", "Магриб", "Иша"]:
        azkar = AZKARS["morning"] if event_type == "Фаджр" else (AZKARS["evening"] if event_type == "Аср" else AZKARS["after_prayer"])
        return f"⏰ **Наступило время намаза {event_type} ({times[event_type]}) — {data['city_name']}**\n\n{sched}\n\n{azkar}"
    elif event_type == "SLEEP":
        return (
            f"😴 **Пора готовиться ко сну ({data['city_name']})!**\n"
            f"Начало последней трети ночи сегодня в **`{data['tahajjud_upcoming'].strftime('%H:%M')}`** (Фаджр в `{times['Фаджр']}`).\n\n"
            f"{AZKARS['before_sleep']}"
        )
    elif event_type == "TAHAJJUD":
        mins = int((data['fajr_today'] - data['tahajjud_today_early']).total_seconds() // 60)
        return (
            f"🌌 **Время Тахаджуд-намаза ({data['tahajjud_today_early'].strftime('%H:%M')}) — {data['city_name']}**\n"
            f"До намаза Фаджр (`{times['Фаджр']}`) осталось около {mins} минут.\n\n"
            f"{AZKARS['tahajjud']}"
        )
    return sched

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            data = json.load(f)
            if "active_city" not in data:
                data["active_city"] = "nazran"
            return data
    return {"last_msg_id": None, "pinned_msg_id": None, "last_event": "", "event_type": "Фаджр", "update_offset": 0, "active_city": "nazran"}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)

def ensure_pinned_button(state):
    if state.get("pinned_msg_id"):
        return
    active_city = state.get("active_city", "nazran")
    res = requests.post(f"{TG_API}{TOKEN}/sendMessage", json={
        "chat_id": CHAT_ID,
        "text": "⚙️ **Управление расписанием намазов:**\nНажмите на кнопку ниже, чтобы выбрать город.",
        "parse_mode": "Markdown",
        "reply_markup": get_pinned_keyboard(active_city)
    }).json()
    
    pin_id = res.get("result", {}).get("message_id")
    if pin_id:
        requests.post(f"{TG_API}{TOKEN}/pinChatMessage", json={
            "chat_id": CHAT_ID,
            "message_id": pin_id,
            "disable_notification": True
        })
        state["pinned_msg_id"] = pin_id
        save_state(state)

def handle_commands_and_buttons():
    state = load_state()
    ensure_pinned_button(state)
    
    offset = state.get("update_offset", 0)
    res = requests.get(f"{TG_API}{TOKEN}/getUpdates", params={"offset": offset, "timeout": 5}).json()
    updates = res.get("result", [])
    if not updates:
        return

    changed = False
    for upd in updates:
        state["update_offset"] = upd["update_id"] + 1
        changed = True

        msg = upd.get("channel_post") or upd.get("message")
        if msg and msg.get("text", "").startswith("/location"):
            sender_chat_id = msg.get("chat", {}).get("id")
            sender_msg_id = msg.get("message_id")
            requests.post(f"{TG_API}{TOKEN}/deleteMessage", json={"chat_id": sender_chat_id, "message_id": sender_msg_id})
            
            active_city = state.get("active_city", "nazran")
            requests.post(f"{TG_API}{TOKEN}/sendMessage", json={
                "chat_id": sender_chat_id,
                "text": f"📍 Текущий город: **{CITIES[active_city]['name']}**\nВыберите город:",
                "parse_mode": "Markdown",
                "reply_markup": get_location_keyboard(active_city)
            })

        cb = upd.get("callback_query")
        if not cb:
            continue

        cb_data = cb.get("data")
        cb_msg = cb.get("message", {})
        cb_chat_id = cb_msg.get("chat", {}).get("id")
        cb_msg_id = cb_msg.get("message_id")

        if cb_data == "open_location":
            active_city = state.get("active_city", "nazran")
            requests.post(f"{TG_API}{TOKEN}/editMessageReplyMarkup", json={
                "chat_id": cb_chat_id,
                "message_id": cb_msg_id,
                "reply_markup": get_location_keyboard(active_city)
            })
            requests.post(f"{TG_API}{TOKEN}/answerCallbackQuery", json={"callback_query_id": cb["id"]})

        elif cb_data in ["setcity_nazran", "setcity_moscow"]:
            new_city = cb_data.replace("setcity_", "")
            state["active_city"] = new_city
            
            if cb_msg_id == state.get("pinned_msg_id"):
                requests.post(f"{TG_API}{TOKEN}/editMessageReplyMarkup", json={
                    "chat_id": cb_chat_id,
                    "message_id": cb_msg_id,
                    "reply_markup": get_pinned_keyboard(new_city)
                })
