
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
