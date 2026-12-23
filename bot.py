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

HOURLY_ZIKRS = [
    ("Субханаллахи ва бихамдихи", "Слава Аллаху и хвала Ему", "100 раз (прощаются грехи, даже если их больше пены морской)"),
    ("Астагфируллаха ва атубу иляйхи", "Прошу прощения у Аллаха и каюсь перед Ним", "100 раз в день по Сунне Пророка ﷺ"),
    ("Ля иляха илляллаху вахдаху ля шарика лях, ляхуль-мульку ва ляхуль-хамду ва хува 'аля кулли шай'ин кадир", "Нет божества, кроме одного лишь Аллаха...", "10 или 100 раз"),
    ("Аллахумма салли ва саллим 'аля набиййина Мухаммад", "О Аллах, благослови и приветствуй нашего Пророка Мухаммада", "10 раз (или больше)"),
    ("Ля хауля ва ля куввата илля биллях", "Нет мощи и силы ни у кого, кроме Аллаха", "33 раза (сокровище из сокровищниц Рая)"),
    ("Субханаллах, Альхамдулиллях, Аллаху Акбар", "Слава Аллаху, Хвала Аллаху, Аллах Велик", "По 33 раза каждого слова"),
    ("Йа Хаййу йа Каййуму би-рахматика астагыс", "О Живой, О Вечносущий, к Твоей милости взываю о помощи", "3 или 7 раз")
]

