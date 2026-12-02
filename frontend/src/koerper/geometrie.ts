/**
 * Die Haut der Figur: glatte Körperteile aus Profilringen.
 *
 * Löst die Füllkugeln ab. Mit ihnen bestand die Figur aus verzerrten
 * Kugeln, auf denen weitere Kugeln als Muskeln saßen, und las sich als
 * Traube statt als Körper. Hier ist jeder Körperteil eine geschlossene Röhre,
 * deren Querschnitt sich entlang des Knochens ändert: breite Schultern,
 * schmale Taille, Wade hinten voller als vorne.
 *
 * Ein Ring beschreibt einen Querschnitt quer zur Achse des Teils. Zwischen
 * den Stützringen wird weich interpoliert (Catmull-Rom), an den Enden sitzt
 * ein runder Deckel, damit sich Gelenke beim Beugen nicht öffnen.
 *
 * Die Muskeln werden danach in diese Haut hineingeformt (relief.ts). Die
 * Gitterstruktur (Ringe mal Umfang) bleibt dafür erhalten: jeder Punkt hat
 * genau vier Nachbarn, und das braucht die Glättung des Reliefs.
 */

import * as THREE from 'three';
import type { KnochenId } from './skelett';

export interface Ring {
  /** Lage entlang der Achse des Teils, relativ zum Knochen. */
  y: number;
  /** Halbe Breite (seitlich) und halbe Tiefe (vorne-hinten). */
  rx: number;
  rz: number;
  /** Verschiebung der Ringmitte. */
  x?: number;
  z?: number;
  /** Querschnitt: 2 ist eine Ellipse, größer wird kantiger (Brustkorb). */
  n?: number;
}

export interface Koerperteil {
  id: string;
  knochen: KnochenId;
  /** Stützringe in aufsteigender oder absteigender Reihenfolge entlang y. */
  ringe: Ring[];
  /**
   * 'z' legt das Teil nach vorne (Fuß). Gebaut wird dann entlang y und um
   * die x-Achse gedreht: Ring.y wird zur Lage nach vorne, Ring.rz zur
   * halben Höhe, Ring.z verschiebt nach unten.
   */
  achse?: 'y' | 'z';
}

export interface Gitter {
  geometrie: THREE.BufferGeometry;
  /** Anzahl der Ringe nach Interpolation und Deckeln. */
  ringe: number;
  /** Punkte je Ring. */
  umfang: number;
}

export const UMFANG = 48;
/** Abstand der interpolierten Ringe entlang der Achse. */
const RINGABSTAND = 0.07;

function catmull(p0: number, p1: number, p2: number, p3: number, t: number): number {
  const t2 = t * t;
  const t3 = t2 * t;
  return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
    + (-p0 + 3 * p1 - 3 * p2 + p3) * t3);
}

function feld(r: Ring, k: keyof Ring): number {
  const v = r[k];
  if (v !== undefined) return v;
  return k === 'n' ? 2 : 0;
}

/** Stützringe verdichten: weich zwischen den Stützen, Abstand etwa RINGABSTAND. */
function verdichten(stuetzen: Ring[]): Ring[] {
  const aus: Ring[] = [];
  const schluessel: (keyof Ring)[] = ['y', 'rx', 'rz', 'x', 'z', 'n'];
  for (let i = 0; i < stuetzen.length - 1; i++) {
    const p0 = stuetzen[Math.max(0, i - 1)];
    const p1 = stuetzen[i];
    const p2 = stuetzen[i + 1];
    const p3 = stuetzen[Math.min(stuetzen.length - 1, i + 2)];
    const schritte = Math.max(2, Math.ceil(Math.abs(p2.y - p1.y) / RINGABSTAND));
    for (let s = 0; s < schritte; s++) {
      const t = s / schritte;
      const r = {} as Ring;
      for (const k of schluessel) {
        (r as unknown as Record<string, number>)[k] = catmull(
          feld(p0, k), feld(p1, k), feld(p2, k), feld(p3, k), t);
      }
      aus.push(r);
    }
  }
  aus.push({ ...stuetzen[stuetzen.length - 1] });
  return aus;
}

/**
 * Runder Deckel: Ringe, die über das Ende hinaus zu einem Pol schrumpfen.
 * Ohne ihn ist das Teil offen, und beim Beugen sieht man in die Röhre.
 */
function deckel(rand: Ring, richtung: number): Ring[] {
  const tiefe = Math.min(rand.rx, rand.rz) * 0.85;
  const aus: Ring[] = [];
  for (const k of [0.35, 0.62, 0.82, 0.94, 1.0]) {
    const f = Math.sqrt(Math.max(0, 1 - k * k));
    aus.push({ ...rand, y: rand.y + richtung * tiefe * k, rx: rand.rx * f, rz: rand.rz * f });
  }
  return aus;
}

