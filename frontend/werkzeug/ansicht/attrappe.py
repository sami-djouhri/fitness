#!/usr/bin/env python3
"""Erfundene API-Antworten fuer die Ansichtsprobe des Webs.

Nur Katalog und Muskel-Registry kommen aus dem Code (beide sind
oeffentliches Wissen, keine Nutzerdaten); jede Zahl, jedes Training und
jeder Rekord ist ausgedacht. Echte Daten fotografieren wir nie.

Aufruf: python3 -I attrappe.py <ausgabe.json>
"""
import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(WURZEL))

from app.data.uebungskatalog import KATALOG  # noqa: E402
from app.services.muskulatur import GRUPPEN, MUSKELN, REGIONEN  # noqa: E402

uebungen = []
for i, e in enumerate(KATALOG, start=1):
    haupt = [m for m, w in e.muskeln.items() if w >= 0.8]
    neben = [m for m, w in e.muskeln.items() if w < 0.8]
    uebungen.append({
        "id": i, "name": e.name, "category": e.kategorie, "equipment": e.equipment,
        "primary_muscles": haupt, "secondary_muscles": neben,
        "is_compound": e.grunduebung, "is_selected": True, "notes": None,
        "is_eigene": False, "muskel_anteile": e.muskeln, "benoetigt": list(e.benoetigt),
        "muster": e.muster, "kg_anteil": e.kg_anteil, "griff": e.griff or None,
        "reihe": e.reihe or None, "stufe": e.stufe, "einseitig": e.einseitig,
        "ist_zeit": e.ist_zeit, "wdh_min": e.wdh_min, "wdh_max": e.wdh_max,
        "pause_s": e.pause_s, "ausfuehrung": e.ausfuehrung or None,
        "fehler": e.fehler or None, "machbar": i % 7 != 0,
        "fehlt_namen": [] if i % 7 else ["Kurzhantel"],
        "animation": None,
    })

gruppen = list(GRUPPEN.values())
frische = [{
    "gruppe": g.id, "name": g.name, "region": g.region,
    "stunden_seit": 10 + (k * 17) % 90, "frische": ((k * 37) % 100) / 100,
    "bereit_in_stunden": (k * 11) % 40, "letzte_saetze": 3 + k % 5,
} for k, g in enumerate(gruppen)]
volumen = [{
    "gruppe": g.id, "name": g.name, "region": g.region, "direkt": (k * 3) % 14,
    "gewichtet": (k * 3) % 14 + 1.5, "volumen_kg": 900 + k * 120,
    "bewertung": ["unter_mv", "erhaltung", "unter_mev", "im_korridor", "ueber_mav"][k % 5],
    "mv": g.mv, "mev": g.mev, "mav_min": g.mav_min, "mav_max": g.mav_max, "mrv": g.mrv,
    "hinweis": "",
} for k, g in enumerate(gruppen)]

def jetzt_uebung(u, saetze, wdh, kg, quelle):
    return {"exercise_id": u["id"], "name": u["name"], "kategorie": u["category"],
            "equipment": u["equipment"], "gruppenname": u["category"], "saetze": saetze,
            "pause_s": 90, "wdh": wdh, "gewicht_kg": kg, "gewicht_quelle": quelle,
            "begruendung": "", "gekuerzt_von": None, "ergaenzt": False}

