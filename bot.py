import os, json, random, requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import pytz

TG_API = "https://api.telegram." + "org/bot"
TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
NEW_CITY = os.getenv("NEW_CITY", "").strip()
STATE_FILE = "state.json"

CITIES = {
    "nazran": {"name": "Назрань", "url": "https://sajda." + "com/ru/prayer-times/russia/ingushetiya-republic-nazran/523064", "tz": "Europe/Moscow"},
    "moscow": {"name": "Москва", "url": "https://sajda." + "com/ru/prayer-times/russia/moscow/524901", "tz": "Europe/Moscow"}
}

DAILY_ZIKRS = [
    ("Субханаллахи ва бихамдихи, Субханаллахиль-'Азым", "Слава Аллаху и хвала Ему, Слава Аллаху Великому"),
    ("Астагфируллаха ва атубу иляйхи", "Прошу прощения у Аллаха и каюсь перед Ним"),
    ("Аллахумма салли ва саллим 'аля набиййина Мухаммад", "О Аллах, благослови и приветствуй нашего Пророка Мухаммада ﷺ"),
    ("Ля хауля ва ля куввата илля биллях", "Нет мощи и силы ни у кого, кроме Аллаха")
]

AZKARS = {
    "morning": "🌅 **Утренние азкары для Миланы:**\n1. «Асбахна ва асбахаль-мульку лилляхи...»\n2. «Аллахумма бика асбахна ва бика амсайна...»\n3. Суры Аль-Ихляс, Аль-Фаляк, Ан-Нас (по 3 раза).",
    "evening": "🌇 **Вечерние азкары для Миланы:**\n1. «Амсайна ва амсаль-мульку лилляхи...»\n2. «Аллахумма бика амсайна ва бика асбахна...»\n3. Суры Аль-Ихляс, Аль-Фаляк, Ан-Нас (по 3 раза).",
    "after_prayer": "📿 **Азкары после намаза:**\n• «Астагфируллах» (3 раза) • Субханаллах (33), Альхамдулиллях (33), Аллаху Акбар (34) + Аят аль-Курси.",
    "before_sleep": "🌙 **Милана, оптимальное время лечь спать (чтобы не проспать Тахаджуд):**\n• Сделай вуду перед сном, прочитай Аят аль-Курси и последние 2 аята суры Аль-Бакара.\n• Поставь будильник за 15 минут до времени Тахаджуда.",
    "tahajjud": "✨ **Милана, пора вставать на Тахаджуд-намаз (последняя треть ночи)!**\n• Соверши омовение, начни с 2 лёгких ракаатов и попроси у Аллаха всё, что желает твоё сердце."
}

