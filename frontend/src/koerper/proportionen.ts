import type { KnochenId } from './skelett';
import { KOERPERTEILE } from './geometrie';

export type Figurfaktoren = Record<string, number>;

interface Zuordnung {
  /** Welches Maß den Teil weitet. */
  mass: string;
  /** Nachbar am oberen und unteren Ende; null heißt Grundform (Kopf, Hand, Fuß), undefined eigener Faktor. */
  oben?: KnochenId | null;
  unten?: KnochenId | null;
}

const TEILE: Partial<Record<KnochenId, Zuordnung>> = {
  hals: { mass: 'nacken', oben: null, unten: 'brustkorb' },
  brustkorb: { mass: 'brust', oben: 'hals', unten: 'lende' },
  lende: { mass: 'bauch', oben: 'brustkorb', unten: 'becken' },
  becken: { mass: 'huefte', oben: 'lende' },
  oberarm_l: { mass: 'oberarm_l', unten: 'unterarm_l' },
  unterarm_l: { mass: 'unterarm_l', oben: 'oberarm_l', unten: null },
  oberarm_r: { mass: 'oberarm_r', unten: 'unterarm_r' },
  unterarm_r: { mass: 'unterarm_r', oben: 'oberarm_r', unten: null },
  oberschenkel_l: { mass: 'oberschenkel_l', unten: 'unterschenkel_l' },
  unterschenkel_l: { mass: 'wade_l', oben: 'oberschenkel_l', unten: null },
  oberschenkel_r: { mass: 'oberschenkel_r', unten: 'unterschenkel_r' },
  unterschenkel_r: { mass: 'wade_r', oben: 'oberschenkel_r', unten: null },
};

/** Anteil der Teillänge, über den ein Ende zum Gelenkwert übergeht. */
const UEBERGANG = 0.25;

function faktorVon(k: KnochenId | null | undefined, figur: Figurfaktoren): number {
  if (!k) return 1;
  const z = TEILE[k];
  return z ? figur[z.mass] ?? 1 : 1;
}

/** Hat die Figur überhaupt etwas zu weiten? */
export function mitFaktoren(figur: Figurfaktoren | null | undefined): figur is Figurfaktoren {
  return !!figur && Object.values(figur).some((f) => Math.abs(f - 1) > 0.005);
}

/** Ein Schlüssel, der sich nur ändert, wenn sich die Form ändert. */
export function figurSchluessel(figur: Figurfaktoren | null | undefined): string {
  if (!mitFaktoren(figur)) return 'grundform';
  return Object.keys(figur).sort().map((k) => `${k}:${figur[k].toFixed(3)}`).join(',');
}

/** Faktor am Ort y eines Teils, mit weichem Übergang an beiden Enden. */
export function faktorBei(knochen: KnochenId, t: number, figur: Figurfaktoren): number {
  const z = TEILE[knochen];
  if (!z) return 1;
  const f = figur[z.mass] ?? 1;
  const gelenk = (n: KnochenId | null | undefined) => (n === undefined ? f : (f + faktorVon(n, figur)) / 2);
  if (t > 1 - UEBERGANG) {
    const a = (t - (1 - UEBERGANG)) / UEBERGANG;
    return f + (gelenk(z.oben) - f) * a;
  }
  if (t < UEBERGANG) {
    const a = (UEBERGANG - t) / UEBERGANG;
    return f + (gelenk(z.unten) - f) * a;
  }
  return f;
}

/**
 * Die Punkte eines Hautteils quer zur Achse weiten, an Ort und Stelle.
 * Gibt zurück, ob sich etwas geändert hat.
 *
 * Die Schulterbreite sitzt im Brustkorb: oberhalb der Brust weitet sie nur
 * die Breite, nicht die Tiefe.
 */
export function proportionieren(position: Float32Array, knochen: KnochenId, figur: Figurfaktoren): boolean {
  const z = TEILE[knochen];
  if (!z) return false;
  // Über die Stützringe, nicht über die Punkte: die Deckel ragen über das
  // Ende hinaus, und mit ihnen läge der Gelenkwert nicht auf dem Nahtring, auf
  // dem sich die Nachbarn treffen. Dort müssen beide denselben Faktor haben.
  const ringe = KOERPERTEILE.find((t) => t.knochen === knochen)!.ringe.map((r) => r.y);
  const min = Math.min(...ringe);
  const laenge = Math.max(...ringe) - min || 1;
  const schultern = knochen === 'brustkorb' && figur.schultern !== undefined
    ? figur.schultern / (figur.brust ?? 1) : 1;
  let geaendert = false;
  for (let i = 0; i < position.length; i += 3) {
    const y = position[i + 1];
    const f = faktorBei(knochen, Math.min(1, Math.max(0, (y - min) / laenge)), figur);
    // Schulterhöhe des Brustkorbs: von y 0,9 (Brust) bis 1,45 (Schulter) hineinblenden.
    const s = schultern === 1 ? 1 : 1 + (schultern - 1) * Math.min(1, Math.max(0, (y - 0.9) / 0.55));
    if (f === 1 && s === 1) continue;
    position[i] *= f * s;
    position[i + 2] *= f;
    geaendert = true;
  }
  return geaendert;
}
