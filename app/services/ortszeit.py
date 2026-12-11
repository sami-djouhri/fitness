"""Tage in Europe/Berlin, Zeitpunkte in der Datenbank in UTC ohne Zone.

Der Container laeuft auf UTC. Wer den Kalendertag aus einem UTC-Zeitpunkt
nimmt, schiebt ein Training zwischen Mitternacht und ein oder zwei Uhr in den
Vortag (Serie, Wochentag des Plans, Datumsfilter). Tage werden deshalb hier in
Ortszeit gerechnet, gespeichert wird weiter UTC.
"""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Europe/Berlin")


def heute() -> date:
    return datetime.now(ZONE).date()


def tag_von(utc_naiv: datetime) -> date:
    """Ortstag eines gespeicherten Zeitpunkts (UTC ohne Zone)."""
    if utc_naiv.tzinfo is None:
        utc_naiv = utc_naiv.replace(tzinfo=timezone.utc)
    return utc_naiv.astimezone(ZONE).date()


def tagesbeginn_utc(tag: date) -> datetime:
    """Mitternacht des Ortstags als UTC ohne Zone, passend zu den Spalten."""
    return (datetime.combine(tag, time.min, tzinfo=ZONE)
            .astimezone(timezone.utc).replace(tzinfo=None))


def naechster_tagesbeginn_utc(tag: date) -> datetime:
    return tagesbeginn_utc(tag + timedelta(days=1))