def get_city_data(city_key):
    city = CITIES.get(city_key, CITIES["nazran"])
    soup = BeautifulSoup(requests.get(city["url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=15).text, "html.parser")
    tz = pytz.timezone(city["tz"])
    now = datetime.now(tz)
    today_day, today_str = str(now.day), now.strftime("%Y-%m-%d")
    times = None
    for row in soup.select("table tr"):
        cols = [c.text.strip() for c in row.find_all("td")]
        if len(cols) >= 7:
            c_day, c_fajr, c_sun, c_dhuhr, c_asr, c_maghrib, c_isha, *rest = cols
            if f" {today_day} " in f" {c_day} ":
                times = {"Фаджр": c_fajr, "Восход": c_sun, "Зухр": c_dhuhr, "Аср": c_asr, "Магриб": c_maghrib, "Иша": c_isha}
                break
    if not times:
        return None
    fajr = tz.localize(datetime.strptime(f"{today_str} {times['Фаджр']}", "%Y-%m-%d %H:%M"))
    maghrib = tz.localize(datetime.strptime(f"{today_str} {times['Магриб']}", "%Y-%m-%d %H:%M"))
    isha = tz.localize(datetime.strptime(f"{today_str} {times['Иша']}", "%Y-%m-%d %H:%M"))
    night = (fajr + timedelta(days=1)) - maghrib
    tahajjud_up = (fajr + timedelta(days=1)) - (night / 3)
    tahajjud_early = fajr - (night / 3)
    sched = f"🕌 **Время намазов — {city['name']} ({now.strftime('%d.%m.%Y')}):**\n• Фаджр: `{times['Фаджр']}` | Восход: `{times['Восход']}`\n• Зухр: `{times['Зухр']}` | Аср: `{times['Аср']}`\n• Магриб: `{times['Магриб']}` | Иша: `{times['Иша']}`\n• Тахаджуд (1/3 ночи): `~{tahajjud_up.strftime('%H:%M')}`"
    return {"name": city["name"], "tz": tz, "now": now, "today": today_str, "times": times, "sched": sched, "fajr": fajr, "maghrib": maghrib, "t_up": tahajjud_up, "t_early": tahajjud_early, "sleep": isha + timedelta(hours=1)}
def build_text(city_key, ev_type):
    d = get_city_data(city_key)
    if not d:
        return "Ошибка загрузки расписания"
    t, s = d["times"], d["sched"]
    if ev_type == "TEST_SUNNAT":
        return f"🧪 **ТЕСТ: Милана, наступило время Суннат-намаза (02:27) — {d['name']}**\n\n{s}\n\n{AZKARS['after_prayer']}"
    if ev_type in ["Фаджр", "Зухр", "Аср", "Магриб", "Иша"]:
        az = AZKARS["morning"] if ev_type == "Фаджр" else (AZKARS["evening"] if ev_type == "Аср" else AZKARS["after_prayer"])
        return f"⏰ **Милана, наступило время намаза {ev_type} ({t[ev_type]}) — {d['name']}**\n\n{s}\n\n{az}"
    if ev_type == "SLEEP":
        return f"😴 **Оптимальное время лечь спать ({d['name']})!**\nТахаджуд сегодня в **`{d['t_up'].strftime('%H:%M')}`** (Фаджр в `{t['Фаджр']}`).\n\n{AZKARS['before_sleep']}"
    if ev_type == "TAHAJJUD":
        mins = int((d['fajr'] - d['t_early']).total_seconds() // 60)
        return f"🌌 **Пора вставать на Тахаджуд ({d['t_early'].strftime('%H:%M')}) — {d['name']}**\nДо Фаджра (`{t['Фаджр']}`) осталось {mins} мин.\n\n{AZKARS['tahajjud']}"
    return s

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            st = json.load(f)
            st.setdefault("active_city", "nazran")
            return st
    return {"last_msg_id": None, "last_zikr_id": None, "last_zikr_hour": "", "last_event": "", "event_type": "Фаджр", "active_city": "nazran", "quest_sent": 0, "quest_date": "", "friday_msg_id": None, "friday_date": ""}

def save_state(st):
    with open(STATE_FILE, "w") as f:
        json.dump(st, f)

def main():
    st = load_state()
    if NEW_CITY in CITIES:
        st["active_city"] = NEW_CITY
        if st.get("last_msg_id"):
            requests.post(f"{TG_API}{TOKEN}/deleteMessage", json={"chat_id": CHAT_ID, "message_id": st["last_msg_id"]})
        res = requests.post(f"{TG_API}{TOKEN}/sendMessage", json={"chat_id": CHAT_ID, "text": build_text(NEW_CITY, st.get("event_type", "Фаджр")), "parse_mode": "Markdown"}).json()
        if res.get("result", {}).get("message_id"):
            st["last_msg_id"] = res["result"]["message_id"]
        save_state(st)
        return

    city = st.get("active_city", "nazran")
    d = get_city_data(city)
    if not d:
        return
    now, today, t = d["now"], d["today"], d["times"]
    state_changed = False

    if st.get("quest_date") != today:
        st["quest_date"] = today
        st["quest_sent"] = 0
        state_changed = True

    events = [(f"{today}_{city}_{p}", p, d["tz"].localize(datetime.strptime(f"{today} {t[p]}", "%Y-%m-%d %H:%M"))) for p in ["Фаджр", "Зухр", "Аср", "Магриб", "Иша"]]
    events.append((f"{today}_{city}_SLEEP", "SLEEP", d["sleep"]))
    events.append((f"{today}_{city}_TAHAJJUD", "TAHAJJUD", d["t_early"]))
    events.append((f"{today}_{city}_TEST_SUNNAT", "TEST_SUNNAT", d["tz"].localize(datetime.strptime(f"{today} 02:27", "%Y-%m-%d %H:%M"))))

    for key, ev_type, ev_dt in events:
        if 0 <= (now - ev_dt).total_seconds() / 60 <= 25:
            if st.get("last_event") != key:
                if st.get("last_msg_id"):
                    requests.post(f"{TG_API}{TOKEN}/deleteMessage", json={"chat_id": CHAT_ID, "message_id": st["last_msg_id"]})
                res = requests.post(f"{TG_API}{TOKEN}/sendMessage", json={"chat_id": CHAT_ID, "text": build_text(city, ev_type), "parse_mode": "Markdown"}).json()
                if res.get("result", {}).get("message_id"):
                    st["last_msg_id"] = res["result"]["message_id"]
                    st["last_event"] = key
                    st["event_type"] = ev_type
                    state_changed = True
            break

    hour_key = now.strftime("%Y-%m-%d_%H")
    if d["fajr"] <= now < d["maghrib"]:
        if st.get("last_zikr_hour") != hour_key:
            if st.get("last_zikr_id"):
                requests.post(f"{TG_API}{TOKEN}/deleteMessage", json={"chat_id": CHAT_ID, "message_id": st["last_zikr_id"]})
            st["quest_sent"] = st.get("quest_sent", 0) + 1
            zikr_ar, zikr_ru = random.choice(DAILY_ZIKRS)
            zikr_text = f"🌸 **Милана, дневное задание №{st['quest_sent']} ({now.strftime('%H:00')}):**\n\n«**{zikr_ar}**»\n_{zikr_ru}_\n\n🔁 **Задание:** прочитать **3 раза**."
            z_res = requests.post(f"{TG_API}{TOKEN}/sendMessage", json={"chat_id": CHAT_ID, "text": zikr_text, "parse_mode": "Markdown", "reply_markup": {"inline_keyboard": [[{"text": "✅ Прочитано (3 раза)", "callback_data": "quest_done"}], [{"text": "🩷 Открыть Счётчик", "url": "https://t." + "me/mllnxx88_bot/tasbih"}]]}}).json()
            if z_res.get("result", {}).get("message_id"):
                st["last_zikr_id"] = z_res["result"]["message_id"]
                st["last_zikr_hour"] = hour_key
                state_changed = True
    elif now >= d["maghrib"] and st.get("last_summary_date") != today:
        if st.get("last_zikr_id"):
            requests.post(f"{TG_API}{TOKEN}/deleteMessage", json={"chat_id": CHAT_ID, "message_id": st["last_zikr_id"]})
            st["last_zikr_id"] = None
        total = st.get("quest_sent", 0)
        summary_text = f"🌙 **Итог дня поминания Аллаха ({now.strftime('%d.%m.%Y')}):**\n\nСегодня было отправлено заданий: **{total}**.\n✨ **Ма ша Аллах, ты большая молодец, Милана!** Пусть Всевышний Аллах примет каждое твоё поминание, наполнит твоё сердце светом имана, спокойствием и баракатом, укрепит тебя на прямом пути и дарует счастье в обоих мирах! Амин 🤲🌸"
        requests.post(f"{TG_API}{TOKEN}/sendMessage", json={"chat_id": CHAT_ID, "text": summary_text, "parse_mode": "Markdown", "reply_markup": {"inline_keyboard": [[{"text": "🤲 Амин (закрыть)", "callback_data": "delete_me"}]]}})
        st["last_summary_date"] = today
        state_changed = True

    if now.weekday() == 4:
        if st.get("friday_date") != today:
            if st.get("friday_msg_id"):
                requests.post(f"{TG_API}{TOKEN}/deleteMessage", json={"chat_id": CHAT_ID, "message_id": st["friday_msg_id"]})
            friday_text = "Сегодня пятница! Не упустим возможность увеличить количество благих дел и помянуть нашего Пророка ﷺ.\n\n🤲 **Аллахумма салли ’аля Мухаммадин ва ’аля али Мухаммадин ва саллим**\n_(О Аллах, благослови Мухаммада и семейство Мухаммада и ниспошли им мир)_\n\nПусть этот день принесёт свет и благодать в каждый дом!"
            f_res = requests.post(f"{TG_API}{TOKEN}/sendMessage", json={"chat_id": CHAT_ID, "text": friday_text, "parse_mode": "Markdown"}).json()
            if f_res.get("result", {}).get("message_id"):
                st["friday_msg_id"] = f_res["result"]["message_id"]
                st["friday_date"] = today
                state_changed = True
    else:
        if st.get("friday_msg_id"):
            requests.post(f"{TG_API}{TOKEN}/deleteMessage", json={"chat_id": CHAT_ID, "message_id": st["friday_msg_id"]})
            st["friday_msg_id"] = None
            state_changed = True

    if state_changed:
        save_state(st)

if __name__ == "__main__":
    main()
