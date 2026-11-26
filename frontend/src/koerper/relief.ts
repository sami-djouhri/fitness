/**
 * Die Muskeln in die Haut formen und jedem Hautpunkt seinen Muskel geben.
 *
 * Vorher saß jeder Muskel als eigene Kugel auf dem Körper. Jetzt bleibt der
 * Körper eine durchgehende Fläche, und die Muskeln heben sie an: für jeden
 * Hautpunkt wird entlang seiner Normalen gemessen, wie weit die äußerste
 * Muskelform darüber hinausragt, und der Punkt so weit (gedämpft) nach außen
 * geschoben. Danach wird die Höhe über die Nachbarn geglättet, damit aus den
 * Formen weiche Muskelbäuche werden und keine Kanten.
 *
 * Derselbe Muskel, der am weitesten hinausragt, ist der Muskel dieses
 * Punktes: er färbt ihn ein und wird beim Antippen gewählt.
 *
 * Gerechnet wird in der Neutralstellung (alle Gelenke auf null). Das
 * Ergebnis bleibt im Gitter des Knochens liegen und bewegt sich mit ihm.
 * Ein Muskel, der über ein Gelenk reicht (Deltamuskel, Gesäß), wird dafür
 * auf beiden Seiten eingetragen, siehe ``erlaubt``.
 */

import * as THREE from 'three';
import { KNOCHEN, type KnochenId } from './skelett';
import type { Form, Muskelform } from './muskelformen';
import type { Gitter, Koerperteil } from './geometrie';

/** Wie stark die Muskelform die Haut anhebt. 1 hieße: volle Form. */
const DAEMPFUNG = 0.62;
/** Wie weit entlang der Normalen gesucht wird, in Dezimetern. */
const SUCHWEITE = 1.0;
const SCHRITTE = 8;
const GLAETTUNGEN = 3;
/**
 * Haut bis zu dieser Nähe (Wert der Innen-Prüfung, 0 ist der Rand der Form)
 * nimmt den nächsten Muskel an.
 */
const NAH = 0.55;

const GRAD = Math.PI / 180;

/** Lage jedes Knochens in der Neutralstellung, im Koordinatensystem der Wurzel. */
export function knochenUrsprung(): Record<KnochenId, THREE.Vector3> {
  const aus = {} as Record<KnochenId, THREE.Vector3>;
  for (const k of KNOCHEN) {
    const p = new THREE.Vector3(...k.position);
    if (k.eltern) p.add(aus[k.eltern]);
    aus[k.id] = p;
  }
  return aus;
}

/**
 * Darf ein Muskel an Knochen ``m`` die Haut des Teils an Knochen ``t`` formen?
 *
 * Gleicher Knochen immer. Dazu die Muskeln, deren Knochen keine eigene Haut
 * hat (Schulter) oder die sichtbar über ein Gelenk reichen. Ohne diese
 * Liste formte der Latissimus auch den Oberarm, sobald der nah genug lag, und
 * der Arm trug beim Heben ein Stück Rücken mit.
 */
const UEBER_GELENK: Record<string, string[]> = {
  schulter_l: ['brustkorb', 'oberarm_l'],
  schulter_r: ['brustkorb', 'oberarm_r'],
  hals: ['brustkorb'],
  becken: ['oberschenkel_l', 'oberschenkel_r', 'lende'],
  lende: ['brustkorb', 'becken'],
  brustkorb: ['lende'],
};

function erlaubt(muskelKnochen: string, teilKnochen: string): boolean {
  return muskelKnochen === teilKnochen
    || (UEBER_GELENK[muskelKnochen] ?? []).includes(teilKnochen);
}

/** Innen-Prüfung im Einheitsraum der Form: kleiner gleich null heißt innen. */
function innen(form: Form, x: number, y: number, z: number): number {
  let f = 1;
  let fz = 1;
  if (form === 'spindel') f = Math.max(0.05, 1 - 0.22 * y * y);
  else if (form === 'keil') f = 0.42 + 0.58 * (1 - (y + 1) / 2);
  else if (form === 'platte') fz = 0.55;
  const a = x / f;
  const c = z / (f * fz);
  return a * a + y * y + c * c - 1;
}

interface Vorbereitet {
  id: string;
  form: Form;
  mitte: THREE.Vector3;
  /** Welt nach Einheitsraum: erst zurückdrehen, dann durch die Halbachsen. */
  zurueck: THREE.Matrix3;
  halb: THREE.Vector3;
  knochen: string;
  /** Quadrat des Radius, außerhalb dessen kein Strahl die Form erreicht. */
  huelle2: number;
}

