"""NSE cash market holiday data and cache parsing."""

import datetime
import json

# NSE Capital Market holiday list checked on 2026-10-23.
NSE_HOLIDAYS_2026 = {
    "2026-01-15": "Municipal Corporation Election - Maharashtra",
    "2026-01-26": "Republic Day",
    "2026-02-15": "Mahashivratri",
    "2026-03-03": "Holi",
    "2026-03-21": "Id-Ul-Fitr (Ramadan Eid)",
    "2026-03-26": "Shri Ram Navami",
    "2026-03-31": "Shri Mahavir Jayanti",
    "2026-04-03": "Good Friday",
    "2026-04-14": "Dr. Baba Saheb Ambedkar Jayanti",
    "2026-05-01": "Maharashtra Day",
    "2026-05-28": "Bakri Id",
    "2026-06-26": "Muharram",
    "2026-08-15": "Independence Day",
    "2026-09-14": "Ganesh Chaturthi",
    "2026-10-02": "Mahatma Gandhi Jayanti",
    "2026-10-20": "Dussehra",
    "2026-11-08": "Diwali Laxmi Pujan",
    "2026-11-10": "Diwali-Balipratipada",
    "2026-11-24": "Prakash Gurpurb Sri Guru Nanak Dev",
    "2026-12-25": "Christmas",
}
MUHURAT_2026 = {"2026-11-08": "Diwali Laxmi Pujan"}
# Keep the wording already shown by the entry and exit CLIs.
ENTRY_HOLIDAY_LABELS = {
    "2026-01-15": "NSE trading holiday",
    "2026-03-21": "Id-ul-Fitr (Ramzan Id)",
    "2026-11-08": "Diwali Laxmi Pujan (Muhurat trading session only)",
    "2026-11-10": "Diwali Balipratipada",
    "2026-11-24": "Guru Nanak Jayanti",
}


def trading_day(day, holidays):
    """Return the regular cash session status and closure reason."""
    if day.weekday() >= 5:
        return False, "weekend"
    name = holidays.get(day.isoformat())
    return (False, "NSE holiday: " + name) if name else (True, "")


def parse_holiday_date(value):
    for fmt in ("%Y-%m-%d", "%d-%b-%Y", "%d-%B-%Y", "%d/%m/%Y"):
        try:
            return datetime.datetime.strptime(str(value).strip(), fmt).date().isoformat()
        except ValueError:
            continue
    return None


def parse_holidays(doc, *, default_name="NSE holiday"):
    """Read NSE's CM response, a dated mapping, or a list of holiday records."""
    if isinstance(doc, dict):
        if "holidays" in doc:
            doc = doc["holidays"]
        elif "CM" in doc:
            doc = doc["CM"]
    if isinstance(doc, dict):
        doc = [{"date": day, "name": name} for day, name in doc.items()]
    if not isinstance(doc, list):
        return {}
    parsed = {}
    for row in doc:
        if isinstance(row, dict):
            day = row.get("date") or row.get("tradingDate")
            name = row.get("name") or row.get("description") or default_name
        else:
            day, name = row, default_name
        day = parse_holiday_date(day)
        if day:
            parsed[day] = str(name).rstrip("*").strip() or default_name
    return parsed


def read_holidays(path, *, default_name="NSE holiday"):
    if not path:
        return {}
    try:
        with open(path, encoding="utf-8-sig") as stream:
            return parse_holidays(json.load(stream), default_name=default_name)
    except (OSError, ValueError):
        return {}
