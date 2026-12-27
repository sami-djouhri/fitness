
import type { JetztUebung, TrainingJetzt } from './types';

export function ziel(u: JetztUebung): string {
  const kopf = `${u.saetze} x ${u.wdh ?? '?'}`;
  if (u.gewicht_kg != null) {
    const tilde = u.gewicht_quelle === 'geschaetzt' ? '~' : '';
    return `${kopf} @ ${tilde}${u.gewicht_kg.toLocaleString('de')} kg`;
  }
  if (u.gewicht_quelle === 'fehlt') return `${kopf} @ ? kg`;
  return kopf;
}

/**
 * Was beim Start mitgegeben wird: genau diese Liste, mit diesen Sätzen.
 *
 * ``pendingPlanDayId`` geht mit, auch wenn die Übungen vom Plantag
 * abweichen. An ihr hängt die Rotation zum nächsten Plantag; ohne sie bliebe
 * der Plan für immer beim selben Tag stehen. Dass die Liste trotzdem gilt,
 * stellt das Backend sicher (``uebungen`` schlägt ``plan_day_id``).
 */
export function startzustand(jetzt: TrainingJetzt) {
  return {
    pendingName: jetzt.titel,
    pendingPlanDayId: jetzt.plantag_id ?? undefined,
    pendingUebungen: jetzt.uebungen.map((u) => ({
      exercise_id: u.exercise_id,
      saetze: u.saetze,
      wdh: u.wdh,
      gewicht_kg: u.gewicht_kg,
    })),
    // Fuer den Start ohne Netz (offlinetraining.ts): dort fehlt der Katalog,
    // Namen und Pausen kommen deshalb aus derselben Auskunft.
    pendingNamen: Object.fromEntries(jetzt.uebungen.map((u) => [u.exercise_id, u.name])),
    pendingPausen: Object.fromEntries(jetzt.uebungen.map((u) => [u.exercise_id, u.pause_s])),
  };
}

/** Bereiche, die sich für heute ausschließen lassen (Backend `heute_ohne.BEREICHE`). */
export const HEUTE_OHNE_BEREICHE: { id: string; name: string }[] = [
  { id: 'beine', name: 'Beine' },
  { id: 'ruecken', name: 'Rücken' },
  { id: 'schulter', name: 'Schulter' },
  { id: 'arme', name: 'Arme' },
];

const OHNE_SCHLUESSEL = 'fitness-heute-ohne-v1';
const heutigesDatum = () => new Date().toLocaleDateString('sv-SE');

/**
 * Die heute ausgeschlossenen Bereiche. Gemerkt mit Datum: morgen ist die
 * Wahl von selbst weg, ein vergessener Schalter sperrt nicht nächste Woche
 * noch die Beine.
 */
export function heuteOhne(): string[] {
  try {
    const roh = JSON.parse(localStorage.getItem(OHNE_SCHLUESSEL) ?? 'null');
    return roh && roh.datum === heutigesDatum() && Array.isArray(roh.bereiche) ? roh.bereiche : [];
  } catch {
    return [];
  }
}

export function heuteOhneSetzen(bereiche: string[]): void {
  localStorage.setItem(OHNE_SCHLUESSEL, JSON.stringify({ datum: heutigesDatum(), bereiche }));
}

/** Pfad für `/training/jetzt` mit Dauer und den heute ausgeschlossenen Bereichen. */
export function jetztPfad(minuten: number | null, ohne: string[]): string {
  const q = new URLSearchParams();
  if (minuten !== null) q.set('minuten', String(minuten));
  ohne.forEach((b) => q.append('ohne', b));
  const s = q.toString();
  return s ? `/training/jetzt?${s}` : '/training/jetzt';
}