function vorbereiten(m: Muskelform, ursprung: Record<KnochenId, THREE.Vector3>): Vorbereitet {
  const mitte = new THREE.Vector3(...m.pos).add(ursprung[m.knochen as KnochenId]);
  const d = m.drehung ?? [0, 0, 0];
  const dreh = new THREE.Matrix4().makeRotationFromEuler(
    new THREE.Euler(d[0] * GRAD, d[1] * GRAD, d[2] * GRAD));
  const zurueck = new THREE.Matrix3().setFromMatrix4(dreh).transpose();
  const huelle = Math.max(...m.groesse) + SUCHWEITE;
  return {
    id: m.id, form: m.form, mitte, zurueck, halb: new THREE.Vector3(...m.groesse),
    knochen: m.knochen, huelle2: huelle * huelle,
  };
}

export interface Relief {
  /** Muskelkennung je Hautpunkt, null für Haut ohne Muskel. */
  muskel: (string | null)[];
  /** 0 bis 1, wie stark der Punkt an der Grenze zweier Muskeln liegt. */
  fuge: Float32Array;
  /** Vier Gitternachbarn je Punkt, -1 wo keiner ist. Für das Weichzeichnen der Farben. */
  nachbarn: Int32Array;
}

export function reliefFormen(
  teil: Koerperteil, gitter: Gitter, muskeln: Muskelform[],
  ursprung: Record<KnochenId, THREE.Vector3>,
): Relief {
  const g = gitter.geometrie;
  const pos = g.attributes.position as THREE.BufferAttribute;
  const nor = g.attributes.normal as THREE.BufferAttribute;
  const anzahl = pos.count;
  const basis = ursprung[teil.knochen];

  const kandidaten = muskeln
    .filter((m) => erlaubt(m.knochen, teil.knochen))
    .map((m) => vorbereiten(m, ursprung));

  const hoehe = new Float32Array(anzahl);
  const muskel: (string | null)[] = new Array(anzahl).fill(null);

  const p = new THREE.Vector3();
  const n = new THREE.Vector3();
  const o = new THREE.Vector3();
  const r = new THREE.Vector3();
  for (let i = 0; i < anzahl; i++) {
    p.set(pos.getX(i), pos.getY(i), pos.getZ(i)).add(basis);
    n.set(nor.getX(i), nor.getY(i), nor.getZ(i));
    let beste = -1;
    let besterMuskel: string | null = null;
    let naechsteNaehe = NAH;
    let naechsterMuskel: string | null = null;
    for (const k of kandidaten) {
      // Vorfilter: ohne ihn rechnete der Aufbau knapp drei Sekunden, weil
      // jeder Hautpunkt jeden Muskel seines Knochens abtastete.
      if (p.distanceToSquared(k.mitte) > k.huelle2) continue;
      o.copy(p).sub(k.mitte).applyMatrix3(k.zurueck).divide(k.halb);
      r.copy(n).applyMatrix3(k.zurueck).divide(k.halb);
      // Wie nah liegt der Punkt selbst an der Form? Für Haut, die kein
      // Strahl trifft, die aber direkt neben dem Muskel liegt.
      const naehe = innen(k.form, o.x, o.y, o.z);
      if (naehe < naechsteNaehe) {
        naechsteNaehe = naehe;
        naechsterMuskel = k.id;
      }
      // Erst die umhüllende Kugel im Einheitsraum, analytisch: jede Form
      // liegt in ihr. Trifft der Strahl sie nicht, trifft er die Form nicht.
      const qa = r.x * r.x + r.y * r.y + r.z * r.z;
      const qb = 2 * (o.x * r.x + o.y * r.y + o.z * r.z);
      const qc = o.x * o.x + o.y * o.y + o.z * o.z - 1;
      const disk = qb * qb - 4 * qa * qc;
      if (disk <= 0) continue;
      const wurzel = Math.sqrt(disk);
      const ein = Math.max(0, (-qb - wurzel) / (2 * qa));
      const aus = Math.min(SUCHWEITE, (-qb + wurzel) / (2 * qa));
      if (aus <= ein) continue;
      let lo: number;
      let hi: number;
      if (k.form === 'rund') {
        // Die runde Form ist die Kugel selbst: der Austritt ist exakt.
        if (aus >= SUCHWEITE) continue;
        lo = aus;
        hi = aus;
      } else {
        // Sonst das Stück in der Kugel abtasten und den Austritt eingrenzen.
        let letzteInnen = -1;
        for (let s = 0; s <= SCHRITTE; s++) {
          const t = ein + ((aus - ein) * s) / SCHRITTE;
          if (innen(k.form, o.x + r.x * t, o.y + r.y * t, o.z + r.z * t) <= 0) letzteInnen = s;
        }
        if (letzteInnen < 0) continue;
        lo = ein + ((aus - ein) * letzteInnen) / SCHRITTE;
        hi = ein + ((aus - ein) * Math.min(SCHRITTE, letzteInnen + 1)) / SCHRITTE;
        for (let b = 0; b < 6; b++) {
          const t = (lo + hi) / 2;
          if (innen(k.form, o.x + r.x * t, o.y + r.y * t, o.z + r.z * t) <= 0) lo = t;
          else hi = t;
        }
      }
      if (lo > beste) {
        beste = lo;
        besterMuskel = k.id;
      }
    }
    if (besterMuskel) {
      hoehe[i] = beste * DAEMPFUNG;
      muskel[i] = besterMuskel;
    } else if (naechsterMuskel) {
      // Ohne diese Zeile lagen zwischen Brust und Bauch und zwischen den
      // Oberschenkelköpfen Streifen nackter Haut, und die Figur sah gefleckt
      // aus. Ein Wachsen über Gitterschritte füllte dagegen zu viel: der
      // Hüftbeuger färbte das ganze Becken. Nähe zur Form folgt ihrem Umriss.
      muskel[i] = naechsterMuskel;
    }
  }

  // Glätten über die vier Gitternachbarn. Die Deckelringe bleiben dabei
  // stehen, sonst wandern die Pole.
  const U = gitter.umfang;
  const R = gitter.ringe;
  const puffer = new Float32Array(anzahl);
  for (let durchgang = 0; durchgang < GLAETTUNGEN; durchgang++) {
    for (let i = 0; i < R; i++) {
      for (let j = 0; j < U; j++) {
        const k = i * U + j;
        if (i === 0 || i === R - 1) { puffer[k] = hoehe[k]; continue; }
        const summe = hoehe[(i - 1) * U + j] + hoehe[(i + 1) * U + j]
          + hoehe[i * U + ((j + 1) % U)] + hoehe[i * U + ((j + U - 1) % U)];
        puffer[k] = hoehe[k] * 0.4 + summe * 0.15;
      }
    }
    hoehe.set(puffer);
  }

  for (let i = 0; i < anzahl; i++) {
    if (hoehe[i] === 0) continue;
    pos.setXYZ(i,
      pos.getX(i) + nor.getX(i) * hoehe[i],
      pos.getY(i) + nor.getY(i) * hoehe[i],
      pos.getZ(i) + nor.getZ(i) * hoehe[i]);
  }
  pos.needsUpdate = true;
  g.computeVertexNormals();

  // Nachbarn einmal als feste Tabelle, -1 für fehlende (erster, letzter Ring).
  const nb = new Int32Array(anzahl * 4);
  for (let k = 0; k < anzahl; k++) {
    const i = Math.floor(k / U);
    const j = k % U;
    nb[k * 4] = i * U + ((j + 1) % U);
    nb[k * 4 + 1] = i * U + ((j + U - 1) % U);
    nb[k * 4 + 2] = i > 0 ? (i - 1) * U + j : -1;
    nb[k * 4 + 3] = i < R - 1 ? (i + 1) * U + j : -1;
  }
  // Fuge: Grenzpunkte, danach weich gezeichnet, damit aus der Treppe des
  // Gitters eine ruhige Linie wird.
  let fuge = new Float32Array(anzahl);
  for (let k = 0; k < anzahl; k++) {
    for (let q = 0; q < 4; q++) {
      const x = nb[k * 4 + q];
      if (x >= 0 && muskel[x] !== muskel[k]) { fuge[k] = 1; break; }
    }
  }
  for (let durchgang = 0; durchgang < 2; durchgang++) {
    const weich = new Float32Array(anzahl);
    for (let k = 0; k < anzahl; k++) {
      let summe = fuge[k] * 2;
      let zahl = 2;
      for (let q = 0; q < 4; q++) {
        const x = nb[k * 4 + q];
        if (x >= 0) { summe += fuge[x]; zahl++; }
      }
      weich[k] = summe / zahl;
    }
    fuge = weich;
  }
  return { muskel, fuge, nachbarn: nb };
}
