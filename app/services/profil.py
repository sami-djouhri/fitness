"""Das Nutzerprofil: was jemand hat, kann und will.

Genau ein Datensatz je Mandant, angelegt beim ersten Zugriff. Bis dahin
gelten die Vorbelegungen des Modells, und die App verhaelt sich wie vor der
Einfuehrung: sie schlaegt alles vor, was im Katalog steht.

``eingerichtet`` ist das Feld, das den Unterschied traegt zwischen "hat
nichts" und "hat noch nichts gesagt". Ohne diese Unterscheidung waere ein
frisches Konto von einem Konto ohne jedes Geraet nicht zu unterscheiden, und
die App muesste raten, ob sie eine Einrichtung anbieten soll oder nicht.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models import BodyMetric, Nutzerprofil
from app.services import koerper_zentral
from app.services.ausruestung import GERAETE, VORLAGEN, geraete_eines_nutzers, wahlbare_geraete

# Erfahrungsstufe auf einen Faktor, mit dem die Volumen-Landmarks skaliert
# werden. Ein Einsteiger waechst von deutlich weniger Volumen und vertraegt
# weniger, bevor die Erholung nicht mehr mitkommt.
ERFAHRUNGSFAKTOR: dict[str, float] = {
    "einsteiger": 0.7,
    "fortgeschritten": 1.0,
    "erfahren": 1.2,
}

# Zielsetzung auf den Wiederholungsbereich, in dem vorgeschlagen wird.
ZIELBEREICH: dict[str, tuple[int, int]] = {
    "kraft": (3, 6),
    "hypertrophie": (6, 12),
    "ausdauer": (12, 20),
    "erhaltung": (8, 15),
}


class ProfilService:
    def __init__(self, db: Session):
        self.db = db

    def holen(self) -> Nutzerprofil:
        """Profil des aktuellen Mandanten, angelegt falls es keines gibt.

        Das Anlegen ist kein Schreibvorgang mit Nebenwirkung: der Datensatz
        traegt nur Vorbelegungen und ``eingerichtet=False``. Die Alternative,
        ueberall mit None zu rechnen, verteilt dieselbe Fallunterscheidung
        auf ein Dutzend Stellen.
        """
        profil = self.db.query(Nutzerprofil).first()
        if profil is None:
            profil = Nutzerprofil()
            self.db.add(profil)
            self.db.flush()
        self._zentral_abgleichen(profil)
        return profil

    def _sub(self) -> str | None:
        return self.db.info.get("owner_sub") or None

    def _zentral_abgleichen(self, profil: Nutzerprofil) -> None:
        """Groesse, Gewicht, Geschlecht und Geburtsjahr vom einen Ort nachziehen.

        Seit 2026-11-21 liegen die Koerperdaten in shell-api
        (`services/koerper_zentral.py`); die Spalten hier sind Zwischenspeicher.
        Das Geburtsjahr leitet sich aus dem zentralen Geburtsdatum ab und wird
        nicht zurueckgeschrieben: zentral steht das volle Datum (Entscheid),
        eingegeben wird es in MealPrep.
        """
        sub = self._sub()
        lokal = {
            "groesse_cm": profil.koerpergroesse_cm,
            "gewicht_kg": profil.koerpergewicht_kg,
            "geschlecht": profil.geschlecht if profil.geschlecht in ("m", "w") else None,
        }
        aenderung = koerper_zentral.abgleichen(sub, lokal)
        if "groesse_cm" in aenderung:
            profil.koerpergroesse_cm = aenderung["groesse_cm"]
        if "gewicht_kg" in aenderung:
            profil.koerpergewicht_kg = aenderung["gewicht_kg"]
        if "geschlecht" in aenderung:
            profil.geschlecht = aenderung["geschlecht"]
        zentral = koerper_zentral.lesen(sub) or {}
        geburt = zentral.get("geburtsdatum")
        if geburt and profil.geburtsjahr != int(str(geburt)[:4]):
            profil.geburtsjahr = int(str(geburt)[:4])

    def geraete(self) -> frozenset[str]:
        return geraete_eines_nutzers(self.holen().geraete)

    def koerpergewicht(self) -> float | None:
        """Das aktuelle Koerpergewicht, bevorzugt aus der letzten Messung.

        Die Messung schlaegt den Profilwert: sie ist juenger und wurde
        ausdruecklich erfasst. Der Profilwert traegt den Fall, dass jemand nie
        wiegt, aber trotzdem sein Klimmzug-Volumen sehen will.
        """
        letzte = self.db.query(BodyMetric).order_by(desc(BodyMetric.date)).first()
        if letzte and letzte.weight_kg:
            return float(letzte.weight_kg)
        profil = self.holen()
        return float(profil.koerpergewicht_kg) if profil.koerpergewicht_kg else None

    def landmarkfaktor(self) -> float:
        return ERFAHRUNGSFAKTOR.get(self.holen().erfahrung, 1.0)

    def zielbereich(self) -> tuple[int, int]:
        return ZIELBEREICH.get(self.holen().ziel, (6, 12))

    def aktualisieren(self, daten: dict) -> Nutzerprofil:
        profil = self.holen()
        for feld in ("erfahrung", "ziel", "trainingstage_pro_woche",
                     "gewichtsschritt_kg", "kurzhantel_max_kg",
                     "koerpergewicht_kg", "koerpergroesse_cm", "geburtsjahr",
                     "geschlecht"):
            wert = daten.get(feld)
            if wert is not None:
                setattr(profil, feld, wert)

        if daten.get("geraete") is not None:
            # Unbekannte Kennungen fallen weg statt einen Fehler zu werfen:
            # eine aeltere App-Fassung kann ein Geraet schicken, das es
            # inzwischen nicht mehr gibt, und dafuer soll das Speichern des
            # ganzen Profils nicht scheitern.
            profil.geraete = [g for g in daten["geraete"] if g in GERAETE]
            profil.eingerichtet = True
            gesehen = daten.get("geraete_gesehen")
            self._gesehen(profil, wahlbare_geraete() if gesehen is None else gesehen)
        elif daten.get("geraete_gesehen") is not None:
            # "Hab ich nicht" auf ein neues Geraet: nur gesehen, Bestand bleibt.
            self._gesehen(profil, daten["geraete_gesehen"])
        if daten.get("einschraenkungen") is not None:
            profil.einschraenkungen = list(daten["einschraenkungen"])
        profil.aktualisiert_am = datetime.now(timezone.utc)
        zentral = {}
        if daten.get("koerpergroesse_cm") is not None:
            zentral["groesse_cm"] = daten["koerpergroesse_cm"]
        if daten.get("koerpergewicht_kg") is not None:
            zentral["gewicht_kg"] = daten["koerpergewicht_kg"]
        if daten.get("geschlecht") in ("m", "w"):
            zentral["geschlecht"] = daten["geschlecht"]
        # Sofort und nicht im Hintergrund: der naechste Lesezugriff zieht den
        # zentralen Stand und wuerde die Aenderung sonst mit dem alten
        # ueberschreiben (siehe koerper_zentral).
        koerper_zentral.schreiben(self._sub(), zentral)
        return profil

    def vorlage_anwenden(self, schluessel: str) -> Nutzerprofil:
        vorlage = VORLAGEN.get(schluessel)
        if vorlage is None:
            raise KeyError(schluessel)
        profil = self.holen()
        profil.geraete = list(vorlage["geraete"])
        profil.eingerichtet = True
        self._gesehen(profil, wahlbare_geraete())
        profil.aktualisiert_am = datetime.now(timezone.utc)
        return profil

    @staticmethod
    def _gesehen(profil: Nutzerprofil, dazu: list[str]) -> None:
        profil.geraete_gesehen = (set(profil.geraete_gesehen) | set(profil.geraete)
                                  | {g for g in dazu if g in GERAETE})

    def neue_geraete(self) -> list[str]:
        """Katalog-Geraete, ueber die noch nie entschieden wurde.

        Vor der Einrichtung leer: dann ist alles neu, und das sagt die
        Einrichtung selbst schon.
        """
        profil = self.holen()
        if not profil.eingerichtet:
            return []
        gesehen = set(profil.geraete_gesehen) | set(profil.geraete)
        return [g for g in wahlbare_geraete() if g not in gesehen]
