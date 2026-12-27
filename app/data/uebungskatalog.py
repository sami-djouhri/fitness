"""Der Uebungskatalog: Form im Quelltext, Inhalt im Bestand ``wissen-fitness``.

Seit 2026-12-05 stehen die Uebungen nicht mehr hier, sondern je eine Notiz in
``docker/wissen-fitness/bestand/uebungen/`` (Gitea ``vaults/wissen-fitness``).
Die Datei ist die Wahrheit, die Datenbank die Projektion, wie beim Rezept-Vault.
Dieses Modul liest den Bestand beim Import (``services/uebungs_bestand.py``)
und bietet ihn unter den alten Namen an (``KATALOG``, ``UMBENENNUNGEN``,
``ZUSAMMENLEGUNGEN``, ``BEWEGUNG_JE_UEBUNG``). Hat der Bestand einen Befund, ist
``KATALOG`` leer und ``BEFUNDE`` nennt ihn: der Abgleich spielt dann nichts ein
und die Datenbank behaelt ihren Katalog (fail-closed).

Eine Uebung aendern heisst: die Notiz aendern, ``wissen-fitness/pruefen.sh``,
committen, Fitness neu starten. Die folgenden Abschnitte beschreiben die
Eigenschaften einer Notiz; die Namen sind dieselben wie in ``Katalogeintrag``.

Bis 2026-12-05: der Katalog als Quelltext
-----------------------------------------

Warum hier und nicht in einer Migration
---------------------------------------

Bis 2026-09 stand der Katalog in ``0001_initial_schema`` und
``0006_seed_stretching_exercises``, also in Wanderungsschritten, die man nicht
noch einmal ausfuehrt. Eine Uebung zu korrigieren hiess damit: eine neue
Migration schreiben. Entsprechend wurde nie eine korrigiert. Jetzt liegt der
Katalog hier, und ``katalog_einspielen`` gleicht ihn bei jedem Start gegen die
Datenbank ab: neue Eintraege kommen dazu, geaenderte Stammdaten werden
nachgezogen, nichts wird geloescht.

Was an einer Uebung dranhaengt
------------------------------

``muskeln``
    Muskelkennung aus ``services/muskulatur.py`` auf einen Anteil zwischen
    0 und 1. Das ist der Unterschied zum alten ``primary``/``secondary``:
    ein Klimmzug traegt den Latissimus mit 1.0 und den Bizeps mit 0.6, und
    genau so wird er in der Wochenrechnung gezaehlt. Die alte Zweiteilung
    zwang dazu, entweder zu viel oder gar nichts zu zaehlen.

``kg_anteil``
    Der Anteil des Koerpergewichts, den die Uebung tatsaechlich bewegt.
    Ohne dieses Feld erzeugt jede Koerpergewichtsuebung null Volumen,
    weil ``weight_kg`` leer bleibt. Wer zu Hause mit Klimmzuegen und
    Liegestuetzen trainiert, sah in der Statistik bisher eine Nulllinie und
    in der Muskelbilanz nichts. Die Werte stammen aus Kraftmessplatten-
    Untersuchungen zur Liegestuetze (rund 64 Prozent in der oberen, 75 in der
    unteren Position) und sind fuer die uebrigen Uebungen daran anschlussfaehig
    geschaetzt. Sie sind Naeherungen und als solche ausgewiesen, aber eine
    Naeherung schlaegt eine Null.

``muster``
    Bewegungsmuster. Traegt die 3D-Vorfuehrung: animiert wird das Muster,
    nicht die einzelne Uebung. Sonst braeuchte jede der ueber
    zweihundert Uebungen eine eigene Keyframe-Spur, und die letzten fuenfzig
    bekaemen nie eine.

``BEWEGUNG_JE_UEBUNG`` (seit 2026-11-29)
    Wo das Muster die Uebung falsch vorfuehrt, eine eigene Bewegung aus
    ``frontend/src/koerper/bewegungen.ts``: die Liegestuetze teilt sich das
    Muster mit dem Bankdruecken, lag damit aber auf dem Ruecken. Nur das Bild
    folgt der Bewegung; Volumen und Vorschlaege rechnen weiter mit ``muster``.

``reihe`` / ``stufe``
    Progressionsreihe fuer Koerpergewichtstraining. Wer keine Klimmzuege
    schafft, bekommt Stufe 2 derselben Reihe vorgeschlagen statt der
    Belehrung, er solle halt Klimmzuege machen.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Katalogeintrag:
    name: str
    kategorie: str
    equipment: str
    muskeln: dict[str, float]
    muster: str
    benoetigt: tuple[str, ...] = ()
    grunduebung: bool = False
    einseitig: bool = False
    kg_anteil: float = 0.0
    griff: str = ""
    reihe: str = ""
    stufe: int = 0
    wdh_min: int = 8
    wdh_max: int = 12
    pause_s: int = 90
    ausfuehrung: str = ""
    fehler: str = ""
    # Zeitbasiert statt wiederholungsbasiert (Plank, Hang, Cardio).
    ist_zeit: bool = False


# Im Container ist der Bestand read-only unter /app/uebungen eingehaengt
# (docker-compose.yml); im Quellbaum liegt er neben dem Projekt.
BESTAND_PFAD = Path(os.environ.get(
    "FITNESS_UEBUNGS_BESTAND",
    Path(__file__).resolve().parents[3] / "wissen-fitness" / "bestand"))

from app.services.uebungs_bestand import lesen as _lesen  # noqa: E402

_BESTAND = _lesen(BESTAND_PFAD, Katalogeintrag)
BEFUNDE: list[str] = _BESTAND.befunde
if BEFUNDE:
    log.error("Uebungsbestand %s hat %d Befunde, Katalog bleibt leer: %s",
              BESTAND_PFAD, len(BEFUNDE), "; ".join(BEFUNDE[:5]))

KATALOG: list[Katalogeintrag] = _BESTAND.eintraege

# Alte Namen, die es im Bestand gibt und die jetzt anders heissen. Der
# Abgleich benennt sie um, statt eine zweite Uebung daneben anzulegen: sonst
# haette ein Nutzer "Klimmzüge" mit Historie und "Klimmzüge Obergriff" ohne.
UMBENENNUNGEN: dict[str, str] = _BESTAND.umbenennungen

# Doppel im Katalog: dieselbe Uebung stand zweimal unter zwei Namen. Der Abgleich
# haengt Saetze, Planeintraege, Rekorde und Auswahl vom alten auf den bleibenden
# Eintrag um und loescht den alten (``services/katalog._zusammenlegen``). Anders
# als bei UMBENENNUNGEN gibt es den bleibenden Eintrag schon in der Datenbank.
ZUSAMMENLEGUNGEN: dict[str, str] = _BESTAND.zusammenlegungen

# Eigene Bewegung fuer das Bild, wo das Muster falsch vorfuehrt (Eigenschaft
# ``bewegung`` der Notiz).
BEWEGUNG_JE_UEBUNG: dict[str, str] = _BESTAND.bewegung


def bewegung(e: Katalogeintrag) -> str:
    """Welche Bewegung das Bild der Uebung zeigt."""
    return BEWEGUNG_JE_UEBUNG.get(e.name, e.muster)


def nach_name() -> dict[str, Katalogeintrag]:
    return {e.name: e for e in KATALOG}


def bewegungsmuster() -> set[str]:
    return {e.muster for e in KATALOG}
