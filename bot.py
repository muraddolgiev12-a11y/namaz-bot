import os, json, random, requests
from datetime import datetime, timedelta
import pytz

TG_API = "https://api.telegram." + "org/bot"
PRAYER_API = "https://api.aladhan." + "com/v1/timings"
TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
NEW_CITY = os.getenv("NEW_CITY", "").strip()
STATE_FILE = "state.json"

CITIES = {
    "nazran": {"name": "Назрань", "lat": 43.2167, "lon": 44.7667, "tz": "Europe/Moscow"},
    "moscow": {"name": "Москва", "lat": 55.7558, "lon": 37.6173, "tz": "Europe/Moscow"}
}

DAILY_ZIKRS = [
    ("Субханаллахи ва бихамдихи, Субханаллахиль-'Азым", "Слава Аллаху и хвала Ему, Слава Аллаху Великому", 3),
    ("Астагфируллаха ва атубу иляйхи", "Прошу прощения у Аллаха и каюсь перед Ним", 3),
    ("Аллахумма салли ва саллим 'аля набиййина Мухаммад", "О Аллах, благослови и приветствуй нашего Пророка Мухаммада ﷺ", 3),
    ("Ля хауля ва ля куввата илля биллях", "Нет мощи и силы ни у кого, кроме Аллаха", 3),
    ("Субханаллах • Альхамдулиллях • Аллаху Акбар", "Слава Аллаху • Хвала Аллаху • Аллах Велик", 3)
]

AZKARS = {
    "morning": "🌅 **Утренние азкары и зикр:**\n• «Асбахна ва асбахаль-мульку лилляхи...» (1 раз)\n• «Аллахумма бика асбахна ва бика амсайна...» (1 раз)\n• Суры Аль-Ихляс, Аль-Фаляк, Ан-Нас (по 3 раза).",
    "evening": "🌇 **Вечерние азкары и зикр:**\n• «Амсайна ва амсаль-мульку лилляхи...» (1 раз)\n• «Аллахумма бика амсайна ва бика асбахна...» (1 раз)\n• Суры Аль-Ихляс, Аль-Фаляк, Ан-Нас (по 3 раза).",
    "after_prayer": "📿 **Зикр после намаза:**\n• «Астагфируллах» (3 раза)\n• «Субханаллах» (33 раза), «Альхамдулиллях» (33 раза), «Аллаху Акбар» (34 раза)\n• Аят аль-Курси (1 раз).",
    "before_sleep": "🌙 **Оптимальное время лечь спать (чтобы не проспать Тахаджуд):**\n• Сделай вуду перед сном, прочитай Аят аль-Курси (1 раз) и последние 2 аята суры Аль-Бакара (1 раз).\n• Поставь будильник за 15 минут до времени Тахаджуда.",
    "tahajjud": "✨ **Пора вставать на Тахаджуд-намаз (последняя треть ночи)!**\n• Соверши омовение, начни с 2 лёгких ракаатов и попроси у Аллаха всё, что желает твоё сердце."
}