auswahl = [u for u in uebungen if u["is_compound"]][:5]
daten = {
    "/api/progress/summary": {"workouts_7d": 2, "workouts_30d": 9, "total_volume_7d": 8400,
                              "current_streak": 3, "last_workout": "2026-01-14T18:00:00",
                              "next_plan_day": "Oberkörper A", "next_plan_day_id": 1,
                              "tagestyp": "Arbeit", "tagestyp_hinweis": None,
                              "vorschlag_optional": False},
    "/api/training/jetzt": {
        "minuten": 45, "minuten_quelle": "kalender", "quelle": "plan",
        "titel": "Oberkörper A", "begruendung": "Brust und Rücken sind wieder frisch, die Beine noch belastet.",
        "geplante_minuten": 44,
        "uebungen": [jetzt_uebung(auswahl[0], 3, 10, 42.5, "gemessen"),
                     jetzt_uebung(auswahl[1], 3, 8, 30.0, "geschaetzt"),
                     jetzt_uebung(auswahl[2], 3, 12, None, "ohne"),
                     jetzt_uebung(auswahl[3], 2, 10, 17.5, "gemessen")],
        "gruppen": ["brust", "ruecken"], "plantag": "Oberkörper A", "plantag_id": 1,
        "hinweise": ["Heute ist ein Arbeitstag, 45 Minuten sind eingeplant."],
        "warnungen": [], "fehlende_ausruestung": []},
    "/api/analyse/frische": frische,
    "/api/analyse/volumen": volumen,
    "/api/analyse/registry": {
        "regionen": [{"id": k, "name": v} for k, v in REGIONEN.items()],
        "gruppen": [{"id": g.id, "name": g.name, "region": g.region, "ppl": g.ppl, "mv": g.mv,
                     "mev": g.mev, "mav_min": g.mav_min, "mav_max": g.mav_max, "mrv": g.mrv,
                     "erholung_stunden": g.erholung_stunden} for g in gruppen],
        "muskeln": [{"id": m.id, "name": m.name, "fachname": m.fachname, "gruppe": m.gruppe,
                     "ansicht": m.ansicht, "funktion": m.funktion} for m in MUSKELN.values()]},
    "/api/analyse/muskeln": {m: {"saetze": (k * 5) % 12, "volumen_kg": 300 + k * 40,
                                 "tage_seit": k % 6} for k, m in enumerate(MUSKELN)},
    "/api/progress/prs/recent": [
        {"id": 1, "exercise_id": auswahl[0]["id"], "exercise_name": auswahl[0]["name"],
         "pr_type": "max_weight", "value": 45, "achieved_at": "2026-01-12T18:00:00", "workout_set_id": 1},
        {"id": 2, "exercise_id": auswahl[2]["id"], "exercise_name": auswahl[2]["name"],
         "pr_type": "max_reps", "value": 14, "achieved_at": "2026-01-10T18:00:00", "workout_set_id": 2}],
    "/api/profil": {"geraete": ["kurzhantel", "klimmzugstange", "bank"], "eingerichtet": True,
                    "neue_geraete": [], "uebungen_machbar": 140, "uebungen_gesamt": 236,
                    "erfahrung": "fortgeschritten", "ziel": "muskelaufbau",
                    "trainingstage_pro_woche": 3, "gewichtsschritt_kg": 2.5, "kurzhantel_max_kg": 24,
                    "koerpergewicht_kg": 70, "koerpergroesse_cm": 170, "geburtsjahr": 1990,
                    "geschlecht": "divers", "einschraenkungen": [], "zielbereich_wdh": [8, 12]},
    "/api/exercises": uebungen,
    "/api/progress/recommendations": {"recommendations": [], "hinweise": []},
    "/api/profil/geraete": [],
}
# Übungsbilder wie der Dienst sie meldet, sofern schon gerendert.
verzeichnis = WURZEL / "frontend" / "public" / "uebungen" / "verzeichnis.json"
if verzeichnis.is_file():
    v = json.loads(verzeichnis.read_text(encoding="utf-8"))
    for u in uebungen:
        e = v["uebungen"].get(u["name"])
        if e and (verzeichnis.parent / e["datei"]).is_file():
            u["animation"] = {"url": f"/uebungen/{e['datei']}", "rahmen": v["rahmen"],
                              "groesse": v["groesse"], "dauer_ms": e["dauer_ms"]}
for u in uebungen[:60]:
    daten[f"/api/exercises/{u['id']}"] = u
    daten[f"/api/exercises/{u['id']}/progression"] = None
daten["/api/progress/strength-level"] = None
# Koerpermasse: Definitionen aus dem Code, Werte erfunden. Ohne diesen Eintrag
# stuerzte die Koerperseite in der Probe ab (die Attrappe lieferte []).
from app.services import koerpermasse as _km  # noqa: E402
daten["/api/body/masse"] = {
    "allgemein": _km.ALLGEMEIN, "definitionen": _km.definitionen(),
    "aktuell": {"oberarm_l": {"wert_cm": 33.5, "datum": "2026-12-15", "vorher_cm": 33.0, "vorher_datum": "2026-11-15"},
                "oberarm_r": {"wert_cm": 34.5, "datum": "2026-12-15", "vorher_cm": 34.5, "vorher_datum": "2026-11-15"}},
    "figur": {},
}
daten["/api/analyse/seiten"] = {
    "wochen": 12, "gleich_bis_prozent": 3.0, "tendenz": "links",
    "uebungen": [
        {"exercise_id": 1, "name": "Bulgarische Kniebeugen", "einheit": "kg",
         "links": 26.7, "rechts": 30.0, "abstand_prozent": 11.0, "schwache_seite": "links",
         "verlauf": [{"datum": "2026-11-20", "links": 24.0, "rechts": 29.3},
                     {"datum": "2026-12-04", "links": 25.3, "rechts": 29.3},
                     {"datum": "2026-12-18", "links": 26.7, "rechts": 30.0}]},
        {"exercise_id": 2, "name": "Kurzhantel-Rudern einarmig", "einheit": "kg",
         "links": 32.0, "rechts": 32.5, "abstand_prozent": 1.5, "schwache_seite": None,
         "verlauf": []},
    ],
}
def _satz(i, nr, seite, kg, wdh, fertig):
    return {"id": i, "exercise_id": 1, "exercise_name": "Bulgarische Kniebeugen",
            "set_number": nr, "weight_kg": kg, "reps": wdh, "duration_seconds": None,
            "distance_meters": None, "rpe": None, "is_warmup": False, "set_type": "normal",
            "group_id": None, "notes": None, "is_completed": fertig, "completed_at": None,
            "seite": seite}
daten["/api/workouts/901"] = {
    "id": 901, "plan_day_id": None, "plan_day_name": None, "name": "Beine",
    "started_at": "2026-12-22T09:00:00Z", "finished_at": None, "notes": None, "rating": None,
    "sets": [_satz(1, 1, "links", 10, 8, True), _satz(2, 1, "rechts", 10, 8, True),
             _satz(3, 2, "links", 10, 8, False), _satz(4, 2, "rechts", 10, 8, False)],
    "plan_targets": [],
}
Path(sys.argv[1]).write_text(json.dumps(daten, ensure_ascii=False))
print(f"{len(daten)} Antworten, {len(uebungen)} Übungen")
