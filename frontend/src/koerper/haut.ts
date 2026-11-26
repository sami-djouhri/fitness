/**
 * Die fertige Haut als reine Zahlenfelder, damit sie aus einem Worker
 * kommen kann (Übergabe ohne Kopie) und im Hauptfaden nur noch zu Meshes
 * zusammengesetzt wird.
 */
import { KOERPERTEILE, gitterBauen } from './geometrie';
import { knochenUrsprung, reliefFormen } from './relief';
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
  return { ids, teile };
}

/** Alle Puffer eines Pakets, für die Übergabe aus dem Worker. */
export function puffer(p: HautPaket): ArrayBuffer[] {
  return p.teile.flatMap((t) => [t.position, t.normale, t.index, t.muskel, t.fuge, t.nachbarn]
    .map((a) => a.buffer as ArrayBuffer));
}
