"""Heute ohne: eine Koerperregion nur fuer heute ausschliessen.

Fuer Tage mit einer Beschwerde (Knie angestossen, Ruecken von der Arbeit).
Regelbasiert und ohne Diagnose: gesperrt werden Muskelgruppen, keine Gelenke.
Eine Uebung gilt als belastend, sobald eine gesperrte Gruppe mehr als
``SCHWELLE`` ihres Reizes traegt (also Hauptmuskel ist; ein Nebenmuskel mit
0,5 wie der untere Ruecken bei der Kniebeuge sperrt nicht); der Plan selbst bleibt unveraendert, nur die
Auskunft fuer heute laesst sie aus und fuellt die Zeit mit dem Rest.

Kein Zustand im Dienst: die Wahl kommt je Anfrage als ``ohne=...``. "Nur
fuer heute" haelt die Oberflaeche (Datum im Speicher des Geraets), so gibt es
keinen vergessenen Schalter, der naechste Woche noch Beine sperrt.
"""

from __future__ import annotations

#: Bereich -> Muskelgruppen (Kennungen aus ``muskulatur.GRUPPEN``).
BEREICHE: dict[str, tuple[str, ...]] = {
    "beine": ("quadrizeps", "adduktoren", "beinbizeps", "gesaess", "waden", "hueftbeuger"),
    "ruecken": ("latissimus", "oberer_ruecken", "trapez", "nacken", "unterer_ruecken"),
    "schulter": ("front_delta", "seit_delta", "hinter_delta"),
    "arme": ("bizeps", "trizeps", "unterarm"),
}

NAMEN = {"beine": "Beine", "ruecken": "Rücken", "schulter": "Schulter", "arme": "Arme"}

#: Ueber diesem Anteil am Reiz gilt eine Uebung als belastend fuer die Gruppe.
SCHWELLE = 0.5


def pruefen(bereiche: list[str] | None) -> list[str]:
    """Bekannte Bereiche, sortiert und ohne Doppelte; unbekannte -> ValueError."""
    if not bereiche:
        return []
    falsch = [b for b in bereiche if b not in BEREICHE]
    if falsch:
        raise ValueError(f"Unbekannter Bereich: {', '.join(falsch)}")
    return sorted(set(bereiche))


def gesperrte_gruppen(bereiche: list[str]) -> set[str]:
    return {g for b in bereiche for g in BEREICHE[b]}


def belastet(anteile: dict[str, float], gesperrt: set[str]) -> bool:
    return any(anteile.get(g, 0.0) > SCHWELLE for g in gesperrt)


def anzeige(bereiche: list[str]) -> str:
    namen = [NAMEN[b] for b in bereiche]
    return namen[0] if len(namen) == 1 else ", ".join(namen[:-1]) + " und " + namen[-1]
