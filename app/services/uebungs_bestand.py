"""Den Uebungskatalog aus dem Bestand ``wissen-fitness`` lesen (seit 2026-12-05).

Die Datei ist die Wahrheit, die Datenbank die Projektion, nach dem Muster des
Rezept-Vaults. Je Uebung eine Notiz ``bestand/uebungen/<Name>.md``, dazu
``bestand/katalog.md`` mit Umbenennungen und Zusammenlegungen. Gelesen wird der
eingehaengte Bestand (``FITNESS_UEBUNGS_BESTAND``, im Container ``/app/uebungen``,
read-only); ``scripts/katalog_abgleich.py`` spielt ihn bei jedem Start ein.

**Fail-closed:** hat auch nur eine Notiz einen Befund, gibt ``lesen`` keine
Eintraege zurueck, und der Abgleich spielt nichts ein. Die Datenbank behaelt
den bisherigen Katalog. Ein leerer oder nicht eingehaengter Ordner ist ein
Befund, kein leerer Katalog.

Format, ohne YAML-Bibliothek lesbar: zwischen den ``---`` je Zeile
``schluessel: <JSON-Wert>``. Der Text steht unter ``## Ausführung`` und
``## Typischer Fehler``. Fehlende Eigenschaften haben die Vorgaben von
``Katalogeintrag``.

Pruefen ohne Datenbank (derselbe Leser, ``wissen-fitness/pruefen.sh``):
    python -m app.services.uebungs_bestand --pruefen <bestand>
"""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

from app.domain import Category, Equipment

ABSCHNITT_AUSFUEHRUNG = "## Ausführung"
ABSCHNITT_FEHLER = "## Typischer Fehler"
ERLAUBT = {"typ", "name", "kategorie", "equipment", "muster", "bewegung", "muskeln", "benoetigt",
           "grunduebung", "einseitig", "ist_zeit", "kg_anteil", "griff", "reihe", "stufe",
           "wdh_min", "wdh_max", "pause_s"}
PFLICHT = ("name", "kategorie", "equipment", "muster", "muskeln")
# Mindestkopf jeder Wissensinsel (wissen-fitness/werkzeug/mindestkopf.py, dort geprueft).
# Fitness liest ihn nicht, laesst ihn aber zu; zugeordnet wird weiter ueber ``name``.
MINDESTKOPF = {"schema", "id", "titel", "pruefstatus", "quellen"}
ERLAUBT |= MINDESTKOPF


@dataclasses.dataclass(frozen=True)
class Bestand:
    eintraege: list
    umbenennungen: dict[str, str]
    zusammenlegungen: dict[str, str]
    bewegung: dict[str, str]
    befunde: list[str]


def dateiname(name: str) -> str:
    """Name der Notiz. ``/`` geht in keinen Dateinamen (``Hüfte 90/90``)."""
    return name.replace("/", "-") + ".md"


def _kopf(text: str, ort: str, befunde: list[str]) -> tuple[dict, str] | None:
    if not text.startswith("---\n"):
        befunde.append(f"{ort}: kein Kopf (--- fehlt)")
        return None
    ende = text.find("\n---\n", 4)
    if ende < 0:
        befunde.append(f"{ort}: Kopf nicht geschlossen")
        return None
    kopf: dict = {}
    for zeile in text[4:ende].splitlines():
        if not zeile.strip():
            continue
        schluessel, trenner, roh = zeile.partition(": ")
        if not trenner:
            befunde.append(f"{ort}: Zeile ohne 'schluessel: wert': {zeile[:60]}")
            continue
        if schluessel == "typ":
            kopf["typ"] = roh.strip()
            continue
        try:
            kopf[schluessel] = json.loads(roh)
        except ValueError:
            befunde.append(f"{ort}: {schluessel} ist kein JSON-Wert: {roh[:60]}")
    return kopf, text[ende + 5:]


def _abschnitt(rumpf: str, titel: str) -> str:
    teile = rumpf.split(f"{titel}\n", 1)
    if len(teile) < 2:
        return ""
    return teile[1].split("\n## ", 1)[0].strip()


def _art(wert, typ) -> bool:
    if typ is float:
        return isinstance(wert, (int, float)) and not isinstance(wert, bool)
    if typ is int:
        return isinstance(wert, int) and not isinstance(wert, bool)
    return isinstance(wert, typ)