def get_city_data(city_key):
    city = CITIES.get(city_key, CITIES["nazran"])
    res = requests.get(f"{PRAYER_API}?latitude={city['lat']}&longitude={city['lon']}&method=3", timeout=15).json()
    if res.get("code") != 200:
        return None
    raw = res["data"]["timings"]
    times = {
        "Фаджр": raw["Fajr"][:5],
        "Восход": raw["Sunrise"][:5],
        "Зухр": raw["Dhuhr"][:5],
        "Аср": raw["Asr"][:5],
        "Магриб": raw["Maghrib"][:5],
        "Иша": raw["Isha"][:5]
    }
    tz = pytz.timezone(city["tz"])
    now = datetime.now(tz)
    today_str = now.strftime("%Y-%m-%d")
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
    if ev_type in ["Фаджр", "Зухр", "Аср", "Магриб", "Иша"]:
        az = AZKARS["morning"] if ev_type == "Фаджр" else (AZKARS["evening"] if ev_type == "Аср" else AZKARS["after_prayer"])
        return f"⏰ **Пора делать намаз: {ev_type} ({t[ev_type]}) — {d['name']}**\n\n{s}\n\n{az}"
    if ev_type == "SLEEP":
        return f"😴 **Оптимальное время лечь спать ({d['name']})!**\nТахаджуд сегодня в **`{d['t_up'].strftime('%H:%M')}`** (Фаджр в `{t['Фаджр']}`).\n\n{AZKARS['before_sleep']}"
    if ev_type == "TAHAJJUD":
        mins = int((d['fajr'] - d['t_early']).total_seconds() // 60)
        return f"🌌 **Пора делать намаз: Тахаджуд ({d['t_early'].strftime('%H:%M')}) — {d['name']}**\nДо Фаджра (`{t['Фаджр']}`) осталось {mins} мин.\n\n{AZKARS['tahajjud']}"
    return s

def delete_prev_prayer(st):
    for k in ["last_msg_id", "last_name_id"]:
        if st.get(k):
            requests.post(f"{TG_API}{TOKEN}/deleteMessage", json={"chat_id": CHAT_ID, "message_id": st[k]})
            st[k] = None

def send_name_msg():
    m1 = requests.post(f"{TG_API}{TOKEN}/sendMessage", json={"chat_id": CHAT_ID, "text": "Милана"}).json()
    return m1.get("result", {}).get("message_id")

def send_main_msg(city_key, ev_type, id1):
    cb_data = f"done_pair_{id1}" if id1 else "delete_me"
    m2 = requests.post(f"{TG_API}{TOKEN}/sendMessage", json={
        "chat_id": CHAT_ID,
        "text": build_text(city_key, ev_type),
        "parse_mode": "Markdown",
        "reply_markup": {"inline_keyboard": [[{"text": "✅ Сделано", "callback_data": cb_data}]]}
    }).json()
    return m2.get("result", {}).get("message_id")

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            st = json.load(f)
            st.setdefault("active_city", "nazran")
            return st
    return {"last_msg_id": None, "last_name_id": None, "last_name_event": "", "last_zikr_id": None, "last_zikr_slot": "", "last_event": "", "event_type": "Фаджр", "active_city": "nazran", "quest_sent": 0, "quest_date": "", "friday_msg_id": None, "friday_date": ""}

def save_state(st):
    with open(STATE_FILE, "w") as f:
        json.dump(st, f)

def main():
    st = load_state()
    if NEW_CITY in CITIES:
        st["active_city"] = NEW_CITY
        delete_prev_prayer(st)
        id1 = send_name_msg()
        id2 = send_main_msg(NEW_CITY, st.get("event_type", "Фаджр"), id1)
        st["last_name_id"] = id1
        st["last_msg_id"] = id2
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

    for key, ev_type, ev_dt in events:
        diff_min = (now - ev_dt).total_seconds() / 60
        # 1. За 1 минуту до намаза (-1.5 .. -0.1 мин): удаляем старый намаз и пишем "Милана" ровно 1 раз
        if -1.5 <= diff_min < 0:
            if st.get("last_name_event") != key:
                delete_prev_prayer(st)
                st["last_name_id"] = send_name_msg()
                st["last_name_event"] = key
                state_changed = True
            break
        # 2. В минуту намаза (0 .. 25 мин): если "Милана" еще не была отправлена, пишем её сейчас, и отправляем пост намаза
        if 0 <= diff_min <= 25:
            if st.get("last_event") != key:
                if st.get("last_name_event") != key:
                    delete_prev_prayer(st)
                    st["last_name_id"] = send_name_msg()
                    st["last_name_event"] = key
                st["last_msg_id"] = send_main_msg(city, ev_type, st.get("last_name_id"))
                st["last_event"] = key
                st["event_type"] = ev_type
                state_changed = True
            break

    slot_2h = f"{today}_{now.hour // 2}"
    if d["fajr"] <= now < d["maghrib"]:
        if st.get("last_zikr_slot") != slot_2h:
            if st.get("last_zikr_id"):
                requests.post(f"{TG_API}{TOKEN}/deleteMessage", json={"chat_id": CHAT_ID, "message_id": st["last_zikr_id"]})
            st["quest_sent"] = st.get("quest_sent", 0) + 1
            zikr_ar, zikr_ru, zikr_cnt = random.choice(DAILY_ZIKRS)
            zikr_text = f"📿 **Зикр ({zikr_cnt} раза):**\n\n«**{zikr_ar}**»\n_{zikr_ru}_"
            z_res = requests.post(f"{TG_API}{TOKEN}/sendMessage", json={
                "chat_id": CHAT_ID,
                "text": zikr_text,
                "parse_mode": "Markdown",
                "reply_markup": {"inline_keyboard": [
                    [{"text": f"✅ Прочитано ({zikr_cnt} раза)", "callback_data": "quest_done"}],
                    [{"text": "🩷 Открыть Счётчик", "url": "https://t." + "me/mllnxx88_bot/tasbih"}]
                ]}
            }).json()
            if z_res.get("result", {}).get("message_id"):
                st["last_zikr_id"] = z_res["result"]["message_id"]
                st["last_zikr_slot"] = slot_2h
                state_changed = True
    elif now >= d["maghrib"] and st.get("last_summary_date") != today:
        if st.get("last_zikr_id"):
            requests.post(f"{TG_API}{TOKEN}/deleteMessage", json={"chat_id": CHAT_ID, "message_id": st["last_zikr_id"]})
            st["last_zikr_id"] = None
        total = st.get("quest_sent", 0)
        summary_text = f"🌙 **Итог дня поминания Аллаха ({now.strftime('%d.%m.%Y')}):**\n\nСегодня было отправлено зикров: **{total}**.\n✨ **Ма ша Аллах, ты большая молодец, Милана!** Пусть Всевышний Аллах примет каждое твоё поминание, наполнит твоё сердце светом имана, спокойствием и баракатом, укрепит тебя на прямом пути и дарует счастье в обоих мирах! Амин 🤲🌸"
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
