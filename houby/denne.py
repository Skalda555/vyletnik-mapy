"""Denní souhrn počasí pro houbařskou mapu: z měsíčních souborů stanic ČHMÚ jeden malý JSON.

python denne.py <stanice.json> <výstup.json> [RRRR-MM-DD]
Běží jednou denně v GitHub Actions veřejného repozitáře vyletnik-mapy (jen standardní knihovna Pythonu).
Výstup: {"den", "zdroj", "stanice": [[šířka, délka, výška, déšť za dny -27 až -3 v mm, průměrná teplota za 20 dní], ...]}
Okna musí souhlasit s tools/houby/model.py. Když je dat málo, skončí chybou a poslední dobrý soubor zůstane.
"""
import json, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

BASE = "https://opendata.chmi.cz/meteorology/climate/recent/data/daily/"
RAIN = (3, 27)
TEMP = 20


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "vyletnik-mapy"}), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if attempt == 3: raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError):
            if attempt == 3: raise
        time.sleep(3 * (attempt + 1))


def summary(rain, temp, day):
    """(déšť, teplota) z hodnot po dnech; None, když chybí moc dnů."""
    r = [rain[d] for d in (day - timedelta(k) for k in range(RAIN[0], RAIN[1] + 1)) if d in rain]
    t = [temp[d] for d in (day - timedelta(k) for k in range(TEMP)) if d in temp]
    days = RAIN[1] - RAIN[0] + 1
    if len(r) < .85 * days or len(t) < .75 * TEMP: return None      # poslední 1–2 dny ČHMÚ ještě nemívá
    return round(sum(r) / len(r) * days, 1), round(sum(t) / len(t), 1)


def station(s, day, real_today):
    rain, temp = {}, {}
    first = (day - timedelta(RAIN[1])).replace(day=1)
    month = first
    while month <= day:
        sub = "" if (month.year, month.month) == (real_today.year, real_today.month) else f"{month.month:02}/"
        name = f"dly-{s['id']}-{month.year}{month.month:02}.json"
        # Hned po přelomu měsíce ještě minulý soubor nemusí být v podsložce.
        data = get(BASE + sub + name) or (get(BASE + name) if sub else None)
        for _, element, func, at, value, *_ in (data["data"]["data"]["values"] if data else []):
            if value in ("", None): continue
            if element == "SRA": rain[date.fromisoformat(at[:10])] = float(value)
            elif element == "T" and func == "AVG": temp[date.fromisoformat(at[:10])] = float(value)
        month = (month + timedelta(32)).replace(day=1)
    out = summary(rain, temp, day)
    return out and [s["lat"], s["lon"], s["h"], *out]


def main():
    stations = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    real_today = datetime.now(timezone.utc).date()
    day = date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else real_today
    with ThreadPoolExecutor(6) as pool:
        rows = [r for r in pool.map(lambda s: station(s, day, real_today), stations) if r]
    print(f"{day}: {len(rows)} z {len(stations)} stanic")
    if len(rows) < .6 * len(stations): sys.exit("Málo stanic, soubor nechávám beze změny.")
    Path(sys.argv[2]).write_text(json.dumps({"den": day.isoformat(), "zdroj": "ČHMÚ (CC BY 4.0), upraveno", "stanice": rows},
                                            ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__": main()
