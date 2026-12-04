"""Welche Koerpermasse es gibt und wie man sie misst.

Eine Liste fuer Web und App: beide holen sie ueber ``GET /api/body/masse``,
damit die Anleitung nicht an zwei Stellen gepflegt wird und auseinanderlaeuft.
Die Reihenfolge ist die des Messdurchgangs, von oben nach unten, und je Seite
erst links, dann rechts, damit man das Massband nicht hin und her legt.
"""
from dataclasses import asdict, dataclass

ALLGEMEIN = (
    "Am besten morgens vor dem Essen, immer an derselben Stelle. Das Maßband "
    "liegt waagerecht und eng an, ohne einzuschneiden. Locker stehen, nicht "
    "anspannen."
)


@dataclass(frozen=True)
class Massdefinition:
    id: str
    name: str
    anleitung: str
    # l | r | m (Mitte, nur einmal)
    seite: str
    # Gruppe fuer die Anzeige: oberkoerper | arme | beine
    bereich: str


_ARM = "Arm locker hängen lassen"
_BEIN = "Aufrecht stehen, Gewicht auf beiden Beinen"

MASSE: tuple[Massdefinition, ...] = (
    Massdefinition("nacken", "Nacken", "Knapp unter dem Kehlkopf waagerecht um den Hals.", "m", "oberkoerper"),
    Massdefinition("schultern", "Schultern", "Arme hängen locker. Um die breiteste Stelle, über beide Schulterknochen.", "m", "oberkoerper"),
    Massdefinition("brust", "Brust", "Unter den Achseln über die breiteste Stelle der Brust. Normal ausatmen, dann ablesen.", "m", "oberkoerper"),
    Massdefinition("bauch", "Bauch", "Auf Höhe des Bauchnabels, entspannt, nach dem Ausatmen.", "m", "oberkoerper"),
    Massdefinition("huefte", "Hüfte", "Füße zusammen. Um die breiteste Stelle des Gesäßes.", "m", "oberkoerper"),
    Massdefinition("oberarm_l", "Oberarm links", f"{_ARM}. In der Mitte zwischen Schulter und Ellbogen.", "l", "arme"),
    Massdefinition("oberarm_r", "Oberarm rechts", f"{_ARM}. In der Mitte zwischen Schulter und Ellbogen.", "r", "arme"),
    Massdefinition("unterarm_l", "Unterarm links", f"{_ARM}. An der dicksten Stelle knapp unter dem Ellbogen.", "l", "arme"),
    Massdefinition("unterarm_r", "Unterarm rechts", f"{_ARM}. An der dicksten Stelle knapp unter dem Ellbogen.", "r", "arme"),
    Massdefinition("oberschenkel_l", "Oberschenkel links", f"{_BEIN}. Eine Handbreit unter dem Schritt, an der dicksten Stelle.", "l", "beine"),
    Massdefinition("oberschenkel_r", "Oberschenkel rechts", f"{_BEIN}. Eine Handbreit unter dem Schritt, an der dicksten Stelle.", "r", "beine"),
    Massdefinition("wade_l", "Wade links", f"{_BEIN}. An der dicksten Stelle der Wade.", "l", "beine"),
    Massdefinition("wade_r", "Wade rechts", f"{_BEIN}. An der dicksten Stelle der Wade.", "r", "beine"),
)
KENNUNGEN = frozenset(m.id for m in MASSE)


def definitionen() -> list[dict]:
    return [asdict(m) for m in MASSE]


RICHTWERTE_CM: dict[str, dict[str, float]] = {
    "m": {"nacken": 39, "schultern": 118, "brust": 101, "bauch": 90, "huefte": 100,
          "oberarm": 32, "unterarm": 28, "oberschenkel": 57, "wade": 38},
    "w": {"nacken": 33, "schultern": 103, "brust": 92, "bauch": 80, "huefte": 101,
          "oberarm": 29, "unterarm": 24, "oberschenkel": 57, "wade": 36},
}
# Gedeckelt, damit ein Tippfehler (Wade 83 statt 38) die Figur nicht
# zerreisst. Die Grenzen gelten fuer die Form, gespeichert wird der Messwert.
FAKTOR_MIN, FAKTOR_MAX = 0.8, 1.25


def _richtwert(mass: str, geschlecht: str) -> float:
    stamm = mass.removesuffix("_l").removesuffix("_r")
    if geschlecht in RICHTWERTE_CM:
        return RICHTWERTE_CM[geschlecht][stamm]
    # divers und keine Angabe: die Mitte beider Reihen.
    return (RICHTWERTE_CM["m"][stamm] + RICHTWERTE_CM["w"][stamm]) / 2


def figurfaktoren(aktuell: dict[str, float], geschlecht: str) -> dict[str, float]:
    """Je gemessenem Mass der Breitenfaktor fuer die 3D-Figur.

    Nicht gemessene Masse fehlen im Ergebnis; die Figur bleibt dort in der
    Grundform.
    """
    aus: dict[str, float] = {}
    for mass, wert in aktuell.items():
        if mass not in KENNUNGEN or wert <= 0:
            continue
        f = wert / _richtwert(mass, geschlecht)
        aus[mass] = round(min(FAKTOR_MAX, max(FAKTOR_MIN, f)), 3)
    return aus