def _uebung(pfad: Path, katalogeintrag, befunde: list[str]):
    ort = f"uebungen/{pfad.name}"
    gelesen = _kopf(pfad.read_text(encoding="utf-8"), ort, befunde)
    if gelesen is None:
        return None, None
    kopf, rumpf = gelesen
    vorher = len(befunde)
    if kopf.get("typ") != "uebung":
        befunde.append(f"{ort}: typ muss 'uebung' sein")
    for fremd in sorted(set(kopf) - ERLAUBT):
        befunde.append(f"{ort}: unbekannte Eigenschaft {fremd}")
    for feld in PFLICHT:
        if feld not in kopf:
            befunde.append(f"{ort}: {feld} fehlt")
    if len(befunde) > vorher:
        return None, None
    name = kopf["name"]
    if dateiname(name) != pfad.name:
        befunde.append(f"{ort}: Dateiname passt nicht zum Namen {name!r}")
    if kopf["kategorie"] not in {c.value for c in Category}:
        befunde.append(f"{ort}: kategorie {kopf['kategorie']!r} unbekannt")
    if kopf["equipment"] not in {e.value for e in Equipment}:
        befunde.append(f"{ort}: equipment {kopf['equipment']!r} unbekannt")
    muskeln = kopf["muskeln"]
    if not isinstance(muskeln, dict) or not muskeln:
        befunde.append(f"{ort}: muskeln muss eine nicht leere Zuordnung sein")
        muskeln = {}
    from app.services.muskulatur import MUSKELN
    for mid, anteil in muskeln.items():
        if mid not in MUSKELN:
            befunde.append(f"{ort}: Muskel {mid!r} unbekannt")
        if not _art(anteil, float) or not 0 < anteil <= 1:
            befunde.append(f"{ort}: Anteil fuer {mid} muss zwischen 0 und 1 liegen")
    from app.services.ausruestung import GERAETE, IMMER_VORHANDEN
    benoetigt = kopf.get("benoetigt", [])
    if not isinstance(benoetigt, list):
        befunde.append(f"{ort}: benoetigt muss eine Liste sein")
        benoetigt = []
    for g in benoetigt:
        if g not in GERAETE and g not in IMMER_VORHANDEN:
            befunde.append(f"{ort}: Geraet {g!r} unbekannt")
    felder = {f.name: f for f in dataclasses.fields(katalogeintrag)}
    werte = {}
    for feld, wert in kopf.items():
        if feld in ("typ", "bewegung", "benoetigt", "muskeln") or feld in MINDESTKOPF:
            continue
        typ = {"float": float, "int": int, "bool": bool, "str": str}.get(felder[feld].type, str)
        if not _art(wert, typ):
            befunde.append(f"{ort}: {feld} hat den falschen Typ")
            continue
        werte[feld] = wert
    if "bewegung" in kopf and not (isinstance(kopf["bewegung"], str) and kopf["bewegung"]):
        befunde.append(f"{ort}: bewegung muss ein Name sein")
    ausfuehrung = _abschnitt(rumpf, ABSCHNITT_AUSFUEHRUNG)
    fehler = _abschnitt(rumpf, ABSCHNITT_FEHLER)
    if not ausfuehrung:
        befunde.append(f"{ort}: Abschnitt '{ABSCHNITT_AUSFUEHRUNG}' fehlt oder ist leer")
    if not fehler:
        befunde.append(f"{ort}: Abschnitt '{ABSCHNITT_FEHLER}' fehlt oder ist leer")
    if len(befunde) > vorher:
        return None, None
    eintrag = katalogeintrag(muskeln=dict(muskeln), benoetigt=tuple(benoetigt),
                             ausfuehrung=ausfuehrung, fehler=fehler, **werte)
    return eintrag, kopf.get("bewegung")


def lesen(ordner: Path, katalogeintrag) -> Bestand:
    """Den ganzen Bestand lesen. Mit Befunden ist der Katalog leer (fail-closed)."""
    befunde: list[str] = []
    leer = Bestand([], {}, {}, {}, befunde)
    uebungen = sorted((ordner / "uebungen").glob("*.md")) if (ordner / "uebungen").is_dir() else []
    if not uebungen:
        befunde.append(f"{ordner}: keine Uebungen gefunden (Bestand nicht eingehaengt?)")
        return leer
    eintraege, bewegung, gesehen = [], {}, set()
    for pfad in uebungen:
        eintrag, bew = _uebung(pfad, katalogeintrag, befunde)
        if eintrag is None:
            continue
        if eintrag.name.casefold() in gesehen:
            befunde.append(f"uebungen/{pfad.name}: Name doppelt")
        gesehen.add(eintrag.name.casefold())
        eintraege.append(eintrag)
        if bew:
            bewegung[eintrag.name] = bew
    umbenennungen: dict[str, str] = {}
    zusammenlegungen: dict[str, str] = {}
    katalog = ordner / "katalog.md"
    gelesen = _kopf(katalog.read_text(encoding="utf-8"), "katalog.md", befunde) if katalog.is_file() else None
    if katalog.is_file() and gelesen:
        kopf = gelesen[0]
        umbenennungen = kopf.get("umbenennungen") or {}
        zusammenlegungen = kopf.get("zusammenlegungen") or {}
    elif not katalog.is_file():
        befunde.append("katalog.md fehlt")
    namen = {e.name for e in eintraege}
    for alt, neu in umbenennungen.items():
        if neu not in namen:
            befunde.append(f"katalog.md: Umbenennung {alt!r} zeigt auf {neu!r}, das es nicht gibt")
    for alt, neu in zusammenlegungen.items():
        if neu not in namen:
            befunde.append(f"katalog.md: Zusammenlegung {alt!r} zeigt auf {neu!r}, das es nicht gibt")
        if alt in namen:
            befunde.append(f"katalog.md: {alt!r} soll zusammengelegt werden, steht aber noch als Notiz")
    if befunde:
        return leer
    return Bestand(eintraege, umbenennungen, zusammenlegungen, bewegung, [])


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] != "--pruefen":
        print("Aufruf: python -m app.services.uebungs_bestand --pruefen <bestand>", file=sys.stderr)
        return 2
    from app.data.uebungskatalog import Katalogeintrag
    b = lesen(Path(argv[1]), Katalogeintrag)
    for f in b.befunde:
        print("BEFUND", f)
    if b.befunde:
        print(f"{len(b.befunde)} Befunde, Fitness spielt nichts ein")
        return 1
    print(f"ok: {len(b.eintraege)} Uebungen, {len(b.umbenennungen)} Umbenennungen, "
          f"{len(b.zusammenlegungen)} Zusammenlegungen, {len(b.bewegung)} eigene Bewegungen")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
