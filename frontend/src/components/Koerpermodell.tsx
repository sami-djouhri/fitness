import { useEffect, useRef, useState, useCallback } from 'react';
import * as THREE from 'three';
import { skelettBauen, neutral, type Skelett, type KnochenId } from '../koerper/skelett';
import {
  muskelformenAlle, RUHESTELLUNG, type Form, type Muskelform,
} from '../koerper/muskelformen';
import { hautRechnen, type HautPaket } from '../koerper/haut';
import { bewegungFuer, LAGEN, neigungBei, type Pose } from '../koerper/bewegungen';
import { figurSchluessel, mitFaktoren, proportionieren, type Figurfaktoren } from '../koerper/proportionen';

export type Faerbung = 'muskeln' | 'frische' | 'abdeckung';

interface Props {
  /** Skalenwert 0 bis 1, in der Muskelansicht ein Palettenindex. */
  werte: Record<string, number>;
  faerbung: Faerbung;
  ausgewaehlt?: string | null;
  /** Muskeln, die hervorgehoben werden, ohne angewählt zu sein. */
  hervorgehoben?: string[];
  onMuskelKlick?: (muskelId: string) => void;
  /** Bewegungsmuster aus dem Katalog. Ist es gesetzt, führt die Figur es vor. */
  muster?: string | null;
  hoehe?: number;
  /** Beschriftung unter dem Modell, etwa der Name des Muskels. */
  fusszeile?: string;
  /** Blickwinkel beim Start in Grad: 0 vorne, 180 hinten. */
  startDrehung?: number;
  /** Blick von oben beim Start in Grad (liegende Übungen). */
  startNeigung?: number;
  /**
   * Fester Stand der Bewegung zwischen 0 (Start) und 1 (Ende) statt der
   * laufenden Uhr. Für das Werkzeug, das daraus Übungsbilder rendert.
   */
  phase?: number | null;
  /** Ohne Bedienleiste, nur die Bühne (Übungsbilder). */
  nurBuehne?: boolean;
  /** Ohne Leiste, aber bedienbar wie sonst (die 3D-Figur in der App). */
  ohneLeiste?: boolean;
  /**
   * Einmal, sobald die Figur mit Haut auf einer Fläche größer null steht.
   * Die App wartet darauf, bevor sie die Figur als angezeigt zählt.
   */
  onGezeichnet?: () => void;
  figur?: Figurfaktoren | null;
}

/* ------------------------------------------------------------------ */
/*  Farben                                                             */
/* ------------------------------------------------------------------ */

// Warmes Schwarz wie die übrigen Saganta-Apps: die Haut ein warmer Stein,
// Muskeln ohne Wert eine Spur heller, damit die Gliederung auch ungefärbt
// lesbar bleibt.
// Ruhiger Grundton und unterschiedliche Helligkeit je Muskel. Gold bleibt
// im Auswahlmodus ausschließlich dem aktiven Ziel vorbehalten.
const ATLAS_HAUT = new THREE.Color('#435466');
const ATLAS = ['#acd0ce', '#76b4bb', '#88a7c3', '#b6c8dc'].map(f => new THREE.Color(f));
const HAUT = new THREE.Color('#9a7358');
const MUSKEL_GRUND = new THREE.Color('#a47b5f');
/** Helligkeit der Fuge zwischen zwei Muskeln. */
const FUGE = 0.55;

const AUSWAHL = new THREE.Color('#FFE066');
const HERVOR = new THREE.Color('#FFB000');
const WEISS = new THREE.Color('#ffffff');

/** Frische: rot heißt frisch belastet, grün heißt erholt und bereit. */
const SKALA_FRISCHE = [
  { wert: 0.0, farbe: new THREE.Color('#e0523a') },
  { wert: 0.35, farbe: new THREE.Color('#ff7a00') },
  { wert: 0.6, farbe: new THREE.Color('#ffb000') },
  { wert: 0.8, farbe: new THREE.Color('#b9d97a') },
  { wert: 1.0, farbe: new THREE.Color('#8fe3a0') },
];

const SKALA_ABDECKUNG = [
  { wert: 0.0, farbe: new THREE.Color('#5a6878') },
  { wert: 0.12, farbe: new THREE.Color('#8a6a4c') },
  { wert: 0.35, farbe: new THREE.Color('#c77a22') },
  { wert: 0.65, farbe: new THREE.Color('#f2a011') },
  { wert: 1.0, farbe: new THREE.Color('#ffe066') },
];

function ausSkala(skala: typeof SKALA_FRISCHE, wert: number): THREE.Color {
  const w = Math.max(0, Math.min(1, wert));
  for (let i = 1; i < skala.length; i++) {
    if (w <= skala[i].wert) {
      const a = skala[i - 1];
      const b = skala[i];
      const t = (w - a.wert) / (b.wert - a.wert || 1);
      return a.farbe.clone().lerp(b.farbe, t);
    }
  }
  return skala[skala.length - 1].farbe.clone();
}

/* ------------------------------------------------------------------ */
/*  Geometrie                                                          */
/* ------------------------------------------------------------------ */

