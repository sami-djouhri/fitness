/**
 * Körperkarte für die App: die 3D-Figur von vorne und hinten, flach.
 *
 * Die App hat kein WebGL-Modell, sondern eine Karte zum Antippen. Bis
 * 2026-11-22 waren das Ovale, eine Projektion der alten Kugelfigur. Jetzt
 * kommt die Karte aus derselben Figur wie im Web:
 *
 *   Kennungsbild  jeder Muskel in eigener Farbe, ungeglättet und unbeleuchtet.
 *                 Daraus werden Umrisse je Muskel (Polygone).
 *   Lichtbild     dieselbe Ansicht ganz in Weiß, beleuchtet, mit Fugen. Die
 *                 App färbt die Umrisse und legt das Lichtbild multiplizierend
 *                 darüber: so bekommt die flache Karte das Relief der Figur.
 *
 * Ergebnis in ``window.karte`` (gelesen von werkzeug/uebungsbilder/karte.mjs).
 */
import * as THREE from 'three';
import { skelettBauen, neutral, type KnochenId } from '../../src/koerper/skelett';
import { RUHESTELLUNG } from '../../src/koerper/muskelformen';
import { hautRechnen } from '../../src/koerper/haut';

const GRAD = Math.PI / 180;
/** Ausschnitt in Figureneinheiten: Sohle bis Scheitel, Arme mit Luft. */
const UNTEN = -0.1;
const OBEN = 17.4;

type Polygon = number[];

export interface KartenAnsicht {
  bild: string;
  muskeln: Record<string, Polygon[]>;
  haut: Polygon[];
}

export interface Karte {
  format: 1;
  breite: number;
  hoehe: number;
  /** Der Ausschnitt in Figureneinheiten (Dezimeter, Sohle bei 0), für Messpunkte. */
  ausschnitt: { links: number; rechts: number; unten: number; oben: number };
  ansichten: { vorne: KartenAnsicht; hinten: KartenAnsicht };
}

/* ------------------------------------------------------------------ */
/*  Umrisse aus einem Kennungsraster                                   */
/* ------------------------------------------------------------------ */

/**
 * Randkanten je Kennung zu geschlossenen Ringen verketten. Jede Zelle der
 * Kennung trägt ihre Seiten bei, an denen eine andere Kennung liegt, so
 * gerichtet, dass die Fläche links liegt. Gerade-ungerade gefüllt ergeben
 * die Ringe die Fläche samt Löchern.
 */
function ringe(raster: Int16Array, b: number, h: number, k: number): Polygon[] {
  const an = (x: number, y: number) => x >= 0 && y >= 0 && x < b && y < h && raster[y * b + x] === k;
  const naechste = new Map<number, number[]>();
  const schluessel = (x: number, y: number) => y * (b + 1) + x;
  const kante = (x1: number, y1: number, x2: number, y2: number) => {
    const s = schluessel(x1, y1);
    const liste = naechste.get(s) ?? [];
    liste.push(schluessel(x2, y2));
    naechste.set(s, liste);
  };
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < b; x++) {
      if (!an(x, y)) continue;
      if (!an(x, y - 1)) kante(x, y, x + 1, y);
      if (!an(x + 1, y)) kante(x + 1, y, x + 1, y + 1);
      if (!an(x, y + 1)) kante(x + 1, y + 1, x, y + 1);
      if (!an(x - 1, y)) kante(x, y + 1, x, y);
    }
  }
  const aus: Polygon[] = [];
  for (const start of [...naechste.keys()]) {
    while ((naechste.get(start)?.length ?? 0) > 0) {
      const punkte: [number, number][] = [];
      let s = start;
      for (let schutz = 0; schutz < 1e6; schutz++) {
        punkte.push([s % (b + 1), Math.floor(s / (b + 1))]);
        const liste = naechste.get(s);
        if (!liste || liste.length === 0) break;
        s = liste.pop()!;
        if (s === start) break;
      }
      if (punkte.length >= 8) aus.push(glaetten(vereinfachen(punkte, 1.1)));
    }
  }
  return aus;
}

/** Douglas-Peucker auf einem offenen Linienzug, Endpunkte bleiben. */
function dpOffen(p: [number, number][], eps: number): [number, number][] {
  if (p.length < 3) return p;
  const [ax, ay] = p[0];
  const [zx, zy] = p[p.length - 1];
  const dx = zx - ax;
  const dy = zy - ay;
  const l = Math.hypot(dx, dy) || 1;
  let weit = 0;
  let wo = -1;
  for (let i = 1; i < p.length - 1; i++) {
    const d = Math.abs(dy * p[i][0] - dx * p[i][1] + zx * ay - zy * ax) / l;
    if (d > weit) { weit = d; wo = i; }
  }
  if (weit <= eps) return [p[0], p[p.length - 1]];
  const links = dpOffen(p.slice(0, wo + 1), eps);
  return [...links.slice(0, -1), ...dpOffen(p.slice(wo), eps)];
}

/** Douglas-Peucker auf einem geschlossenen Ring: an zwei Stellen geteilt. */
function vereinfachen(p: [number, number][], eps: number): [number, number][] {
  if (p.length < 4) return p;
  const halb = Math.floor(p.length / 2);
  const a = dpOffen(p.slice(0, halb + 1), eps);
  const b = dpOffen([...p.slice(halb), p[0]], eps);
  return [...a.slice(0, -1), ...b.slice(0, -1)];
}

/** Eine Runde Chaikin: aus der Treppe des Rasters wird eine weiche Linie. */
function glaetten(p: [number, number][]): Polygon {
  const aus: Polygon = [];
  for (let i = 0; i < p.length; i++) {
    const [ax, ay] = p[i];
    const [bx, by] = p[(i + 1) % p.length];
    aus.push(+(ax * 0.75 + bx * 0.25).toFixed(1), +(ay * 0.75 + by * 0.25).toFixed(1));
    aus.push(+(ax * 0.25 + bx * 0.75).toFixed(1), +(ay * 0.25 + by * 0.75).toFixed(1));
  }
  return aus;
}