AZKARS = {
    "morning": "🌅 **Утренние азкары:**\n1. «Асбахна ва асбахаль-мульку лилляхи...»\n2. «Аллахумма бика асбахна ва бика амсайна...»\n3. Суры Аль-Ихляс, Аль-Фаляк, Ан-Нас (по 3 раза).",
    "evening": "🌇 **Вечерние азкары:**\n1. «Амсайна ва амсаль-мульку лилляхи...»\n2. «Аллахумма бика амсайна ва бика асбахна...»\n3. Суры Аль-Ихляс, Аль-Фаляк, Ан-Нас (по 3 раза).",
    "after_prayer": "📿 **Азкары после намаза:**\n• «Астагфируллах» (3 раза).\n• «Аллахумма Антас-Саляму ва минкас-саляму...»\n• Субханаллах (33), Альхамдулиллях (33), Аллаху Акбар (34) + Аят аль-Курси.",
    "before_sleep": "🌙 **Подготовка ко сну (чтобы не проспать Тахаджуд):**\n• Сделайте вуду перед сном.\n• Прочитайте Аят аль-Курси и последние 2 аята суры Аль-Бакара.\n• Поставьте будильник за 15–20 минут до Тахаджуда.",
    "tahajjud": "✨ **Наступило время Тахаджуд-намаза (последняя треть ночи)!**\n• Начните с 2 легких ракаатов.\n• Читайте Коран вдумчиво и делайте больше дуа — в это время мольбы принимаются."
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
        if cols and f" {today_day} " in f" {cols[0]} ":
            times = {"Фаджр": cols[1], "Восход": cols[2], "Зухр": cols[3], "Аср": cols[4], "Магриб": cols[5], "Иша": cols[6]}
            break
    if not times:
        return None
    fajr = tz.localize(datetime.strptime(f"{today_str} {times['Фаджр']}", "%Y-%m-%d %H:%M"))
    maghrib = tz.localize(datetime.strptime(f"{today_str} {times['Магриб']}", "%Y-%m-%d %H:%M"))
    isha = tz.localize(datetime.strptime(f"{today_str} {times['Иша']}", "%Y-%m-%d %H:%M"))
    night = (fajr + timedelta(days=1)) - maghrib
    tahajjud_up = (fajr + timedelta(days=1)) - (night / 3)
    tahajjud_early = fajr - (night / 3)
    sched = (
        f"🕌 **Время намазов — {city['name']} ({now.strftime('%d.%m.%Y')}):**\n"
        f"• Фаджр: `{times['Фаджр']}` | Восход: `{times['Восход']}`\n"
        f"• Зухр: `{times['Зухр']}` | Аср: `{times['Аср']}`\n"
        f"• Магриб: `{times['Магриб']}` | Иша: `{times['Иша']}`\n"
        f"• Тахаджуд (1/3 ночи): `~{tahajjud_up.strftime('%H:%M')}`"
    )
    return {"name": city["name"], "tz": tz, "now": now, "today": today_str, "times": times, "sched": sched, "fajr": fajr, "t_up": tahajjud_up, "t_early": tahajjud_early, "sleep": isha + timedelta(hours=1)}

def build_text(city_key, ev_type):
    d = get_city_data(city_key)
    if not d:
        return "Ошибка загрузки расписания"
    t, s = d["times"], d["sched"]
    if ev_type in ["Фаджр", "Зухр", "Аср", "Магриб", "Иша"]:
        az = AZKARS["morning"] if ev_type == "Фаджр" else (AZKARS["evening"] if ev_type == "Аср" else AZKARS["after_prayer"])
        return f"⏰ **Наступило время намаза {ev_type} ({t[ev_type]}) — {d['name']}**\n\n{s}\n\n{az}"
    if ev_type == "SLEEP":
        return f"😴 **Пора готовиться ко сну ({d['name']})!**\nТахаджуд сегодня в **`{d['t_up'].strftime('%H:%M')}`** (Фаджр в `{t['Фаджр']}`).\n\n{AZKARS['before_sleep']}"
    if ev_type == "TAHAJJUD":
        mins = int((d['fajr'] - d['t_early']).total_seconds() // 60)
        return f"🌌 **Время Тахаджуд-намаза ({d['t_early'].strftime('%H:%M')}) — {d['name']}**\nДо Фаджра (`{t['Фаджр']}`) около {mins} мин.\n\n{AZKARS['tahajjud']}"
    return s

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            st = json.load(f)
            st.setdefault("active_city", "nazran")
            return st
    return {"last_msg_id": None, "last_zikr_id": None, "last_zikr_hour": "", "last_event": "", "event_type": "Фаджр", "active_city": "nazran"}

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

    events = [(f"{today}_{city}_{p}", p, d["tz"].localize(datetime.strptime(f"{today} {t[p]}", "%Y-%m-%d %H:%M"))) for p in ["Фаджр", "Зухр", "Аср", "Магриб", "Иша"]]
    events.append((f"{today}_{city}_SLEEP", "SLEEP", d["sleep"]))
    events.append((f"{today}_{city}_TAHAJJUD", "TAHAJJUD", d["t_early"]))

    for key, ev_type, ev_dt in events:
        if 0 <= (now - ev_dt).total_seconds() / 60 <= 16:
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
    if st.get("last_zikr_hour") != hour_key:
        if st.get("last_zikr_id"):
            requests.post(f"{TG_API}{TOKEN}/deleteMessage", json={"chat_id": CHAT_ID, "message_id": st["last_zikr_id"]})
        zikr_ar, zikr_ru, count_info = random.choice(HOURLY_ZIKRS)
        zikr_text = (
            f"📿 **Зикр этого часа ({now.strftime('%H:00')}):**\n\n"
            f"«**{zikr_ar}**»\n"
            f"_{zikr_ru}_\n\n"
            f"🔁 **Сколько раз произнести:** {count_info}"
        )
        z_res = requests.post(f"{TG_API}{TOKEN}/sendMessage", json={
            "chat_id": CHAT_ID, "text": zikr_text, "parse_mode": "Markdown",
            "reply_markup": {"inline_keyboard": [[{"text": "🩷 Открыть счётчик", "url": "https://muraddolgiev12-a11y.github." + "io/namaz-bot/"}]]}
        }).json()
        if z_res.get("result", {}).get("message_id"):
            st["last_zikr_id"] = z_res["result"]["message_id"]
            st["last_zikr_hour"] = hour_key
            state_changed = True

    if state_changed:
        save_state(st)

if __name__ == "__main__":
    main()