export function gitterBauen(teil: Koerperteil): Gitter {
  const dicht = verdichten(teil.ringe);
  const richtung = Math.sign(dicht[dicht.length - 1].y - dicht[0].y) || -1;
  const ringe = [
    ...deckel(dicht[0], -richtung).reverse(),
    ...dicht,
    ...deckel(dicht[dicht.length - 1], richtung),
  ];

  const U = UMFANG;
  const pos = new Float32Array(ringe.length * U * 3);
  for (let i = 0; i < ringe.length; i++) {
    const r = ringe[i];
    const n = feld(r, 'n');
    for (let j = 0; j < U; j++) {
      // Winkel 0 zeigt nach vorne (+z), 90 Grad nach links (+x).
      const a = (j / U) * Math.PI * 2;
      const s = Math.sin(a);
      const c = Math.cos(a);
      const sx = Math.sign(s) * Math.pow(Math.abs(s), 2 / n);
      const cz = Math.sign(c) * Math.pow(Math.abs(c), 2 / n);
      const o = (i * U + j) * 3;
      pos[o] = feld(r, 'x') + r.rx * sx;
      pos[o + 1] = r.y;
      pos[o + 2] = feld(r, 'z') + r.rz * cz;
    }
  }

  // Dreiecke so gewickelt, dass die Normalen nach außen zeigen, egal in
  // welche Richtung das Teil entlang y läuft.
  const index: number[] = [];
  for (let i = 0; i < ringe.length - 1; i++) {
    for (let j = 0; j < U; j++) {
      const a = i * U + j;
      const b = i * U + ((j + 1) % U);
      const c = (i + 1) * U + j;
      const d = (i + 1) * U + ((j + 1) % U);
      if (richtung < 0) index.push(a, c, b, b, c, d);
      else index.push(a, b, c, b, d, c);
    }
  }

  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setIndex(index);
  if (teil.achse === 'z') g.rotateX(Math.PI / 2);
  g.computeVertexNormals();
  return { geometrie: g, ringe: ringe.length, umfang: U };
}

/* ------------------------------------------------------------------ */
/*  Die Körperteile                                                    */
/* ------------------------------------------------------------------ */

/**
 * Maße relativ zum jeweiligen Knochen aus skelett.ts (Dezimeter). Die Werte
 * sind an der gerenderten Figur abgeglichen, nicht ausgedacht: Schulterbreite
 * etwa das Doppelte der Hüftbreite beim Mann wäre zu viel, hier ist es rund
 * das 1,4-fache, ein trainierter, aber nicht übertriebener Körper.
 */
function arm(seite: 'l' | 'r'): Koerperteil[] {
  // Innen ist zur Körpermitte: links (x > 0) also negativ.
  const s = seite === 'l' ? 1 : -1;
  return [
    {
      id: `oberarm_${seite}`, knochen: `oberarm_${seite}`,
      ringe: [
        { y: 0.30, rx: 0.47, rz: 0.49 },
        { y: -0.20, rx: 0.48, rz: 0.50 },
        { y: -1.10, rx: 0.43, rz: 0.45 },
        { y: -2.10, rx: 0.33, rz: 0.34 },
        { y: -2.75, rx: 0.29, rz: 0.29 },
      ],
    },
    {
      id: `unterarm_${seite}`, knochen: `unterarm_${seite}`,
      ringe: [
        { y: 0.12, rx: 0.29, rz: 0.29 },
        { y: -0.65, rx: 0.34, rz: 0.31 },
        { y: -1.60, rx: 0.26, rz: 0.22 },
        { y: -2.45, rx: 0.19, rz: 0.15 },
      ],
    },
    {
      id: `hand_${seite}`, knochen: `hand_${seite}`,
      ringe: [
        { y: 0.05, rx: 0.17, rz: 0.12 },
        { y: -0.30, rx: 0.25, rz: 0.11 },
        { y: -0.65, rx: 0.24, rz: 0.09 },
        { y: -1.00, rx: 0.20, rz: 0.07 },
        { y: -1.15, rx: 0.16, rz: 0.06 },
      ],
    },
    {
      id: `daumen_${seite}`, knochen: `hand_${seite}`,
      ringe: [
        { y: -0.08, rx: 0.08, rz: 0.08, x: -0.17 * s, z: 0.05 },
        { y: -0.38, rx: 0.065, rz: 0.065, x: -0.25 * s, z: 0.10 },
        { y: -0.62, rx: 0.05, rz: 0.05, x: -0.27 * s, z: 0.12 },
      ],
    },
  ];
}