/* ------------------------------------------------------------------ */
/*  Szene                                                              */
/* ------------------------------------------------------------------ */

export async function karteRendern(breite: number, hoehe: number): Promise<Karte> {
  const paket = hautRechnen();
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setSize(breite, hoehe);
  document.body.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const halbeBreite = ((OBEN - UNTEN) * breite) / hoehe / 2;
  const kamera = new THREE.OrthographicCamera(-halbeBreite, halbeBreite, OBEN, UNTEN, 0.1, 100);

  const wurzel = new THREE.Group();
  scene.add(wurzel);
  const skelett = skelettBauen(wurzel);
  neutral(skelett);
  for (const [id, g] of Object.entries(RUHESTELLUNG)) {
    skelett[id as KnochenId]?.rotation.set(g[0] * GRAD, g[1] * GRAD, g[2] * GRAD);
  }

  const kennungsFarben: THREE.BufferAttribute[] = [];
  const lichtFarben: THREE.BufferAttribute[] = [];
  const meshes: THREE.Mesh[] = [];
  for (const t of paket.teile) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(t.position, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(t.normale, 3));
    g.setIndex(new THREE.BufferAttribute(t.index, 1));
    const n = t.muskel.length;
    const kennung = new Float32Array(n * 3);
    const licht = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      // Rot trägt die Nummer (Muskel + 1, Haut 0), Grün markiert die Figur.
      kennung[i * 3] = (t.muskel[i] + 1) / 255;
      kennung[i * 3 + 1] = 1;
      const hell = 1 - 0.45 * Math.min(1, t.fuge[i]);
      licht[i * 3] = hell;
      licht[i * 3 + 1] = hell;
      licht[i * 3 + 2] = hell;
    }
    kennungsFarben.push(new THREE.BufferAttribute(kennung, 3));
    lichtFarben.push(new THREE.BufferAttribute(licht, 3));
    const mesh = new THREE.Mesh(g);
    skelett[t.knochen].add(mesh);
    meshes.push(mesh);
  }

  const lichter = [
    new THREE.HemisphereLight(0xffffff, 0x2a2018, 1.3),
    (() => { const l = new THREE.DirectionalLight(0xffffff, 2.0); l.position.set(4, 12, 11); return l; })(),
    (() => { const l = new THREE.DirectionalLight(0xffffff, 0.8); l.position.set(-8, 6, -9); return l; })(),
  ];

  const ziel = new THREE.WebGLRenderTarget(breite, hoehe, { samples: 0 });
  const pixel = new Uint8Array(breite * hoehe * 4);

  const ansicht = (hinten: boolean): KartenAnsicht => {
    kamera.position.set(0, 0, hinten ? -40 : 40);
    kamera.lookAt(0, 0, 0);
    kamera.position.y = 0;
    kamera.updateProjectionMatrix();

    // 1. Kennung: unbeleuchtet, ohne Farbumrechnung, ohne Kantenglättung.
    for (const l of lichter) scene.remove(l);
    meshes.forEach((m, i) => {
      m.geometry.setAttribute('color', kennungsFarben[i]);
      m.material = new THREE.MeshBasicMaterial({ vertexColors: true });
    });
    renderer.toneMapping = THREE.NoToneMapping;
    renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
    renderer.setRenderTarget(ziel);
    renderer.setClearColor(0x000000, 0);
    renderer.clear();
    renderer.render(scene, kamera);
    renderer.readRenderTargetPixels(ziel, 0, 0, breite, hoehe, pixel);
    renderer.setRenderTarget(null);

    // Zeilen kommen von unten; im Raster steht oben oben. Leer ist -2,
    // nicht -1: -1 ist die Haut (Muskelnummer -1 + 1 = 0 im Rotkanal). Mit -1
    // fielen Kopf, Hände und Schienbeine still aus der Silhouette.
    const LEER = -2;
    const raster = new Int16Array(breite * hoehe).fill(LEER);
    for (let y = 0; y < hoehe; y++) {
      for (let x = 0; x < breite; x++) {
        const o = ((hoehe - 1 - y) * breite + x) * 4;
        if (pixel[o + 1] < 128) continue;
        raster[y * breite + x] = pixel[o] - 1;
      }
    }
    const muskeln: Record<string, Polygon[]> = {};
    paket.ids.forEach((id, k) => {
      const r = ringe(raster, breite, hoehe, k);
      if (r.length) muskeln[id] = [...(muskeln[id] ?? []), ...r];
    });
    // Die ganze Figur als Umriss (alles, was nicht leer ist), für die Haut.
    const figur = Int16Array.from(raster, (v) => (v === LEER ? LEER : 0));
    const haut = ringe(figur, breite, hoehe, 0);

    // 2. Licht: weiß, beleuchtet, mit Fugen.
    for (const l of lichter) scene.add(l);
    meshes.forEach((m, i) => {
      m.geometry.setAttribute('color', lichtFarben[i]);
      m.material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.6 });
    });
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.6;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.setClearColor(0x000000, 0);
    renderer.clear();
    renderer.render(scene, kamera);
    const bild = renderer.domElement.toDataURL('image/webp', 0.9);
    return { bild, muskeln, haut };
  };

  const vorne = ansicht(false);
  const hinten = ansicht(true);
  return {
    format: 1, breite, hoehe,
    ausschnitt: { links: -halbeBreite, rechts: halbeBreite, unten: UNTEN, oben: OBEN },
    ansichten: { vorne, hinten },
  };
}