/**
 * Grundform für die Schatten tiefer Muskeln (Transversus, Soleus, ...), die
 * im Relief von außen nie sichtbar werden. Sie erscheinen nur, wenn genau so
 * ein Muskel gewählt oder hervorgehoben ist, durchscheinend über der Haut.
 */
function geometrieFuer(form: Form): THREE.BufferGeometry {
  const g = new THREE.SphereGeometry(1, 20, 14);
  const pos = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    if (form === 'spindel') {
      const f = 1 - 0.22 * y * y;
      pos.setXYZ(i, x * f, y, z * f);
    } else if (form === 'platte') {
      pos.setXYZ(i, x, y, z * 0.55);
    } else if (form === 'keil') {
      const f = 0.42 + 0.58 * (1 - (y + 1) / 2);
      pos.setXYZ(i, x * f, y, z * f);
    }
  }
  g.computeVertexNormals();
  return g;
}

/** Unter so vielen sichtbaren Hautpunkten gilt ein Muskel als tief. */
const TIEF_SCHWELLE = 30;

/** Weicher Schatten unter den Füßen, als Verlauf auf eine Scheibe gemalt. */
function bodenschatten(): THREE.Mesh {
  const leinwand = document.createElement('canvas');
  leinwand.width = 128;
  leinwand.height = 128;
  const k = leinwand.getContext('2d');
  if (k) {
    const v = k.createRadialGradient(64, 64, 4, 64, 64, 64);
    v.addColorStop(0, 'rgba(0,0,0,0.55)');
    v.addColorStop(0.55, 'rgba(0,0,0,0.22)');
    v.addColorStop(1, 'rgba(0,0,0,0)');
    k.fillStyle = v;
    k.fillRect(0, 0, 128, 128);
  }
  const textur = new THREE.CanvasTexture(leinwand);
  const mesh = new THREE.Mesh(
    new THREE.PlaneGeometry(5.2, 3.4),
    new THREE.MeshBasicMaterial({ map: textur, transparent: true, depthWrite: false }),
  );
  mesh.rotation.x = -Math.PI / 2;
  return mesh;
}

const GRAD = Math.PI / 180;

/* ------------------------------------------------------------------ */
/*  Kameraabstand                                                      */
/* ------------------------------------------------------------------ */

const FOV = 32;
const FIGUR_MITTE_Y = -0.55;
const FIGUR_HOEHE = 17.0;
const LUFT = 1.06;
const STANDARDABSTAND = Math.round(
  (FIGUR_HOEHE * LUFT) / (2 * Math.tan((FOV / 2) * GRAD)),
);

function ruhestellung(skelett: Skelett): void {
  for (const [id, grad] of Object.entries(RUHESTELLUNG)) {
    const knochen = skelett[id as KnochenId];
    if (knochen) {
      knochen.rotation.set(grad[0] * GRAD, grad[1] * GRAD, grad[2] * GRAD);
    }
  }
}

function poseAnwenden(skelett: Skelett, a: Pose, b: Pose, t: number): void {
  const ids = new Set([...Object.keys(a), ...Object.keys(b)]) as Set<KnochenId>;
  for (const id of ids) {
    const von = a[id] ?? [0, 0, 0];
    const nach = b[id] ?? [0, 0, 0];
    const knochen = skelett[id];
    if (!knochen) continue;
    knochen.rotation.set(
      (von[0] + (nach[0] - von[0]) * t) * GRAD,
      (von[1] + (nach[1] - von[1]) * t) * GRAD,
      (von[2] + (nach[2] - von[2]) * t) * GRAD,
    );
  }
}

/* ------------------------------------------------------------------ */
/*  Haut, einmal je Seitenaufruf                                       */
/* ------------------------------------------------------------------ */

let hautVersprechen: Promise<HautPaket> | null = null;

/**
 * Das Relief kostet auf dem Pi kalt rund zwei Sekunden. Im Hauptfaden
 * stand die Seite so lange still. Gerechnet wird es deshalb einmal je
 * Seitenaufruf in einem Worker; jedes weitere Modell auf der Seite
 * bekommt dasselbe Ergebnis. Ohne Worker (sehr alte Browser) eben im
 * Hauptfaden.
 */
function hautLaden(): Promise<HautPaket> {
  if (hautVersprechen) return hautVersprechen;
  hautVersprechen = new Promise<HautPaket>((fertig) => {
    try {
      const w = new Worker(new URL('../koerper/haut.worker.ts', import.meta.url), { type: 'module' });
      w.onmessage = (ev: MessageEvent<HautPaket>) => { fertig(ev.data); w.terminate(); };
      w.onerror = () => { fertig(hautRechnen()); w.terminate(); };
      w.postMessage(null);
    } catch {
      fertig(hautRechnen());
    }
  });
  return hautVersprechen;
}

/* ------------------------------------------------------------------ */
/*  Komponente                                                         */
/* ------------------------------------------------------------------ */

interface Hautteil {
  mesh: THREE.Mesh;
  farben: THREE.BufferAttribute;
  muskel: (string | null)[];
  fuge: Float32Array;
  nachbarn: Int32Array;
  /** Arbeitsfeld für die rohen Farben vor dem Weichzeichnen. */
  roh: Float32Array;
}