function bein(seite: 'l' | 'r'): Koerperteil[] {
  return [
    {
      id: `oberschenkel_${seite}`, knochen: `oberschenkel_${seite}`,
      ringe: [
        { y: 0.35, rx: 0.56, rz: 0.60 },
        { y: -0.40, rx: 0.60, rz: 0.62 },
        { y: -1.80, rx: 0.52, rz: 0.54 },
        { y: -3.40, rx: 0.37, rz: 0.39 },
        { y: -4.15, rx: 0.33, rz: 0.35 },
      ],
    },
    {
      id: `unterschenkel_${seite}`, knochen: `unterschenkel_${seite}`,
      ringe: [
        { y: 0.10, rx: 0.37, rz: 0.38 },
        { y: -0.95, rx: 0.46, rz: 0.52, z: -0.10 },
        { y: -2.40, rx: 0.31, rz: 0.32 },
        { y: -3.85, rx: 0.22, rz: 0.23 },
      ],
    },
    {
      id: `fuss_${seite}`, knochen: `fuss_${seite}`, achse: 'z',
      ringe: [
        { y: -0.40, rx: 0.22, rz: 0.27, z: 0.27 },
        { y: 0.20, rx: 0.28, rz: 0.25, z: 0.31 },
        { y: 0.95, rx: 0.33, rz: 0.16, z: 0.42 },
        { y: 1.40, rx: 0.31, rz: 0.11, z: 0.47 },
        { y: 1.58, rx: 0.27, rz: 0.09, z: 0.48 },
      ],
    },
  ];
}

export const KOERPERTEILE: Koerperteil[] = [
  {
    id: 'kopf', knochen: 'kopf',
    ringe: [
      { y: -0.10, rx: 0.36, rz: 0.40, z: 0.12 },
      { y: 0.15, rx: 0.48, rz: 0.58, z: 0.18 },
      { y: 0.50, rx: 0.62, rz: 0.75, z: 0.10 },
      { y: 0.95, rx: 0.70, rz: 0.85, z: 0.02 },
      { y: 1.35, rx: 0.69, rz: 0.85, z: -0.05 },
      { y: 1.62, rx: 0.58, rz: 0.72, z: -0.06 },
    ],
  },
  {
    // Nach vorne gebaut: Ring.y ist die Lage nach vorne, Ring.z schiebt nach unten.
    id: 'nase', knochen: 'kopf', achse: 'z',
    ringe: [
      { y: 0.66, rx: 0.11, rz: 0.19, z: -0.72 },
      { y: 0.92, rx: 0.09, rz: 0.13, z: -0.64 },
      { y: 1.02, rx: 0.05, rz: 0.06, z: -0.58 },
    ],
  },
  ...(['l', 'r'] as const).map((seite): Koerperteil => {
    const s = seite === 'l' ? 1 : -1;
    return {
      id: `ohr_${seite}`, knochen: 'kopf',
      ringe: [
        { y: 0.60, rx: 0.07, rz: 0.12, x: 0.67 * s, z: -0.08 },
        { y: 0.88, rx: 0.09, rz: 0.18, x: 0.71 * s, z: -0.10 },
        { y: 1.12, rx: 0.07, rz: 0.12, x: 0.69 * s, z: -0.10 },
      ],
    };
  }),
  {
    id: 'hals', knochen: 'hals',
    ringe: [
      { y: -0.20, rx: 0.60, rz: 0.50 },
      { y: 0.40, rx: 0.49, rz: 0.46 },
      { y: 0.95, rx: 0.44, rz: 0.44, z: 0.06 },
    ],
  },
  {
    id: 'brustkorb', knochen: 'brustkorb',
    ringe: [
      { y: -0.70, rx: 0.92, rz: 0.60, n: 2.4 },
      { y: 0.00, rx: 1.05, rz: 0.70, n: 2.5 },
      { y: 0.90, rx: 1.28, rz: 0.78, n: 2.6 },
      { y: 1.45, rx: 1.20, rz: 0.68, n: 2.6 },
      { y: 1.85, rx: 0.86, rz: 0.52, n: 2.3 },
      { y: 2.20, rx: 0.48, rz: 0.42 },
    ],
  },
  {
    id: 'lende', knochen: 'lende',
    ringe: [
      { y: -0.40, rx: 0.96, rz: 0.60, n: 2.3 },
      { y: 0.45, rx: 0.86, rz: 0.56, n: 2.3 },
      { y: 1.40, rx: 0.94, rz: 0.60, n: 2.4 },
    ],
  },
  {
    id: 'becken', knochen: 'becken',
    ringe: [
      { y: 0.70, rx: 0.92, rz: 0.58, n: 2.3 },
      { y: 0.05, rx: 1.06, rz: 0.64, n: 2.4 },
      { y: -0.55, rx: 1.02, rz: 0.62, n: 2.4 },
      { y: -0.95, rx: 0.62, rz: 0.46 },
    ],
  },
  ...arm('l'), ...arm('r'), ...bein('l'), ...bein('r'),
];
