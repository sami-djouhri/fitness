#!/usr/bin/env python3
"""Welche Übungsbilder es geben muss: Auftrag für rendern.mjs und Verzeichnis.

Jede Katalogübung bekommt einen Bildstreifen: die 3D-Figur führt das
Bewegungsmuster vor, und die beteiligten Muskeln leuchten nach ihrem Anteil
golden. Übungen mit demselben Muster und denselben Anteilen teilen sich eine
Datei (der Name ist ein Hash daraus). Dazu je Muster ein Streifen ohne
Färbung, für selbst angelegte Übungen.

Blickwinkel: von vorne-schräg, wenn die beteiligten Muskeln vorne liegen,
sonst von hinten-schräg (Feld ``ansicht`` der Registry). Liegend und im Stütz
von der Seite und etwas von oben, sonst sieht man die Bewegung nicht.

Aufruf: python3 -I auftrag.py <bildordner> <auftrag.json>
Schreibt <bildordner>/verzeichnis.json (liest der Dienst, siehe
app/services/uebungsbilder.py; Bildordner ist frontend/public/uebungen) und
den Auftrag für den Renderer an einen eigenen Ort, damit er nicht ins Image geht.

Ganzer Lauf: siehe README.md in diesem Ordner.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

FRONTEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FRONTEND.parent))

from app.data.uebungskatalog import KATALOG  # noqa: E402
from app.services.muskulatur import MUSKELN  # noqa: E402

GROESSE = 256
RAHMEN = 16
FORMAT = 1


def muster_aus_bewegungen() -> dict[str, dict]:
    """Lage und Dauer je Muster aus bewegungen.ts, ohne TypeScript-Parser."""
    text = (FRONTEND / "src" / "koerper" / "bewegungen.ts").read_text(encoding="utf-8")
    block = text.split("export const BEWEGUNGEN", 1)[1].split("export const LAGEN", 1)[0]
    aus = {}
    for name, rumpf in re.findall(r"^  ([a-z_]+): \{(.*?)^  \},", block, re.MULTILINE | re.DOTALL):
        lage = re.search(r"lage: '([a-z_]+)'", rumpf)
        dauer = re.search(r"dauer: (\d+)", rumpf)
        aus[name] = {"lage": lage.group(1) if lage else "stehend",
                     "dauer": int(dauer.group(1)) if dauer else 1200}
    return aus


def blick(werte: dict[str, float], lage: str) -> tuple[int, int]:
    """(Drehung, Neigung) in Grad."""
    seite = 0.0
    for m, w in werte.items():
        ansicht = MUSKELN[m].ansicht if m in MUSKELN else "beide"
        seite += w * (1 if ansicht == "vorne" else -1 if ansicht == "hinten" else 0)
    vorne = seite >= 0
    if lage in ("liegend_rueck", "liegend_bauch", "stuetz"):
        return (70 if vorne else 110), (24 if lage != "stuetz" else 16)
    return (30 if vorne else 150), 4


def main() -> int:
    ziel = Path(sys.argv[1])
    ziel.mkdir(parents=True, exist_ok=True)
    auftrag_pfad = Path(sys.argv[2])
    muster = muster_aus_bewegungen()
    auftraege: dict[str, dict] = {}
    uebungen: dict[str, dict] = {}

    def eintragen(datei: str, m: str, werte: dict[str, float]) -> dict:
        lage = muster[m]["lage"]
        dreh, neigung = blick(werte, lage)
        auftraege.setdefault(datei, {"datei": datei, "muster": m, "werte": werte,
                                     "dreh": dreh, "neigung": neigung})
        # Ein Hin-und-Rückweg dauert zweimal die Dauer des Musters.
        return {"datei": datei, "dauer_ms": muster[m]["dauer"] * 2}

    for e in KATALOG:
        if e.muster not in muster:
            raise SystemExit(f"Muster ohne Animation: {e.muster} ({e.name})")
        werte = {m: round(w, 2) for m, w in sorted(e.muskeln.items()) if m in MUSKELN and m != "herz_kreislauf"}
        schluessel = e.muster + json.dumps(werte, sort_keys=True)
        datei = f"{e.muster}-{hashlib.sha1(schluessel.encode()).hexdigest()[:8]}.webp"
        uebungen[e.name] = eintragen(datei, e.muster, werte)

    je_muster = {m: eintragen(f"{m}.webp", m, {}) for m in sorted(muster)}

    auftrag_pfad.write_text(json.dumps(
        {"groesse": GROESSE, "rahmen": RAHMEN, "auftraege": sorted(auftraege.values(), key=lambda a: a["datei"])},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (ziel / "verzeichnis.json").write_text(json.dumps(
        {"format": FORMAT, "groesse": GROESSE, "rahmen": RAHMEN,
         "uebungen": dict(sorted(uebungen.items())), "muster": je_muster},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(uebungen)} Übungen, {len(auftraege)} Streifen")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
