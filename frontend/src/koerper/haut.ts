/**
 * Die fertige Haut als reine Zahlenfelder, damit sie aus einem Worker
 * kommen kann (Übergabe ohne Kopie) und im Hauptfaden nur noch zu Meshes
 * zusammengesetzt wird.
 */
import { KOERPERTEILE, UMFANG, gitterBauen } from './geometrie';
import { DECKELRINGE, knochenUrsprung, reliefFormen } from './relief';
import { muskelformenAlle } from './muskelformen';
import type { KnochenId } from './skelett';

export interface HautDaten {
  knochen: KnochenId;
  position: Float32Array;
  normale: Float32Array;
  index: Uint32Array;
  /** Index in ``ids`` je Punkt, -1 für Haut ohne Muskel. */
  muskel: Int16Array;
  fuge: Float32Array;
  nachbarn: Int32Array;
}

export interface HautPaket {
  ids: string[];
  teile: HautDaten[];
}

export function hautRechnen(): HautPaket {
  const muskeln = muskelformenAlle();
  const ursprung = knochenUrsprung();
  const ids = [...new Set(muskeln.map((m) => m.id))];
  const nummer = new Map(ids.map((id, i) => [id, i]));
  const teile = KOERPERTEILE.map((teil) => {
    const gitter = gitterBauen(teil);
    const relief = reliefFormen(teil, gitter, muskeln, ursprung);
    const g = gitter.geometrie;
    return {
      knochen: teil.knochen,
      position: g.attributes.position.array as Float32Array,
      normale: g.attributes.normal.array as Float32Array,
      index: new Uint32Array(g.index!.array),
      muskel: Int16Array.from(relief.muskel, (id) => (id ? nummer.get(id)! : -1)),
      fuge: relief.fuge,
      nachbarn: relief.nachbarn,
    };
  });
  naehteGlaetten(teile);
  return { ids, teile };
}

type Ende = 'anfang' | 'ende';
/** Teile, die sich auf einem gemeinsamen Ring treffen (geometrie.ts, Koerperteil.naht). */
const NAEHTE: [string, Ende, string, Ende][] = [
  ['lende', 'anfang', 'becken', 'anfang'],
  ['lende', 'ende', 'brustkorb', 'anfang'],
  ...(['l', 'r'] as const).flatMap((s): [string, Ende, string, Ende][] => [
    [`oberarm_${s}`, 'ende', `unterarm_${s}`, 'anfang'],
    [`unterarm_${s}`, 'ende', `hand_${s}`, 'anfang'],
    [`oberschenkel_${s}`, 'ende', `unterschenkel_${s}`, 'anfang'],
  ]),
];

/**
 * Gleiche Punkte reichen nicht: jedes Teil rechnet seine Normalen für sich,
 * und am Nahtring zeigen sie verschieden, je nach Steigung des Teils. Das las
 * sich als feine Lichtkante um Taille, Ellbogen und Knie. Auf dem Nahtring
 * bekommen beide Seiten deshalb dieselbe gemittelte Normale, der Ring davor
 * die Hälfte davon.
 */
function naehteGlaetten(teile: HautDaten[]): void {
  const nachId = new Map(KOERPERTEILE.map((t, i) => [t.id, teile[i]]));
  const U = UMFANG;
  // Ringnummer ab dem Nahtring nach innen, für beide Enden.
  const ring = (t: HautDaten, ende: Ende, schritt: number) => {
    const R = t.position.length / 3 / U;
    return ende === 'anfang' ? DECKELRINGE + schritt : R - 1 - DECKELRINGE - schritt;
  };
  const n = (t: HautDaten, k: number) => [t.normale[k * 3], t.normale[k * 3 + 1], t.normale[k * 3 + 2]];
  const setzen = (t: HautDaten, k: number, v: number[], anteil: number) => {
    const w = [0, 1, 2].map((i) => t.normale[k * 3 + i] * (1 - anteil) + v[i] * anteil);
    const l = Math.hypot(w[0], w[1], w[2]) || 1;
    for (let i = 0; i < 3; i++) t.normale[k * 3 + i] = w[i] / l;
  };
  for (const [aId, aEnde, bId, bEnde] of NAEHTE) {
    const a = nachId.get(aId);
    const b = nachId.get(bId);
    if (!a || !b) continue;
    for (let j = 0; j < U; j++) {
      const ka = ring(a, aEnde, 0) * U + j;
      const kb = ring(b, bEnde, 0) * U + j;
      const na = n(a, ka);
      const nb = n(b, kb);
      const mitte = [na[0] + nb[0], na[1] + nb[1], na[2] + nb[2]];
      setzen(a, ka, mitte, 1);
      setzen(b, kb, mitte, 1);
      setzen(a, ring(a, aEnde, 1) * U + j, mitte, 0.5);
      setzen(b, ring(b, bEnde, 1) * U + j, mitte, 0.5);
    }
  }
}

/** Alle Puffer eines Pakets, für die Übergabe aus dem Worker. */
export function puffer(p: HautPaket): ArrayBuffer[] {
  return p.teile.flatMap((t) => [t.position, t.normale, t.index, t.muskel, t.fuge, t.nachbarn]
    .map((a) => a.buffer as ArrayBuffer));
}