interface Kamera {
  drehungY: number;
  drehungX: number;
  abstand: number;
  x: number;
  y: number;
}

/** Liegt die Figur, schaut die Kamera tiefer und tritt zurück. */
const LIEGEND = new Set(['liegend_rueck', 'liegend_bauch', 'stuetz']);
const BLICK_LIEGEND_Y = -7.2;

const ANSICHTEN: { name: string; drehungY: number }[] = [
  { name: 'Vorne', drehungY: 0 },
  { name: 'Seite', drehungY: Math.PI / 2 },
  { name: 'Hinten', drehungY: Math.PI },
];

/** Kürzester Weg zwischen zwei Winkeln, damit "Vorne" nicht dreimal kreiselt. */
function winkelZiel(von: number, nach: number): number {
  const d = ((nach - von) % (2 * Math.PI) + 3 * Math.PI) % (2 * Math.PI) - Math.PI;
  return von + d;
}

let formenZwischenspeicher: Muskelform[] | null = null;

function blickAuf(id: string, jetzt: number): number | null {
  formenZwischenspeicher ??= muskelformenAlle() as Muskelform[];
  let beste: number | null = null;
  let abstand = Infinity;
  for (const m of formenZwischenspeicher) {
    if (m.id !== id) continue;
    const [x, , z] = m.pos;
    if (Math.hypot(x, z) < 0.05) continue;
    const a = Math.atan2(x, z);
    const d = Math.abs(winkelZiel(jetzt, a) - jetzt);
    if (d < abstand) {
      abstand = d;
      beste = a;
    }
  }
  return beste;
}

/**
 * Die Haut wird einmal je Aufbau zusammengesetzt. Ändert sich die Form
 * (neue Maße), baut der Schlüssel das Modell neu auf; bei gleichen Maßen
 * bleibt alles stehen, auch wenn die App dieselben Werte erneut schickt.
 */
export default function Koerpermodell(props: Props) {
  return <KoerpermodellBuehne key={figurSchluessel(props.figur)} {...props} />;
}

function KoerpermodellBuehne({
  werte, faerbung, ausgewaehlt, hervorgehoben, onMuskelKlick,
  muster, hoehe = 420, fusszeile, startDrehung = 0, startNeigung = 3, phase = null,
  nurBuehne = false, ohneLeiste = false, onGezeichnet, figur,
}: Props) {
  const behaelterRef = useRef<HTMLDivElement>(null);
  const [ueberfahren, setUeberfahren] = useState<string | null>(null);
  const [fehler, setFehler] = useState<string | null>(null);
  // Zählt hoch, sobald die Haut aus dem Worker da ist: löst das Einfärben aus.
  const [hautStand, setHautStand] = useState(0);

  // Alles, was zwischen den Renderdurchläufen bestehen bleibt. In einem Ref,
  // damit ein Neuzeichnen von React die Szene nicht neu aufbaut.
  const szene = useRef<{
    kamera: THREE.PerspectiveCamera;
    haut: Hautteil[];
    schatten: Map<string, THREE.Mesh[]>;
    aufraeumen: () => void;
  } | null>(null);

  // Ziel und Ist der Kamera: gezogen wird am Ziel, die Kamera folgt weich.
  const ziel = useRef<Kamera>({
    drehungY: startDrehung * GRAD, drehungX: startNeigung * GRAD, x: 0, y: 0, abstand: STANDARDABSTAND,
  });
  const ist = useRef<Kamera>({ ...ziel.current });
  const gezeichnetRef = useRef(onGezeichnet);
  useEffect(() => { gezeichnetRef.current = onGezeichnet; }, [onGezeichnet]);
  // Ein neuer Startblick (anderes Übungsbild auf derselben Bühne) gilt sofort.
  const ersterBlick = useRef(true);
  useEffect(() => {
    if (ersterBlick.current) { ersterBlick.current = false; return; }
    ziel.current = { drehungY: startDrehung * GRAD, drehungX: startNeigung * GRAD, x: 0, y: 0, abstand: STANDARDABSTAND };
    ist.current = { ...ziel.current };
  }, [startDrehung, startNeigung]);
  const zeiger = useRef({
    unten: false, letzteX: 0, letzteY: 0, bewegt: 0, startAbstand: 0, mitteX: 0, mitteY: 0,
    schwungY: 0, schwungX: 0,
  });

  /* --- Aufbau, einmalig --- */
  useEffect(() => {
    const behaelter = behaelterRef.current;
    if (!behaelter) return;

    let renderer: THREE.WebGLRenderer;
    try {
      // Die Bühne allein (Übungsbilder) muss ihr Bild nach dem Zeichnen noch
      // abgeben können; sonst ist der Puffer dann schon leer.
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: nurBuehne });
    } catch {
      // Ohne WebGL keine leere Fläche, sondern eine Ansage. Ein schwarzes
      // Rechteck sieht wie ein Ladefehler aus, und man sucht ihn im Netz.
      setFehler('Dieses Gerät zeigt kein 3D. Die Muskelauswahl geht über die Liste darunter.');
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    // Größe aus dem Behälter, nicht aus der Prop beim Aufbau: im WebView
    // der App ist die Seite beim Laden oft noch 0 hoch, und eine hier
    // festgehaltene 0 ließ die Fläche für immer leer (Fitness 0.11.0).
    const flaeche = () => ({ b: behaelter.clientWidth, h: behaelter.clientHeight || hoehe });
    renderer.setSize(flaeche().b, flaeche().h);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;
    behaelter.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const kamera = new THREE.PerspectiveCamera(
      FOV, (flaeche().b || 1) / (flaeche().h || 1), 0.5, 200);

    // Licht wie in einem Studio: warmes Hauptlicht schräg von vorn, ein
    // bernsteinfarbenes Kantenlicht von hinten links, das die Silhouette
    // vom dunklen Grund löst, und ein kühles Gegenlicht für die Tiefe.
    scene.add(new THREE.HemisphereLight(0xfff1dc, 0x1a140e, 1.1));
    const licht = new THREE.DirectionalLight(0xfff4e6, 2.2);
    licht.position.set(6, 12, 11);
    scene.add(licht);
    const kante = new THREE.DirectionalLight(0xffb35c, 1.6);
    kante.position.set(-8, 6, -9);
    scene.add(kante);
    const gegenlicht = new THREE.DirectionalLight(0x9db8ff, 0.7);
    gegenlicht.position.set(9, 2, -7);
    scene.add(gegenlicht);

    const wurzel = new THREE.Group();
    // Die Figur so verschieben, dass ihre Mitte im Ursprung liegt: sonst
    // dreht sie sich um die Füße statt um sich selbst.
    const traeger = new THREE.Group();
    traeger.add(wurzel);
    wurzel.position.y = -9.2;
    scene.add(traeger);

    const boden = bodenschatten();
    boden.position.y = -9.2 + 0.13;
    scene.add(boden);

    const skelett = skelettBauen(wurzel);
    const alleMuskeln = muskelformenAlle() as Muskelform[];

    // Haut je Körperteil, mit eingeformten Muskeln und Farbe je Punkt. Sie
    // kommt aus dem Worker; bis dahin ist die Bühne leer und blendet dann ein.
    const haut: Hautteil[] = [];
    const sichtbar = new Map<string, number>();
    let abgebaut = false;
    hautLaden().then((paket) => {
      if (abgebaut) return;
      for (const t of paket.teile) {
        const geometrie = new THREE.BufferGeometry();
        // Kopien, weil das Paket für ein zweites Modell auf der Seite bleibt.
        const punkte = t.position.slice();
        if (mitFaktoren(figur)) proportionieren(punkte, t.knochen, figur);
        geometrie.setAttribute('position', new THREE.BufferAttribute(punkte, 3));
        geometrie.setAttribute('normal', new THREE.BufferAttribute(t.normale.slice(), 3));
        geometrie.setIndex(new THREE.BufferAttribute(t.index, 1));
        const farben = new THREE.BufferAttribute(new Float32Array(t.position.length), 3);
        geometrie.setAttribute('color', farben);
        const mesh = new THREE.Mesh(geometrie, new THREE.MeshStandardMaterial({
          vertexColors: true, roughness: 0.58, metalness: 0.0,
        }));
        skelett[t.knochen].add(mesh);
        const muskel = Array.from(t.muskel, (n) => (n >= 0 ? paket.ids[n] : null));
        haut.push({
          mesh, farben, muskel, fuge: t.fuge, nachbarn: t.nachbarn,
          roh: new Float32Array(t.position.length),
        });
        for (const id of muskel) {
          if (id) sichtbar.set(id, (sichtbar.get(id) ?? 0) + 1);
        }
      }
      for (const m of alleMuskeln) {
        if ((sichtbar.get(m.id) ?? 0) >= TIEF_SCHWELLE) continue;
        const knochen = skelett[m.knochen as KnochenId];
        if (!knochen) continue;
        const mesh = new THREE.Mesh(geometrien[m.form], schattenMaterial);
        mesh.position.set(...m.pos);
        mesh.scale.set(...m.groesse);
        if (m.drehung) {
          mesh.rotation.set(m.drehung[0] * GRAD, m.drehung[1] * GRAD, m.drehung[2] * GRAD);
        }
        mesh.renderOrder = 10;
        mesh.visible = false;
        knochen.add(mesh);
        const liste = schatten.get(m.id) ?? [];
        liste.push(mesh);
        schatten.set(m.id, liste);
      }
      setHautStand((n) => n + 1);
      behaelter.dataset.bereit = '1';
    });

    // Schatten der tiefen Muskeln, unsichtbar bis zur Auswahl; angelegt,
    // sobald die Haut da ist und man weiß, welche Muskeln sie verdeckt.
    const geometrien: Record<Form, THREE.BufferGeometry> = {
      spindel: geometrieFuer('spindel'),
      platte: geometrieFuer('platte'),
      keil: geometrieFuer('keil'),
      rund: geometrieFuer('rund'),
    };
    const schattenMaterial = new THREE.MeshBasicMaterial({
      color: AUSWAHL, transparent: true, opacity: 0.5, depthTest: false,
    });
    const schatten = new Map<string, THREE.Mesh[]>();

    // Beim Beugen der Knie hob die Figur die Füße vom Boden und schwebte
    // über ihrem Schatten. Im Stehen wird sie deshalb nach jeder Pose so weit
    // abgesenkt, dass der tiefere Fuß wieder aufsteht.
    // Liegend und im Stütz lag sie außermittig, halb aus dem Bild: die
    // Drehung um die x-Achse schwenkt sie um einen Punkt am Kopfende. Sie
    // wird dann mittig über den Schatten gelegt und auf den Boden gesenkt.
    const punkt = new THREE.Vector3();
    const MESSPUNKTE: KnochenId[] = ['kopf', 'brustkorb', 'becken', 'hand_l', 'hand_r', 'fuss_l', 'fuss_r'];
    const ausrichten = (lage: string) => {
      traeger.position.set(0, 0, 0);
      if (lage !== 'stehend' && lage !== 'liegend_rueck' && lage !== 'liegend_bauch' && lage !== 'stuetz') return;
      traeger.updateMatrixWorld(true);
      if (lage === 'stehend') {
        let tiefste = Infinity;
        for (const id of ['fuss_l', 'fuss_r'] as KnochenId[]) {
          skelett[id].getWorldPosition(punkt);
          tiefste = Math.min(tiefste, punkt.y);
        }
        // In der Neutralstellung liegt das Sprunggelenk 0,7 über der Wurzel.
        wurzel.position.y += (-9.2 + 0.7) - tiefste;
        return;
      }
      const min = new THREE.Vector3(Infinity, Infinity, Infinity);
      const max = new THREE.Vector3(-Infinity, -Infinity, -Infinity);
      for (const id of MESSPUNKTE) {
        skelett[id].getWorldPosition(punkt);
        min.min(punkt);
        max.max(punkt);
      }
      // Halbe Körpertiefe unter der Knochenlinie liegt der Boden.
      traeger.position.set(-(min.x + max.x) / 2, (-9.2 + 0.6) - min.y, -(min.z + max.z) / 2);
    };

    // Blickpunkt und Abstandsfaktor folgen der Lage weich, damit eine liegende
    // Figur nicht aus dem Bild ragt und eine stehende nicht verloren wirkt.
    let blickY = FIGUR_MITTE_Y;
    let faktor = 1;

    let laeuft = true;
    let rahmen = 0;
    const uhrStart = performance.now();

    let gemeldet = false;
    const zeichnen = () => {
      if (!laeuft) return;
      rahmen = requestAnimationFrame(zeichnen);
      if (document.hidden) return;
      const z = ziel.current;
      const k = ist.current;
      const p = zeiger.current;

      // Schwung nach dem Loslassen, langsam auslaufend.
      if (!p.unten && (Math.abs(p.schwungY) > 1e-4 || Math.abs(p.schwungX) > 1e-4)) {
        z.drehungY += p.schwungY;
        z.drehungX += p.schwungX;
        p.schwungY *= 0.92;
        p.schwungX *= 0.92;
      }
      z.drehungX = Math.max(-1.1, Math.min(1.1, z.drehungX));
      k.drehungY += (z.drehungY - k.drehungY) * 0.2;
      k.drehungX += (z.drehungX - k.drehungX) * 0.2;
      k.x += (z.x - k.x) * 0.2;
      k.y += (z.y - k.y) * 0.2;
      k.abstand += (z.abstand - k.abstand) * 0.2;

      // Bewegung, falls ein Muster gesetzt ist.
      const bew = bewegungFuer(musterRef.current);
      // Mit eigener Kippung entscheidet der Winkel: Handstand und Wand-Liegestütz
      // stehen fast senkrecht und brauchen den Rahmen einer stehenden Figur.
      const liegt = !!bew && (bew.neigung
        ? Math.abs(Math.sin(((bew.neigung[0] + bew.neigung[1]) / 2) * GRAD)) > 0.6
        : LIEGEND.has(bew.lage ?? 'stehend'));
      // Quer im Bild braucht die Figur die Breite statt der Höhe: im
      // Hochformat also mehr Abstand, um 1 / Seitenverhältnis.
      const zielFaktor = liegt ? Math.max(1, 1 / kamera.aspect) * 0.92 : 1;
      const zielBlick = liegt ? BLICK_LIEGEND_Y : FIGUR_MITTE_Y;
      const fest = phaseRef.current !== null;
      blickY = fest ? zielBlick : blickY + (zielBlick - blickY) * 0.12;
      faktor = fest ? zielFaktor : faktor + (zielFaktor - faktor) * 0.12;
      const d = k.abstand * faktor;

      // Seitlicher Ausschnitt folgt der Blickrichtung beim Drehen.
      const x = k.x * Math.cos(k.drehungY);
      const tiefe = -k.x * Math.sin(k.drehungY);
      kamera.position.set(
        x + d * Math.cos(k.drehungX) * Math.sin(k.drehungY),
        blickY + k.y + d * Math.sin(k.drehungX),
        tiefe + d * Math.cos(k.drehungX) * Math.cos(k.drehungY),
      );
      // Auf die Mitte der Figur schauen, nicht auf den Ursprung: sonst sitzt
      // sie außermittig im Rahmen und wird an einem Ende abgeschnitten.
      kamera.lookAt(x, blickY + k.y, tiefe);

      if (bew) {
        const t = ((performance.now() - uhrStart) % (bew.dauer * 2)) / bew.dauer;
        const fest = phaseRef.current;
        const fortschritt = fest ?? (t <= 1 ? t : 2 - t);
        // Weich ein- und ausschwingen, damit es nicht mechanisch wirkt.
        const weich = fortschritt * fortschritt * (3 - 2 * fortschritt);
        neutral(skelett);
        poseAnwenden(skelett, bew.start, bew.ende, weich);
        traeger.rotation.x = neigungBei(bew, weich) * GRAD;
        wurzel.position.y = -9.2 + LAGEN[bew.lage ?? 'stehend'].hoehe;
        ausrichten(bew.lage ?? 'stehend');
      } else {
        neutral(skelett);
        ruhestellung(skelett);
        traeger.rotation.x = 0;
        traeger.position.set(0, 0, 0);
        wurzel.position.y = -9.2;
      }

      renderer.render(scene, kamera);
      const c = renderer.domElement;
      if (!gemeldet && haut.length && c.width && c.height) {
        gemeldet = true;
        gezeichnetRef.current?.();
      }
    };
    zeichnen();

    const beiGroesse = () => {
      const { b, h } = flaeche();
      if (!b || !h) return;
      renderer.setSize(b, h);
      kamera.aspect = b / h;
      kamera.updateProjectionMatrix();
    };
    // Der Behälter, nicht das Fenster: er wächst auch, wenn nur die Prop
    // hoehe sich ändert oder die Seite erst nach dem Laden Platz bekommt.
    const beobachter = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(beiGroesse);
    beobachter?.observe(behaelter);
    window.addEventListener('resize', beiGroesse);

    szene.current = {
      kamera, haut, schatten,
      aufraeumen: () => {
        laeuft = false;
        abgebaut = true;
        cancelAnimationFrame(rahmen);
        window.removeEventListener('resize', beiGroesse);
        beobachter?.disconnect();
        for (const g of Object.values(geometrien)) g.dispose();
        for (const h of haut) {
          h.mesh.geometry.dispose();
          (h.mesh.material as THREE.Material).dispose();
        }
        schattenMaterial.dispose();
        boden.geometry.dispose();
        (boden.material as THREE.MeshBasicMaterial).map?.dispose();
        (boden.material as THREE.Material).dispose();
        renderer.dispose();
        if (renderer.domElement.parentNode === behaelter) {
          behaelter.removeChild(renderer.domElement);
        }
      },
    };

    return () => {
      szene.current?.aufraeumen();
      szene.current = null;
    };
    // Nur beim ersten Aufbau; Größenänderungen fängt der ResizeObserver.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Das aktuelle Muster in einem Ref, damit die Zeichenschleife es liest,
  // ohne dass die Szene bei jeder Änderung neu entsteht.
  const musterRef = useRef<string | null | undefined>(muster);
  useEffect(() => { musterRef.current = muster; }, [muster]);
  const phaseRef = useRef<number | null>(phase);
  useEffect(() => { phaseRef.current = phase; }, [phase]);

  /* --- Einfärben --- */
  useEffect(() => {
    const s = szene.current;
    if (!s) return;
    const skala = faerbung === 'frische' ? SKALA_FRISCHE : SKALA_ABDECKUNG;
    const hervor = new Set(hervorgehoben ?? []);

    // Je Muskel einmal rechnen, nicht je Hautpunkt.
    const jeMuskel = new Map<string, THREE.Color>();
    const farbeFuer = (id: string): THREE.Color => {
      let f = jeMuskel.get(id);
      if (f) return f;
      const wert = werte[id];
      if (faerbung === 'muskeln') {
        const index = Number.isFinite(wert) ? Math.abs(Math.trunc(wert)) % ATLAS.length : 0;
        f = ATLAS[index].clone();
        if (ausgewaehlt === id || hervor.has(id)) f.copy(AUSWAHL);
        else if (ausgewaehlt || hervor.size) f.multiplyScalar(0.52);
      } else {
        f = wert == null ? MUSKEL_GRUND.clone() : ausSkala(skala, wert);
        if (ausgewaehlt === id) f.lerp(AUSWAHL, 0.6);
        else if (hervor.has(id)) f.lerp(HERVOR, 0.4);
        else if (ueberfahren === id) f.lerp(WEISS, 0.2);
      }
      jeMuskel.set(id, f);
      return f;
    };

    for (const h of s.haut) {
      const roh = h.roh;
      for (let i = 0; i < h.muskel.length; i++) {
        const id = h.muskel[i];
        const f = id ? farbeFuer(id) : faerbung === 'muskeln' ? ATLAS_HAUT : HAUT;
        roh[i * 3] = f.r;
        roh[i * 3 + 1] = f.g;
        roh[i * 3 + 2] = f.b;
      }
      // Einmal über die vier Nachbarn mitteln: die Grenze zweier Muskeln
      // folgt sonst den Treppenstufen des Gitters.
      const a = h.farben.array as Float32Array;
      const nb = h.nachbarn;
      for (let i = 0; i < h.muskel.length; i++) {
        let r = roh[i * 3] * 2;
        let g = roh[i * 3 + 1] * 2;
        let b = roh[i * 3 + 2] * 2;
        let zahl = 2;
        for (let q = 0; q < 4; q++) {
          const x = nb[i * 4 + q];
          if (x < 0) continue;
          r += roh[x * 3];
          g += roh[x * 3 + 1];
          b += roh[x * 3 + 2];
          zahl++;
        }
        const dunkel = (faerbung === 'muskeln'
          ? 1 - 0.88 * Math.min(1, h.fuge[i] * 1.65)
          : 1 - (1 - FUGE) * Math.min(1, h.fuge[i])) / zahl;
        a[i * 3] = r * dunkel;
        a[i * 3 + 1] = g * dunkel;
        a[i * 3 + 2] = b * dunkel;
      }
      h.farben.needsUpdate = true;
    }

    for (const [id, meshes] of s.schatten) {
      const zeigen = ausgewaehlt === id || hervor.has(id) || ueberfahren === id;
      for (const m of meshes) m.visible = zeigen;
    }
  }, [werte, faerbung, ausgewaehlt, hervorgehoben, ueberfahren, hautStand]);

  /* --- Steuerung --- */
  const treffer = useCallback((ev: React.PointerEvent): string | null => {
    const s = szene.current;
    if (!s) return null;
    const rechteck = (ev.currentTarget as HTMLElement).getBoundingClientRect();
    const punkt = new THREE.Vector2(
      ((ev.clientX - rechteck.left) / rechteck.width) * 2 - 1,
      -((ev.clientY - rechteck.top) / rechteck.height) * 2 + 1,
    );
    const strahl = new THREE.Raycaster();
    strahl.setFromCamera(punkt, s.kamera);
    const schnitt = strahl.intersectObjects(s.haut.map((h) => h.mesh), false)[0];
    if (!schnitt || !schnitt.face) return null;
    const teil = s.haut.find((h) => h.mesh === schnitt.object);
    if (!teil) return null;
    // Der Muskel der nächstgelegenen Ecke des getroffenen Dreiecks.
    const { a, b, c } = schnitt.face;
    const punktLokal = teil.mesh.worldToLocal(schnitt.point.clone());
    const distanz = (i: number) => new THREE.Vector3()
      .fromBufferAttribute(teil.mesh.geometry.attributes.position, i).distanceToSquared(punktLokal);
    // An der Hautkante kann die nächste Ecke bereits außerhalb liegen.
    for (const i of [a, b, c].sort((i, j) => distanz(i) - distanz(j))) {
      if (teil.muskel[i]) return teil.muskel[i];
    }
    return null;
  }, []);

  const beiZeigerRunter = (ev: React.PointerEvent) => {
    const p = zeiger.current;
    if (!ev.isPrimary) {
      p.unten = false;
      p.bewegt = Infinity;
      p.schwungX = p.schwungY = 0;
      return;
    }
    p.unten = true;
    p.letzteX = ev.clientX;
    p.letzteY = ev.clientY;
    p.bewegt = 0;
    p.schwungY = 0;
    p.schwungX = 0;
    (ev.currentTarget as HTMLElement).setPointerCapture(ev.pointerId);
  };

  const beiZeigerBewegung = (ev: React.PointerEvent) => {
    const p = zeiger.current;
    if (p.unten) {
      const dx = ev.clientX - p.letzteX;
      const dy = ev.clientY - p.letzteY;
      p.bewegt += Math.abs(dx) + Math.abs(dy);
      p.schwungY = -dx * 0.008;
      p.schwungX = dy * 0.006;
      ziel.current.drehungY += p.schwungY;
      ziel.current.drehungX += p.schwungX;
      p.letzteX = ev.clientX;
      p.letzteY = ev.clientY;
      return;
    }
    // Nur auf Zeigergeräten überfahren: auf dem Touchscreen gibt es kein
    // Schweben, und ein hängengebliebener Hover-Zustand verwirrt.
    if (ev.pointerType === 'mouse') {
      const id = treffer(ev);
      if (id !== ueberfahren) setUeberfahren(id);
    }
  };

  const letzterTipp = useRef<string | null>(null);
  const beiZeigerHoch = (ev: React.PointerEvent) => {
    const p = zeiger.current;
    if (!p.unten || !ev.isPrimary) return;
    p.unten = false;
    // Unter zehn Pixel Bewegung war es ein Antippen, kein Drehen.
    if (p.bewegt < 10) {
      p.schwungY = 0;
      p.schwungX = 0;
      const id = treffer(ev);
      if (id && onMuskelKlick) {
        letzterTipp.current = id;
        onMuskelKlick(id);
      }
    }
  };

  // Den Punkt zwischen den Fingern beim Skalieren festhalten. Gleicher
  // Fingerabstand verschiebt nur den Ausschnitt, etwa vom Knie zur Wade.
  const zoom = (faktor: number, x = 0, y = 0, dx = 0, dy = 0) => {
    const z = ziel.current;
    const hoehe = behaelterRef.current?.clientHeight;
    if (!hoehe) return;
    const neu = Math.max(6, Math.min(STANDARDABSTAND, z.abstand * faktor));
    const skala = 2 * Math.tan(FOV * GRAD / 2) / hoehe;
    const rand = 1 - neu / STANDARDABSTAND;
    const begrenze = (v: number, max: number) => THREE.MathUtils.clamp(v, -max * rand, max * rand);
    z.x = begrenze(z.x + (x * (z.abstand - neu) - dx * z.abstand) * skala, 5);
    z.y = begrenze(z.y - (y * (z.abstand - neu) - dy * z.abstand) * skala, 9);
    z.abstand = neu;
  };

  const beiRad = (ev: React.WheelEvent) => {
    const r = ev.currentTarget.getBoundingClientRect();
    zoom(Math.exp(ev.deltaY * 0.002), ev.clientX - r.left - r.width / 2, ev.clientY - r.top - r.height / 2);
  };

  const beiBeruehrung = (ev: React.TouchEvent) => {
    const p = zeiger.current;
    if (ev.touches.length !== 2) { p.startAbstand = 0; return; }
    p.unten = false;
    p.schwungX = p.schwungY = 0;
    const [a, b] = [ev.touches[0], ev.touches[1]];
    const abstand = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY);
    const r = ev.currentTarget.getBoundingClientRect();
    const x = (a.clientX + b.clientX - r.width) / 2 - r.left;
    const y = (a.clientY + b.clientY - r.height) / 2 - r.top;
    if (ev.type === 'touchmove' && p.startAbstand && abstand) {
      zoom(p.startAbstand / abstand, x, y, x - p.mitteX, y - p.mitteY);
    }
    p.mitteX = x;
    p.mitteY = y;
    p.startAbstand = abstand;
  };

  const ansicht = (drehungY: number) => {
    const z = ziel.current;
    zeiger.current.schwungY = 0;
    zeiger.current.schwungX = 0;
    z.drehungY = winkelZiel(z.drehungY, drehungY);
    z.drehungX = 0.05;
    z.x = z.y = 0;
    z.abstand = STANDARDABSTAND;
  };

  useEffect(() => {
    const id = ausgewaehlt ?? (ohneLeiste ? hervorgehoben?.[0] : null);
    const getippt = letzterTipp.current;
    letzterTipp.current = null;
    if (!id || nurBuehne) return;
    const z = ziel.current;
    // Ein Tipp bleibt im Ausschnitt. Bei Wechsel per Liste kann das Ziel
    // auf der anderen Körperseite oder weit außerhalb des Bildes liegen.
    if (z.abstand < STANDARDABSTAND && ausgewaehlt === getippt && getippt) return;
    const blick = blickAuf(id, z.drehungY);
    ansicht(blick ?? z.drehungY);
  }, [ausgewaehlt, nurBuehne, ohneLeiste, ohneLeiste ? hervorgehoben?.[0] : null]);

  if (fehler) {
    return <div className="modell-fehler">{fehler}</div>;
  }

  return (
    <div className="koerpermodell">
      <div
        ref={behaelterRef}
        className="koerpermodell-buehne"
        style={{ height: hoehe, touchAction: 'none' }}
        onPointerDown={beiZeigerRunter}
        onPointerMove={beiZeigerBewegung}
        onPointerUp={beiZeigerHoch}
        onPointerCancel={() => { zeiger.current.unten = false; zeiger.current.startAbstand = 0; }}
        onPointerLeave={() => { zeiger.current.unten = false; setUeberfahren(null); }}
        onWheel={beiRad}
        onTouchStart={beiBeruehrung}
        onTouchMove={beiBeruehrung}
        onTouchEnd={() => { zeiger.current.startAbstand = 0; }}
      />
      {ohneLeiste && !nurBuehne && <div className="figur-werkzeuge" role="group" aria-label="Kamera">
        <button aria-label="Vergrößern" onClick={() => zoom(0.67)}>+</button>
        <button aria-label="Verkleinern" onClick={() => zoom(1.5)}>−</button>
        <button aria-label="Ganze Figur von vorne" onClick={() => ansicht(0)}>Vorn</button>
        <button aria-label="Ganze Figur von hinten" onClick={() => ansicht(Math.PI)}>Hinten</button>
      </div>}
      {!nurBuehne && !ohneLeiste && <div className="koerpermodell-hilfe">
        <span>Ziehen dreht, zwei Finger zoomen</span>
        <div className="modell-ansichten" role="group" aria-label="Ansicht">
          {ANSICHTEN.map((a) => (
            <button key={a.name} type="button" className="modell-knopf" onClick={() => ansicht(a.drehungY)}>
              {a.name}
            </button>
          ))}
        </div>
      </div>}
      {fusszeile && <div className="koerpermodell-fuss">{fusszeile}</div>}
    </div>
  );
}
