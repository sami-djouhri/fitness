
import type { KnochenId } from './skelett';

export type Pose = Partial<Record<KnochenId, [number, number, number]>>;

export interface Bewegung {
  /** Ausgangsstellung, meist die gestreckte Position. */
  start: Pose;
  /** Endstellung, meist die gebeugte. */
  ende: Pose;
  /** Millisekunden fuer einen Weg. Hin und zurueck ist das Doppelte. */
  dauer: number;
  /** Wie die Figur dabei steht. Verschiebt die ganze Wurzel. */
  lage?: 'stehend' | 'liegend_rueck' | 'liegend_bauch' | 'haengend' | 'sitzend' | 'stuetz';
  neigung?: [number, number];
  /** Kurzbeschreibung, steht unter der Vorfuehrung. */
  hinweis: string;
}

const NEUTRAL_ARME: Pose = {
  oberarm_l: [0, 0, 8],
  oberarm_r: [0, 0, -8],
};

export const BEWEGUNGEN: Record<string, Bewegung> = {
  // ------------------------------------------------------------- Druecken
  druecken_horizontal: {
    lage: 'liegend_rueck',
    dauer: 1100,
    hinweis: 'Absenken bis die Brust gedehnt ist, dann wegdrücken.',
    // Oben: Arme gestreckt zur Decke. Unten: Oberarme seitlich, Unterarme
    // senkrecht über dem Ellenbogen.
    start: {
      oberarm_l: [-86, 0, 10], oberarm_r: [-86, 0, -10],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
    },
    ende: {
      oberarm_l: [0, 0, 66], oberarm_r: [0, 0, -66],
      unterarm_l: [-90, 0, 0], unterarm_r: [-90, 0, 0],
      brustkorb: [4, 0, 0],
    },
  },
  druecken_schraeg: {
    lage: 'liegend_rueck',
    dauer: 1100,
    hinweis: 'Wie horizontales Drücken, nur schräg nach oben.',
    start: {
      oberarm_l: [-108, 0, 10], oberarm_r: [-108, 0, -10],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
    },
    ende: {
      oberarm_l: [-22, 0, 60], oberarm_r: [-22, 0, -60],
      unterarm_l: [-96, 0, 0], unterarm_r: [-96, 0, 0],
    },
  },
  druecken_vertikal: {
    lage: 'stehend',
    dauer: 1100,
    hinweis: 'Von Ohrhöhe gerade nach oben, Rippen unten lassen.',
    start: {
      oberarm_l: [0, 0, 96], oberarm_r: [0, 0, -96],
      unterarm_l: [0, 0, 92], unterarm_r: [0, 0, -92],
    },
    ende: {
      oberarm_l: [0, 0, 166], oberarm_r: [0, 0, -166],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
    },
  },
  // Aufrecht im Stütz am Barren, nicht 'stuetz' (das ist die Planke): mit
  // der Planke lag die Figur bei Dips fast waagerecht.
  dip: {
    lage: 'haengend',
    dauer: 1200,
    hinweis: 'Bis die Oberarme waagerecht sind, nicht tiefer.',
    start: {
      oberarm_l: [0, 0, 8], oberarm_r: [0, 0, -8],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
      brustkorb: [6, 0, 0],
      oberschenkel_l: [-12, 0, 0], oberschenkel_r: [-12, 0, 0],
      unterschenkel_l: [70, 0, 0], unterschenkel_r: [70, 0, 0],
    },
    ende: {
      oberarm_l: [72, 0, 8], oberarm_r: [72, 0, -8],
      unterarm_l: [-80, 0, 0], unterarm_r: [-80, 0, 0],
      brustkorb: [16, 0, 0],
      oberschenkel_l: [-12, 0, 0], oberschenkel_r: [-12, 0, 0],
      unterschenkel_l: [70, 0, 0], unterschenkel_r: [70, 0, 0],
    },
  },

  // ---------------------------------------------------------------- Ziehen
  ziehen_vertikal: {
    lage: 'haengend',
    dauer: 1300,
    hinweis: 'Schulterblätter zuerst nach unten, dann die Arme beugen.',
    start: {
      oberarm_l: [0, 0, 168], oberarm_r: [0, 0, -168],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
      brustkorb: [0, 0, 0],
    },
    // Oben: Ellenbogen schräg nach unten-außen, Unterarme senkrecht zur
    // Stange. Beides in der Körperebene, deshalb hier die z-Achse.
    ende: {
      oberarm_l: [0, 0, 52], oberarm_r: [0, 0, -52],
      unterarm_l: [0, 0, 128], unterarm_r: [0, 0, -128],
      brustkorb: [-8, 0, 0],
    },
  },
  ziehen_horizontal: {
    lage: 'stehend',
    dauer: 1200,
    hinweis: 'Ellenbogen zur Hüfte führen, Schulterblätter zusammen.',
    start: {
      brustkorb: [36, 0, 0],
      oberarm_l: [-34, 0, 6], oberarm_r: [-34, 0, -6],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
    },
    ende: {
      brustkorb: [34, 0, 0],
      oberarm_l: [40, 0, 8], oberarm_r: [40, 0, -8],
      unterarm_l: [-84, 0, 0], unterarm_r: [-84, 0, 0],
    },
  },

  // ----------------------------------------------------------------- Beine
  beugen_knie: {
    lage: 'stehend',
    dauer: 1400,
    hinweis: 'Knie folgen den Zehen, so tief wie die Beweglichkeit erlaubt.',
    start: {
      oberschenkel_l: [0, 0, 0], oberschenkel_r: [0, 0, 0],
      unterschenkel_l: [0, 0, 0], unterschenkel_r: [0, 0, 0],
      becken: [0, 0, 0], brustkorb: [0, 0, 0],
      ...NEUTRAL_ARME,
    },
    ende: {
      oberschenkel_l: [-88, 0, 6], oberschenkel_r: [-88, 0, -6],
      unterschenkel_l: [96, 0, 0], unterschenkel_r: [96, 0, 0],
      fuss_l: [-24, 0, 0], fuss_r: [-24, 0, 0],
      becken: [24, 0, 0], brustkorb: [8, 0, 0],
      oberarm_l: [-72, 0, 10], oberarm_r: [-72, 0, -10],
    },
  },
  ausfallschritt: {
    lage: 'stehend',
    dauer: 1400,
    hinweis: 'Ein Bein vor, das hintere Knie sinkt zum Boden.',
    start: {
      oberschenkel_l: [0, 0, 0], oberschenkel_r: [0, 0, 0],
      unterschenkel_l: [0, 0, 0], unterschenkel_r: [0, 0, 0],
      ...NEUTRAL_ARME,
    },
    ende: {
      oberschenkel_l: [-72, 0, 0], unterschenkel_l: [78, 0, 0],
      oberschenkel_r: [26, 0, 0], unterschenkel_r: [96, 0, 0],
      becken: [8, 0, 0],
    },
  },
  hueftstreckung: {
    lage: 'stehend',
    dauer: 1300,
    hinweis: 'Hüfte nach hinten schieben, Knie fast gestreckt lassen.',
    start: {
      becken: [0, 0, 0], brustkorb: [0, 0, 0],
      oberarm_l: [0, 0, 4], oberarm_r: [0, 0, -4],
    },
    ende: {
      becken: [66, 0, 0], brustkorb: [-6, 0, 0],
      oberschenkel_l: [-76, 0, 0], oberschenkel_r: [-76, 0, 0],
      unterschenkel_l: [12, 0, 0], unterschenkel_r: [12, 0, 0],
      fuss_l: [-2, 0, 0], fuss_r: [-2, 0, 0],
      oberarm_l: [-60, 0, 4], oberarm_r: [-60, 0, -4],
    },
  },
  wade: {
    lage: 'stehend',
    dauer: 900,
    hinweis: 'Ferse tief absenken, dann ganz nach oben.',
    start: { fuss_l: [16, 0, 0], fuss_r: [16, 0, 0], ...NEUTRAL_ARME },
    ende: {
      fuss_l: [-34, 0, 0], fuss_r: [-34, 0, 0],
      becken: [0, 0, 0],
      ...NEUTRAL_ARME,
    },
  },

  // ------------------------------------------------------------------ Arme
  armbeugen: {
    lage: 'stehend',
    dauer: 1000,
    hinweis: 'Ellenbogen bleiben am Körper, nur der Unterarm bewegt sich.',
    start: {
      oberarm_l: [0, 0, 6], oberarm_r: [0, 0, -6],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
    },
    ende: {
      oberarm_l: [-8, 0, 6], oberarm_r: [-8, 0, -6],
      unterarm_l: [-132, 0, 0], unterarm_r: [-132, 0, 0],
    },
  },
  armstrecken: {
    lage: 'stehend',
    dauer: 1000,
    hinweis: 'Oberarm steht still, der Unterarm streckt sich.',
    // Oberarm über Kopf; der Unterarm hängt hinter den Kopf. Positiv um x,
    // weil der Oberarm um fast 180 Grad gedreht ist und vorne damit hinten wird.
    start: {
      oberarm_l: [0, 0, 164], oberarm_r: [0, 0, -164],
      unterarm_l: [140, 0, 0], unterarm_r: [140, 0, 0],
    },
    ende: {
      oberarm_l: [0, 0, 166], oberarm_r: [0, 0, -166],
      unterarm_l: [6, 0, 0], unterarm_r: [6, 0, 0],
    },
  },
  seitheben: {
    lage: 'stehend',
    dauer: 1100,
    hinweis: 'Bis Schulterhöhe, kein Schwung.',
    start: { oberarm_l: [0, 0, 6], oberarm_r: [0, 0, -6] },
    ende: {
      oberarm_l: [0, 0, 88], oberarm_r: [0, 0, -88],
      unterarm_l: [0, 0, 8], unterarm_r: [0, 0, -8],
    },
  },
  schulterheben: {
    lage: 'stehend',
    dauer: 1000,
    hinweis: 'Schultern gerade nach oben ziehen, kurz halten, nicht kreisen.',
    start: { oberarm_l: [0, 0, 6], oberarm_r: [0, 0, -6] },
    ende: {
      schulter_l: [0, 0, 20], schulter_r: [0, 0, -20],
      oberarm_l: [0, 0, -14], oberarm_r: [0, 0, 14],
    },
  },
  kinn_einziehen: {
    lage: 'stehend',
    dauer: 1400,
    hinweis: 'Kinn gerade nach hinten schieben, der Blick bleibt waagerecht.',
    start: { oberarm_l: [0, 0, 8], oberarm_r: [0, 0, -8] },
    ende: {
      hals: [12, 0, 0], kopf: [-12, 0, 0],
      oberarm_l: [0, 0, 8], oberarm_r: [0, 0, -8],
    },
  },
  frontheben: {
    lage: 'stehend',
    dauer: 1100,
    hinweis: 'Gerade nach vorne bis Schulterhöhe.',
    start: { oberarm_l: [0, 0, 6], oberarm_r: [0, 0, -6] },
    ende: { oberarm_l: [-86, 0, 6], oberarm_r: [-86, 0, -6] },
  },
  fliegende: {
    lage: 'liegend_rueck',
    dauer: 1300,
    hinweis: 'Im Bogen öffnen und schließen, Ellenbogen leicht gebeugt.',
    start: {
      oberarm_l: [0, 0, 80], oberarm_r: [0, 0, -80],
      unterarm_l: [0, 0, 14], unterarm_r: [0, 0, -14],
    },
    // Geschlossen über der Brust, Arme zur Decke (vorher entlang des Körpers).
    ende: {
      oberarm_l: [-84, 0, 8], oberarm_r: [-84, 0, -8],
      unterarm_l: [0, 0, 14], unterarm_r: [0, 0, -14],
    },
  },
  reverse_fly: {
    lage: 'stehend',
    dauer: 1200,
    hinweis: 'Vorgebeugt zur Seite öffnen, Schulterblätter zusammen.',
    start: {
      brustkorb: [56, 0, 0],
      oberarm_l: [-52, 0, 6], oberarm_r: [-52, 0, -6],
    },
    ende: {
      brustkorb: [56, 0, 0],
      oberarm_l: [-46, 0, 84], oberarm_r: [-46, 0, -84],
    },
  },

  // ----------------------------------------------------------------- Rumpf
  rumpfbeugen: {
    lage: 'liegend_rueck',
    dauer: 1000,
    hinweis: 'Nur die Schultern lösen sich, der untere Rücken bleibt liegen.',
    start: { brustkorb: [0, 0, 0], hals: [0, 0, 0], oberschenkel_l: [-40, 0, 4], oberschenkel_r: [-40, 0, -4], unterschenkel_l: [80, 0, 0], unterschenkel_r: [80, 0, 0] },
    ende: { brustkorb: [34, 0, 0], hals: [12, 0, 0], oberschenkel_l: [-40, 0, 4], oberschenkel_r: [-40, 0, -4], unterschenkel_l: [80, 0, 0], unterschenkel_r: [80, 0, 0] },
  },
  beinheben: {
    lage: 'liegend_rueck',
    dauer: 1200,
    hinweis: 'Becken einrollen, nicht nur die Hüfte beugen.',
    start: {
      oberschenkel_l: [0, 0, 0], oberschenkel_r: [0, 0, 0],
      becken: [0, 0, 0],
    },
    ende: {
      oberschenkel_l: [-88, 0, 0], oberschenkel_r: [-88, 0, 0],
      becken: [-22, 0, 0],
    },
  },
  rotation: {
    lage: 'stehend',
    dauer: 1300,
    hinweis: 'Aus dem Rumpf drehen, die Hüfte bleibt ruhig.',
    start: {
      brustkorb: [0, -34, 0],
      oberarm_l: [-72, 0, 10], oberarm_r: [-72, 0, -10],
    },
    ende: {
      brustkorb: [0, 34, 0],
      oberarm_l: [-72, 0, 10], oberarm_r: [-72, 0, -10],
    },
  },
  halten: {
    lage: 'stuetz',
    neigung: [77, 78],
    dauer: 2200,
    hinweis: 'Position halten, Körper bleibt eine Linie.',
    start: {
      oberarm_l: [-77, 0, 8], oberarm_r: [-77, 0, -8],
      unterarm_l: [-90, 0, 0], unterarm_r: [-90, 0, 0],
    },
    ende: {
      oberarm_l: [-78, 0, 8], oberarm_r: [-78, 0, -8],
      unterarm_l: [-90, 0, 0], unterarm_r: [-90, 0, 0],
      becken: [-1.5, 0, 0],
    },
  },

  // --------------------------------------------------------------- Sonstige
  cardio: {
    lage: 'stehend',
    dauer: 500,
    hinweis: 'Gleichmäßiges Tempo über die ganze Dauer.',
    start: {
      oberschenkel_l: [-52, 0, 0], unterschenkel_l: [42, 0, 0],
      oberschenkel_r: [16, 0, 0], unterschenkel_r: [26, 0, 0],
      oberarm_l: [34, 0, 8], oberarm_r: [-34, 0, -8],
      unterarm_l: [-76, 0, 0], unterarm_r: [-76, 0, 0],
    },
    ende: {
      oberschenkel_l: [16, 0, 0], unterschenkel_l: [26, 0, 0],
      oberschenkel_r: [-52, 0, 0], unterschenkel_r: [42, 0, 0],
      oberarm_l: [-34, 0, 8], oberarm_r: [34, 0, -8],
      unterarm_l: [-76, 0, 0], unterarm_r: [-76, 0, 0],
    },
  },
  dehnen: {
    lage: 'stehend',
    dauer: 2600,
    hinweis: 'In die Dehnung gehen und dort ruhig atmen.',
    start: {
      brustkorb: [0, 0, 0],
      oberarm_l: [0, 0, 10], oberarm_r: [0, 0, -10],
    },
    ende: {
      brustkorb: [0, 0, 16],
      oberarm_l: [0, 0, 158], oberarm_r: [0, 0, -24],
      unterarm_l: [0, 0, 34], unterarm_r: [0, 0, -10],
    },
  },
  liegestuetz: {
    lage: 'stuetz',
    neigung: [64, 76],
    dauer: 1100,
    hinweis: 'Körper bleibt eine Linie, Brust fast bis zum Boden.',
    start: {
      oberarm_l: [-64, 0, 10], oberarm_r: [-64, 0, -10],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
    },
    ende: {
      oberarm_l: [-8, 0, 60], oberarm_r: [-8, 0, -60],
      unterarm_l: [-90, 0, 0], unterarm_r: [-90, 0, 0],
    },
  },
  liegestuetz_erhoeht: {
    lage: 'stuetz',
    neigung: [42, 56],
    dauer: 1100,
    hinweis: 'Hände erhöht, Körper bleibt eine Linie.',
    start: {
      oberarm_l: [-42, 0, 10], oberarm_r: [-42, 0, -10],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
    },
    ende: {
      oberarm_l: [-14, 0, 58], oberarm_r: [-14, 0, -58],
      unterarm_l: [-90, 0, 0], unterarm_r: [-90, 0, 0],
    },
  },
  liegestuetz_wand: {
    lage: 'stuetz',
    neigung: [16, 26],
    dauer: 1100,
    hinweis: 'Hände an der Wand, Körper bleibt gerade.',
    start: {
      oberarm_l: [-106, 0, 10], oberarm_r: [-106, 0, -10],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
    },
    ende: {
      oberarm_l: [-40, 0, 56], oberarm_r: [-40, 0, -56],
      unterarm_l: [-100, 0, 0], unterarm_r: [-100, 0, 0],
    },
  },
  liegestuetz_fuesse_hoch: {
    lage: 'stuetz',
    neigung: [98, 104],
    dauer: 1100,
    hinweis: 'Füße erhöht, Körper bleibt eine Linie.',
    start: {
      oberarm_l: [-98, 0, 10], oberarm_r: [-98, 0, -10],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
    },
    ende: {
      oberarm_l: [-20, 0, 60], oberarm_r: [-20, 0, -60],
      unterarm_l: [-90, 0, 0], unterarm_r: [-90, 0, 0],
    },
  },
  kreuzheben: {
    lage: 'stehend',
    dauer: 1500,
    hinweis: 'Rücken gerade, Hüfte und Knie strecken gemeinsam.',
    start: {
      oberarm_l: [0, 0, 6], oberarm_r: [0, 0, -6],
    },
    ende: {
      becken: [55, 0, 0], brustkorb: [-5, 0, 0],
      oberschenkel_l: [-100, 0, 4], oberschenkel_r: [-100, 0, -4],
      unterschenkel_l: [30, 0, 0], unterschenkel_r: [30, 0, 0],
      fuss_l: [15, 0, 0], fuss_r: [15, 0, 0],
      oberarm_l: [-50, 0, 6], oberarm_r: [-50, 0, -6],
    },
  },
  bruecke: {
    lage: 'liegend_rueck',
    neigung: [-90, -112],
    dauer: 1200,
    hinweis: 'Hüfte hoch, bis Schulter, Hüfte und Knie eine Linie bilden.',
    start: {
      oberschenkel_l: [-70, 0, 4], oberschenkel_r: [-70, 0, -4],
      unterschenkel_l: [122, 0, 0], unterschenkel_r: [122, 0, 0],
      oberarm_l: [0, 0, 14], oberarm_r: [0, 0, -14],
    },
    ende: {
      oberschenkel_l: [-46, 0, 4], oberschenkel_r: [-46, 0, -4],
      unterschenkel_l: [100, 0, 0], unterschenkel_r: [100, 0, 0],
      oberarm_l: [0, 0, 14], oberarm_r: [0, 0, -14],
    },
  },
  superman: {
    lage: 'liegend_bauch',
    dauer: 1300,
    hinweis: 'Brust und Beine gleichzeitig leicht anheben.',
    start: {
      oberarm_l: [0, 0, 165], oberarm_r: [0, 0, -165],
    },
    ende: {
      brustkorb: [-16, 0, 0], hals: [-10, 0, 0],
      oberschenkel_l: [14, 0, 0], oberschenkel_r: [14, 0, 0],
      oberarm_l: [0, 0, 165], oberarm_r: [0, 0, -165],
    },
  },
  beinbeuger: {
    lage: 'liegend_bauch',
    dauer: 1100,
    hinweis: 'Fersen zum Gesäß, die Hüfte bleibt unten.',
    start: { unterschenkel_l: [0, 0, 0], unterschenkel_r: [0, 0, 0], oberarm_l: [0, 0, 14], oberarm_r: [0, 0, -14] },
    ende: { unterschenkel_l: [110, 0, 0], unterschenkel_r: [110, 0, 0], oberarm_l: [0, 0, 14], oberarm_r: [0, 0, -14] },
  },
  beinheben_haengend: {
    lage: 'haengend',
    dauer: 1300,
    hinweis: 'Aus dem Hang die gestreckten Beine heben, nicht schwingen.',
    start: { oberarm_l: [0, 0, 168], oberarm_r: [0, 0, -168] },
    ende: {
      oberarm_l: [0, 0, 168], oberarm_r: [0, 0, -168],
      oberschenkel_l: [-95, 0, 4], oberschenkel_r: [-95, 0, -4],
    },
  },
  knieheben_haengend: {
    lage: 'haengend',
    dauer: 1200,
    hinweis: 'Knie zur Brust ziehen, Becken einrollen.',
    start: { oberarm_l: [0, 0, 168], oberarm_r: [0, 0, -168] },
    ende: {
      oberarm_l: [0, 0, 168], oberarm_r: [0, 0, -168],
      oberschenkel_l: [-100, 0, 4], oberschenkel_r: [-100, 0, -4],
      unterschenkel_l: [100, 0, 0], unterschenkel_r: [100, 0, 0],
    },
  },
  bergsteiger: {
    lage: 'stuetz',
    neigung: [64, 64],
    dauer: 500,
    hinweis: 'Im Stütz die Knie abwechselnd zur Brust ziehen.',
    start: {
      oberarm_l: [-64, 0, 10], oberarm_r: [-64, 0, -10],
      oberschenkel_l: [-112, 0, 0], unterschenkel_l: [124, 0, 0],
    },
    ende: {
      oberarm_l: [-64, 0, 10], oberarm_r: [-64, 0, -10],
      oberschenkel_r: [-112, 0, 0], unterschenkel_r: [124, 0, 0],
    },
  },
  wandsitz: {
    lage: 'stehend',
    dauer: 2200,
    hinweis: 'Rücken an der Wand, Knie im rechten Winkel halten.',
    start: {
      oberschenkel_l: [-88, 0, 6], oberschenkel_r: [-88, 0, -6],
      unterschenkel_l: [88, 0, 0], unterschenkel_r: [88, 0, 0],
      oberarm_l: [0, 0, 10], oberarm_r: [0, 0, -10],
    },
    ende: {
      oberschenkel_l: [-90, 0, 6], oberschenkel_r: [-90, 0, -6],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
      oberarm_l: [0, 0, 10], oberarm_r: [0, 0, -10],
    },
  },
  tiefe_hocke: {
    lage: 'stehend',
    dauer: 2200,
    hinweis: 'Tief unten sitzen, Fersen am Boden, Brust aufrecht.',
    start: {
      becken: [30, 0, 0], brustkorb: [10, 0, 0],
      oberschenkel_l: [-150, 0, 14], oberschenkel_r: [-150, 0, -14],
      unterschenkel_l: [140, 0, 0], unterschenkel_r: [140, 0, 0],
      fuss_l: [-20, 0, 0], fuss_r: [-20, 0, 0],
      oberarm_l: [-70, 0, 10], oberarm_r: [-70, 0, -10],
    },
    ende: {
      becken: [30, 0, 0], brustkorb: [8, 0, 0],
      oberschenkel_l: [-150, 0, 14], oberschenkel_r: [-150, 0, -14],
      unterschenkel_l: [140, 0, 0], unterschenkel_r: [140, 0, 0],
      fuss_l: [-20, 0, 0], fuss_r: [-20, 0, 0],
      oberarm_l: [-70, 0, 10], oberarm_r: [-70, 0, -10],
    },
  },
  tragen: {
    lage: 'stehend',
    dauer: 700,
    hinweis: 'Aufrecht gehen, Schultern unten, Gewicht ruhig halten.',
    start: {
      oberschenkel_l: [-20, 0, 0], unterschenkel_l: [18, 0, 0],
      oberschenkel_r: [12, 0, 0], unterschenkel_r: [10, 0, 0],
      oberarm_l: [0, 0, 8], oberarm_r: [0, 0, -8],
    },
    ende: {
      oberschenkel_l: [12, 0, 0], unterschenkel_l: [10, 0, 0],
      oberschenkel_r: [-20, 0, 0], unterschenkel_r: [18, 0, 0],
      oberarm_l: [0, 0, 8], oberarm_r: [0, 0, -8],
    },
  },
  handstand: {
    lage: 'stuetz',
    neigung: [180, 180],
    dauer: 2200,
    hinweis: 'Kopfüber auf den Händen, Körper gestreckt.',
    start: { oberarm_l: [0, 0, 172], oberarm_r: [0, 0, -172] },
    ende: { oberarm_l: [0, 0, 170], oberarm_r: [0, 0, -170], becken: [2, 0, 0] },
  },
  handstand_druecken: {
    lage: 'stuetz',
    neigung: [180, 180],
    dauer: 1300,
    hinweis: 'Kopfüber an der Wand den Kopf zum Boden senken und hochdrücken.',
    start: {
      oberarm_l: [0, 0, 166], oberarm_r: [0, 0, -166],
      unterarm_l: [0, 0, 0], unterarm_r: [0, 0, 0],
    },
    ende: {
      oberarm_l: [0, 0, 96], oberarm_r: [0, 0, -96],
      unterarm_l: [0, 0, 92], unterarm_r: [0, 0, -92],
    },
  },
  haengen: {
    lage: 'haengend',
    dauer: 2200,
    hinweis: 'Ruhig hängen, Schultern aktiv.',
    start: { oberarm_l: [0, 0, 168], oberarm_r: [0, 0, -168] },
    ende: { oberarm_l: [0, 0, 166], oberarm_r: [0, 0, -166] },
  },
  haengen_oben: {
    lage: 'haengend',
    dauer: 2200,
    hinweis: 'Kinn über der Stange halten.',
    start: {
      oberarm_l: [0, 0, 52], oberarm_r: [0, 0, -52],
      unterarm_l: [0, 0, 128], unterarm_r: [0, 0, -128],
    },
    ende: {
      oberarm_l: [0, 0, 54], oberarm_r: [0, 0, -54],
      unterarm_l: [0, 0, 126], unterarm_r: [0, 0, -126],
    },
  },
  vierfuessler: {
    lage: 'stuetz',
    neigung: [90, 90],
    dauer: 1500,
    hinweis: 'Gegenüberliegenden Arm und Bein strecken, Rücken bleibt ruhig.',
    start: {
      oberarm_l: [-90, 0, 4], oberarm_r: [-90, 0, -4],
      oberschenkel_l: [-90, 0, 0], oberschenkel_r: [-90, 0, 0],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
    },
    ende: {
      oberarm_l: [-180, 0, 4], oberarm_r: [-90, 0, -4],
      oberschenkel_l: [-90, 0, 0], oberschenkel_r: [0, 0, 0],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [0, 0, 0],
    },
  },
  katzenbuckel: {
    lage: 'stuetz',
    neigung: [90, 90],
    dauer: 2000,
    hinweis: 'Rücken rund machen, dann ins Hohlkreuz sinken.',
    start: {
      brustkorb: [14, 0, 0], hals: [16, 0, 0],
      oberarm_l: [-104, 0, 4], oberarm_r: [-104, 0, -4],
      oberschenkel_l: [-90, 0, 0], oberschenkel_r: [-90, 0, 0],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
    },
    ende: {
      brustkorb: [-14, 0, 0], hals: [-16, 0, 0],
      oberarm_l: [-76, 0, 4], oberarm_r: [-76, 0, -4],
      oberschenkel_l: [-90, 0, 0], oberschenkel_r: [-90, 0, 0],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
    },
  },
  l_sitz: {
    lage: 'stuetz',
    neigung: [0, 0],
    dauer: 2200,
    hinweis: 'Auf den Händen stützen, Beine waagerecht halten.',
    start: {
      oberarm_l: [0, 0, 8], oberarm_r: [0, 0, -8],
      oberschenkel_l: [-88, 0, 2], oberschenkel_r: [-88, 0, -2],
    },
    ende: {
      oberarm_l: [0, 0, 8], oberarm_r: [0, 0, -8],
      oberschenkel_l: [-90, 0, 2], oberschenkel_r: [-90, 0, -2],
    },
  },
  hohlkoerper: {
    lage: 'liegend_rueck',
    dauer: 2200,
    hinweis: 'Unterer Rücken am Boden, Schultern und Beine knapp darüber.',
    start: {
      brustkorb: [12, 0, 0], oberarm_l: [0, 0, 170], oberarm_r: [0, 0, -170],
      oberschenkel_l: [-22, 0, 0], oberschenkel_r: [-22, 0, 0],
    },
    ende: {
      brustkorb: [14, 0, 0], oberarm_l: [0, 0, 170], oberarm_r: [0, 0, -170],
      oberschenkel_l: [-24, 0, 0], oberschenkel_r: [-24, 0, 0],
    },
  },
  dead_bug: {
    lage: 'liegend_rueck',
    dauer: 1400,
    hinweis: 'Arm und gegenüberliegendes Bein langsam strecken.',
    start: {
      oberarm_l: [-90, 0, 4], oberarm_r: [-90, 0, -4],
      oberschenkel_l: [-90, 0, 0], oberschenkel_r: [-90, 0, 0],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
    },
    ende: {
      oberarm_l: [-170, 0, 4], oberarm_r: [-90, 0, -4],
      oberschenkel_l: [-90, 0, 0], oberschenkel_r: [-20, 0, 0],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [0, 0, 0],
    },
  },
  rudern_sitzend: {
    lage: 'sitzend',
    dauer: 1200,
    hinweis: 'Aufrecht sitzen, Ellenbogen nach hinten, Schulterblätter zusammen.',
    start: {
      oberschenkel_l: [-90, 0, 6], oberschenkel_r: [-90, 0, -6],
      unterschenkel_l: [30, 0, 0], unterschenkel_r: [30, 0, 0],
      oberarm_l: [-80, 0, 6], oberarm_r: [-80, 0, -6],
    },
    ende: {
      oberschenkel_l: [-90, 0, 6], oberschenkel_r: [-90, 0, -6],
      unterschenkel_l: [30, 0, 0], unterschenkel_r: [30, 0, 0],
      oberarm_l: [30, 0, 10], oberarm_r: [30, 0, -10],
      unterarm_l: [-100, 0, 0], unterarm_r: [-100, 0, 0],
    },
  },
  latzug: {
    lage: 'sitzend',
    dauer: 1300,
    hinweis: 'Stange zur oberen Brust ziehen, Ellenbogen nach unten.',
    start: {
      oberschenkel_l: [-90, 0, 6], oberschenkel_r: [-90, 0, -6],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
      oberarm_l: [0, 0, 168], oberarm_r: [0, 0, -168],
    },
    ende: {
      oberschenkel_l: [-90, 0, 6], oberschenkel_r: [-90, 0, -6],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
      oberarm_l: [0, 0, 52], oberarm_r: [0, 0, -52],
      unterarm_l: [0, 0, 128], unterarm_r: [0, 0, -128],
      brustkorb: [-8, 0, 0],
    },
  },
  rudern_liegend: {
    lage: 'liegend_rueck',
    neigung: [-64, -56],
    dauer: 1200,
    hinweis: 'Unter der Stange hängend die Brust zur Stange ziehen.',
    start: {
      oberarm_l: [-116, 0, 8], oberarm_r: [-116, 0, -8],
    },
    ende: {
      oberarm_l: [-20, 0, 14], oberarm_r: [-20, 0, -14],
      unterarm_l: [-100, 0, 0], unterarm_r: [-100, 0, 0],
    },
  },
  beinstrecker: {
    lage: 'sitzend',
    dauer: 1100,
    hinweis: 'Unterschenkel strecken, oben kurz halten.',
    start: {
      oberschenkel_l: [-90, 0, 5], oberschenkel_r: [-90, 0, -5],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
      oberarm_l: [0, 0, 10], oberarm_r: [0, 0, -10],
    },
    ende: {
      oberschenkel_l: [-90, 0, 5], oberschenkel_r: [-90, 0, -5],
      unterschenkel_l: [6, 0, 0], unterschenkel_r: [6, 0, 0],
      oberarm_l: [0, 0, 10], oberarm_r: [0, 0, -10],
    },
  },
  beine_oeffnen: {
    lage: 'sitzend',
    dauer: 1200,
    hinweis: 'Knie gegen den Widerstand öffnen und schließen, Rücken an der Lehne.',
    start: {
      oberschenkel_l: [-90, 0, 5], oberschenkel_r: [-90, 0, -5],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
      oberarm_l: [0, 0, 10], oberarm_r: [0, 0, -10],
    },
    ende: {
      oberschenkel_l: [-90, 0, 35], oberschenkel_r: [-90, 0, -35],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
      oberarm_l: [0, 0, 10], oberarm_r: [0, 0, -10],
    },
  },
  beinpresse: {
    lage: 'stuetz',
    neigung: [-45, -45],
    dauer: 1400,
    hinweis: 'Schräg liegend die Platte wegdrücken, Knie nicht ganz durchstrecken.',
    start: {
      oberschenkel_l: [-90, 0, 6], oberschenkel_r: [-90, 0, -6],
      unterschenkel_l: [6, 0, 0], unterschenkel_r: [6, 0, 0],
      oberarm_l: [0, 0, 14], oberarm_r: [0, 0, -14],
    },
    ende: {
      oberschenkel_l: [-138, 0, 8], oberschenkel_r: [-138, 0, -8],
      unterschenkel_l: [118, 0, 0], unterschenkel_r: [118, 0, 0],
      oberarm_l: [0, 0, 14], oberarm_r: [0, 0, -14],
    },
  },
  wade_sitzend: {
    lage: 'sitzend',
    dauer: 900,
    hinweis: 'Sitzend die Fersen heben und tief absenken.',
    start: {
      oberschenkel_l: [-90, 0, 5], oberschenkel_r: [-90, 0, -5],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
      fuss_l: [16, 0, 0], fuss_r: [16, 0, 0],
    },
    ende: {
      oberschenkel_l: [-90, 0, 5], oberschenkel_r: [-90, 0, -5],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
      fuss_l: [-30, 0, 0], fuss_r: [-30, 0, 0],
    },
  },
  radfahren: {
    lage: 'sitzend',
    dauer: 600,
    hinweis: 'Gleichmäßig treten.',
    start: {
      oberschenkel_l: [-100, 0, 4], unterschenkel_l: [110, 0, 0],
      oberschenkel_r: [-55, 0, -4], unterschenkel_r: [40, 0, 0],
      brustkorb: [20, 0, 0], oberarm_l: [-60, 0, 6], oberarm_r: [-60, 0, -6],
    },
    ende: {
      oberschenkel_l: [-55, 0, 4], unterschenkel_l: [40, 0, 0],
      oberschenkel_r: [-100, 0, -4], unterschenkel_r: [110, 0, 0],
      brustkorb: [20, 0, 0], oberarm_l: [-60, 0, 6], oberarm_r: [-60, 0, -6],
    },
  },
  hampelmann: {
    lage: 'stehend',
    dauer: 450,
    hinweis: 'Im Sprung Arme und Beine öffnen und schließen.',
    start: { oberarm_l: [0, 0, 8], oberarm_r: [0, 0, -8] },
    ende: {
      oberarm_l: [0, 0, 160], oberarm_r: [0, 0, -160],
      oberschenkel_l: [0, 0, 14], oberschenkel_r: [0, 0, -14],
    },
  },
  dehnen_vorbeuge: {
    lage: 'stehend',
    dauer: 2600,
    hinweis: 'Mit langem Rücken aus der Hüfte nach vorne beugen.',
    start: {
      becken: [60, 0, 0],
      oberschenkel_l: [-62, 0, 0], oberschenkel_r: [-62, 0, 0],
      oberarm_l: [-60, 0, 4], oberarm_r: [-60, 0, -4],
    },
    ende: {
      becken: [84, 0, 0], brustkorb: [8, 0, 0],
      oberschenkel_l: [-86, 0, 0], oberschenkel_r: [-86, 0, 0],
      oberarm_l: [-90, 0, 4], oberarm_r: [-90, 0, -4],
    },
  },
  dehnen_quad: {
    lage: 'stehend',
    dauer: 2600,
    hinweis: 'Ferse zum Gesäß ziehen, Knie zeigen nach unten.',
    start: {
      oberschenkel_r: [6, 0, 0], unterschenkel_r: [140, 0, 0],
      oberarm_r: [34, 0, -10], unterarm_r: [-20, 0, 0], oberarm_l: [0, 0, 10],
    },
    ende: {
      oberschenkel_r: [10, 0, 0], unterschenkel_r: [152, 0, 0],
      oberarm_r: [38, 0, -10], unterarm_r: [-24, 0, 0], oberarm_l: [0, 0, 10],
    },
  },
  dehnen_ausfall: {
    lage: 'stehend',
    dauer: 2600,
    hinweis: 'Tief in den Ausfallschritt, Hüfte nach vorne schieben.',
    start: {
      oberschenkel_l: [-70, 0, 0], unterschenkel_l: [76, 0, 0],
      oberschenkel_r: [34, 0, 0], unterschenkel_r: [70, 0, 0],
      oberarm_l: [0, 0, 10], oberarm_r: [0, 0, -10],
    },
    ende: {
      oberschenkel_l: [-76, 0, 0], unterschenkel_l: [80, 0, 0],
      oberschenkel_r: [40, 0, 0], unterschenkel_r: [76, 0, 0],
      becken: [-6, 0, 0], oberarm_l: [0, 0, 10], oberarm_r: [0, 0, -10],
    },
  },
  dehnen_kind: {
    lage: 'stuetz',
    neigung: [98, 100],
    dauer: 2600,
    hinweis: 'Auf die Fersen sinken, Arme lang nach vorne.',
    start: {
      oberschenkel_l: [-150, 0, 8], oberschenkel_r: [-150, 0, -8],
      unterschenkel_l: [150, 0, 0], unterschenkel_r: [150, 0, 0],
      oberarm_l: [-172, 0, 10], oberarm_r: [-172, 0, -10],
    },
    ende: {
      oberschenkel_l: [-152, 0, 8], oberschenkel_r: [-152, 0, -8],
      unterschenkel_l: [152, 0, 0], unterschenkel_r: [152, 0, 0],
      oberarm_l: [-176, 0, 10], oberarm_r: [-176, 0, -10],
    },
  },
  dehnen_hund: {
    lage: 'stuetz',
    neigung: [128, 132],
    dauer: 2600,
    hinweis: 'Hüfte hoch, Arme und Rücken eine Linie, Fersen Richtung Boden.',
    start: {
      oberarm_l: [-176, 0, 8], oberarm_r: [-176, 0, -8],
      oberschenkel_l: [-96, 0, 0], oberschenkel_r: [-96, 0, 0],
    },
    ende: {
      oberarm_l: [-178, 0, 8], oberarm_r: [-178, 0, -8],
      oberschenkel_l: [-100, 0, 0], oberschenkel_r: [-100, 0, 0],
    },
  },
  dehnen_sitzend: {
    lage: 'stuetz',
    neigung: [0, 0],
    dauer: 2600,
    hinweis: 'Sitzend mit langem Rücken zu den Füßen greifen.',
    start: {
      becken: [30, 0, 0],
      oberschenkel_l: [-120, 0, 2], oberschenkel_r: [-120, 0, -2],
      oberarm_l: [-115, 0, 6], oberarm_r: [-115, 0, -6],
    },
    ende: {
      becken: [52, 0, 0], brustkorb: [10, 0, 0],
      oberschenkel_l: [-142, 0, 2], oberschenkel_r: [-142, 0, -2],
      oberarm_l: [-142, 0, 6], oberarm_r: [-142, 0, -6],
    },
  },
  dehnen_kobra: {
    lage: 'liegend_bauch',
    dauer: 2600,
    hinweis: 'Hüfte bleibt am Boden, Brust nach vorne oben schieben.',
    start: {
      brustkorb: [-14, 0, 0], hals: [-6, 0, 0],
      oberarm_l: [-6, 0, 12], oberarm_r: [-6, 0, -12],
      unterarm_l: [-110, 0, 0], unterarm_r: [-110, 0, 0],
    },
    ende: {
      brustkorb: [-34, 0, 0], hals: [-12, 0, 0],
      oberarm_l: [-28, 0, 10], oberarm_r: [-28, 0, -10],
      unterarm_l: [-60, 0, 0], unterarm_r: [-60, 0, 0],
    },
  },
  dehnen_arm_quer: {
    lage: 'stehend',
    dauer: 2600,
    hinweis: 'Arm vor der Brust zur Gegenseite ziehen, Schulter bleibt unten.',
    start: {
      oberarm_r: [0, -70, 84], oberarm_l: [-40, 0, -14], unterarm_l: [-100, 0, 0],
    },
    ende: {
      oberarm_r: [0, -34, 88], oberarm_l: [-44, 0, -20], unterarm_l: [-110, 0, 0],
    },
  },
  dehnen_unterarm: {
    lage: 'stehend',
    dauer: 2600,
    hinweis: 'Arm gestreckt, mit der anderen Hand die Finger zurückziehen.',
    start: {
      oberarm_r: [-88, 0, 0], hand_r: [0, 0, 0],
      oberarm_l: [-56, 0, -22], unterarm_l: [-56, 0, 0],
    },
    ende: {
      oberarm_r: [-88, 0, 0], hand_r: [64, 0, 0],
      oberarm_l: [-54, 0, -24], unterarm_l: [-48, 0, 0],
    },
  },
  dehnen_trizeps: {
    lage: 'stehend',
    dauer: 2600,
    hinweis: 'Hand zwischen die Schulterblätter, Ellenbogen sanft nach hinten.',
    start: {
      oberarm_r: [-150, 30, 10], unterarm_r: [-120, 0, 0],
      oberarm_l: [-152, 0, -40], unterarm_l: [-50, 0, 0],
    },
    ende: {
      oberarm_r: [-170, 30, 15], unterarm_r: [-140, 0, 0],
      oberarm_l: [-165, 0, -45], unterarm_l: [-40, 0, 0],
      brustkorb: [0, 0, 6],
    },
  },
  dehnen_wand: {
    lage: 'stehend',
    dauer: 2600,
    hinweis: 'Arm bleibt an der Wand, Oberkörper langsam wegdrehen.',
    start: {
      oberarm_r: [0, -10, -88], oberarm_l: [0, 0, 8],
    },
    ende: {
      brustkorb: [0, 34, 0],
      oberarm_r: [0, -46, -88], oberarm_l: [0, 0, 8],
    },
  },
  dehnen_tuerrahmen: {
    lage: 'stehend',
    dauer: 2600,
    hinweis: 'Unterarme an den Rahmen, mit einem Schritt nach vorne lehnen.',
    start: {
      oberarm_l: [0, 0, 88], oberarm_r: [0, 0, -88],
      unterarm_l: [0, 0, 88], unterarm_r: [0, 0, -88],
    },
    ende: {
      brustkorb: [10, 0, 0],
      oberarm_l: [0, 28, 88], oberarm_r: [0, -28, -88],
      unterarm_l: [0, 0, 88], unterarm_r: [0, 0, -88],
      oberschenkel_l: [-24, 0, 0], unterschenkel_l: [16, 0, 0],
    },
  },
  dehnen_brustoeffner: {
    lage: 'stehend',
    dauer: 2600,
    hinweis: 'Hände hinter dem Rücken, Arme strecken, Brust nach vorne oben.',
    start: {
      oberarm_l: [22, 0, 4], oberarm_r: [22, 0, -4],
    },
    ende: {
      brustkorb: [-10, 0, 0], hals: [-8, 0, 0],
      oberarm_l: [52, 0, 2], oberarm_r: [52, 0, -2],
    },
  },
  dehnen_nacken: {
    lage: 'stehend',
    dauer: 2600,
    hinweis: 'Ohr zur Schulter, die andere Schulter sinkt nach unten.',
    start: {
      oberarm_l: [0, 0, 6], oberarm_r: [0, 0, -8],
    },
    ende: {
      hals: [0, 0, 26], kopf: [0, 0, 10],
      oberarm_l: [0, 0, 2], oberarm_r: [0, 0, -8],
    },
  },
  dehnen_drehung_liegend: {
    lage: 'liegend_rueck',
    dauer: 2600,
    hinweis: 'Knie zur Gegenseite sinken lassen, Schultern bleiben am Boden.',
    start: {
      oberarm_l: [0, 0, 88], oberarm_r: [0, 0, -88],
      oberschenkel_l: [-70, 0, 0], unterschenkel_l: [90, 0, 0],
    },
    ende: {
      becken: [0, -16, 0], lende: [0, 10, 0], brustkorb: [0, 6, 0],
      oberarm_l: [0, 0, 88], oberarm_r: [0, 0, -88],
      oberschenkel_l: [-50, 0, -65], unterschenkel_l: [70, 0, 0],
    },
  },
  dehnen_bein_hoch: {
    lage: 'liegend_rueck',
    dauer: 2600,
    hinweis: 'Bein gestreckt nach oben ziehen, das andere bleibt flach liegen.',
    start: {
      oberschenkel_l: [-62, 0, 0],
      oberarm_l: [-56, 0, 6], oberarm_r: [-56, 0, -6],
    },
    ende: {
      oberschenkel_l: [-90, 0, 0],
      oberarm_l: [-74, 0, 6], oberarm_r: [-74, 0, -6],
    },
  },
  dehnen_knie_brust: {
    lage: 'liegend_rueck',
    dauer: 2600,
    hinweis: 'Knie Richtung Brust ziehen, unterer Rücken bleibt am Boden.',
    start: {
      oberschenkel_l: [-110, 0, 14], oberschenkel_r: [-110, 0, -14],
      unterschenkel_l: [80, 0, 0], unterschenkel_r: [80, 0, 0],
      oberarm_l: [-70, 0, 14], oberarm_r: [-70, 0, -14],
    },
    ende: {
      oberschenkel_l: [-128, 0, 30], oberschenkel_r: [-128, 0, -30],
      unterschenkel_l: [86, 0, 0], unterschenkel_r: [86, 0, 0],
      oberarm_l: [-84, 0, 20], oberarm_r: [-84, 0, -20],
    },
  },
  dehnen_arme_liegend: {
    lage: 'liegend_rueck',
    dauer: 2600,
    hinweis: 'Arme ausgebreitet, Schultern sinken lassen und ruhig atmen.',
    start: {
      oberarm_l: [0, 0, 80], oberarm_r: [0, 0, -80],
      oberschenkel_l: [-40, 0, 0], oberschenkel_r: [-40, 0, 0],
      unterschenkel_l: [80, 0, 0], unterschenkel_r: [80, 0, 0],
    },
    ende: {
      brustkorb: [-4, 0, 0],
      oberarm_l: [12, 0, 92], oberarm_r: [12, 0, -92],
      oberschenkel_l: [-40, 0, 0], oberschenkel_r: [-40, 0, 0],
      unterschenkel_l: [80, 0, 0], unterschenkel_r: [80, 0, 0],
    },
  },
  // Sitzende Figuren: der Boden liegt unter dem tiefsten Gelenk. Ein nach
  // unten gebeugtes Knie hebt sie sonst in die Hocke. Hier ist der
  // Oberschenkel um die eigene Achse gedreht, damit das Knie waagerecht
  // einknickt und die Füße auf Hüfthöhe bleiben (nachgerechnet).
  dehnen_schmetterling: {
    lage: 'stuetz',
    neigung: [0, 0],
    dauer: 2600,
    hinweis: 'Fußsohlen aneinander, Knie sinken Richtung Boden.',
    start: {
      lende: [12, 0, 0],
      oberschenkel_l: [15, -30, 110], oberschenkel_r: [15, 30, -110],
      unterschenkel_l: [-130, 0, 0], unterschenkel_r: [-130, 0, 0],
      oberarm_l: [-30, 0, -14], oberarm_r: [-30, 0, 14],
      unterarm_l: [-14, 0, 0], unterarm_r: [-14, 0, 0],
    },
    ende: {
      lende: [22, 0, 0],
      oberschenkel_l: [0, -35, 85], oberschenkel_r: [0, 35, -85],
      unterschenkel_l: [-130, 0, 0], unterschenkel_r: [-130, 0, 0],
      oberarm_l: [-30, 0, -14], oberarm_r: [-30, 0, 14],
      unterarm_l: [-10, 0, 0], unterarm_r: [-10, 0, 0],
    },
  },
  dehnen_drehsitz: {
    lage: 'stuetz',
    neigung: [0, 0],
    dauer: 2600,
    hinweis: 'Ein Bein aufgestellt, mit dem Gegenarm am Knie zur Seite drehen.',
    start: {
      oberschenkel_r: [-90, 0, 0],
      oberschenkel_l: [-130, 0, -12], unterschenkel_l: [100, 0, 0],
      oberarm_l: [30, 0, 20], oberarm_r: [-50, 0, -20], unterarm_r: [-20, 0, 0],
    },
    ende: {
      lende: [0, 20, 0], brustkorb: [0, 25, 0], hals: [0, 16, 0],
      oberschenkel_r: [-90, 0, 0],
      oberschenkel_l: [-130, 0, -12], unterschenkel_l: [100, 0, 0],
      oberarm_l: [35, 0, 24], oberarm_r: [-50, 0, 22], unterarm_r: [-30, 0, 0],
    },
  },
  dehnen_taube: {
    lage: 'stuetz',
    neigung: [0, 0],
    dauer: 2600,
    hinweis: 'Vorderes Knie quer, hinteres Bein lang, Oberkörper über das Knie sinken lassen.',
    start: {
      lende: [10, 0, 0],
      oberschenkel_l: [-90, 90, 0], unterschenkel_l: [95, 0, 0],
      oberschenkel_r: [88, 0, 0],
      oberarm_l: [-20, 0, 14], oberarm_r: [-20, 0, -14],
      unterarm_l: [-20, 0, 0], unterarm_r: [-20, 0, 0],
    },
    ende: {
      lende: [40, 0, 0], brustkorb: [15, 0, 0],
      oberschenkel_l: [-90, 90, 0], unterschenkel_l: [95, 0, 0],
      oberschenkel_r: [88, 0, 0],
      oberarm_l: [-50, 0, 10], oberarm_r: [-50, 0, -10],
      unterarm_l: [-60, 0, 0], unterarm_r: [-60, 0, 0],
    },
  },
  dehnen_frosch: {
    lage: 'stuetz',
    neigung: [92, 98],
    dauer: 2600,
    hinweis: 'Knie weit auseinander, Hüfte langsam nach hinten schieben.',
    start: {
      oberarm_l: [-104, 0, 4], oberarm_r: [-104, 0, -4],
      unterarm_l: [-60, 0, 0], unterarm_r: [-60, 0, 0],
      oberschenkel_l: [-100, 0, 46], oberschenkel_r: [-100, 0, -46],
      unterschenkel_l: [94, 0, 0], unterschenkel_r: [94, 0, 0],
    },
    ende: {
      oberarm_l: [-112, 0, 4], oberarm_r: [-112, 0, -4],
      unterarm_l: [-70, 0, 0], unterarm_r: [-70, 0, 0],
      oberschenkel_l: [-116, 0, 50], oberschenkel_r: [-116, 0, -50],
      unterschenkel_l: [100, 0, 0], unterschenkel_r: [100, 0, 0],
    },
  },
  rolle_sitz: {
    lage: 'stuetz',
    neigung: [0, 0],
    dauer: 1800,
    hinweis: 'Auf den Händen abstützen, langsam über die Rolle schieben.',
    start: {
      becken: [-14, 0, 0],
      oberschenkel_l: [-76, 0, 2], oberschenkel_r: [-76, 0, -2],
      oberarm_l: [36, 0, 14], oberarm_r: [36, 0, -14],
    },
    ende: {
      becken: [-26, 0, 0],
      oberschenkel_l: [-64, 0, 2], oberschenkel_r: [-64, 0, -2],
      oberarm_l: [54, 0, 14], oberarm_r: [54, 0, -14],
    },
  },
  rolle_bauch: {
    lage: 'stuetz',
    neigung: [80, 86],
    dauer: 1800,
    hinweis: 'Im Unterarmstütz langsam über die Rolle schieben, Druckpunkte kurz halten.',
    start: {
      oberarm_l: [-80, 0, 8], oberarm_r: [-80, 0, -8],
      unterarm_l: [-90, 0, 0], unterarm_r: [-90, 0, 0],
    },
    ende: {
      oberarm_l: [-56, 0, 8], oberarm_r: [-56, 0, -8],
      unterarm_l: [-90, 0, 0], unterarm_r: [-90, 0, 0],
    },
  },
  rolle_ruecken: {
    lage: 'liegend_rueck',
    dauer: 1800,
    hinweis: 'Hände hinter dem Kopf, über der Rolle nach hinten strecken.',
    start: {
      brustkorb: [14, 0, 0], hals: [10, 0, 0],
      oberarm_l: [0, 0, 150], oberarm_r: [0, 0, -150],
      unterarm_l: [0, 0, 110], unterarm_r: [0, 0, -110],
      oberschenkel_l: [-50, 0, 6], oberschenkel_r: [-50, 0, -6],
      unterschenkel_l: [100, 0, 0], unterschenkel_r: [100, 0, 0],
    },
    ende: {
      brustkorb: [-8, 0, 0], hals: [-6, 0, 0],
      oberarm_l: [0, 0, 150], oberarm_r: [0, 0, -150],
      unterarm_l: [0, 0, 110], unterarm_r: [0, 0, -110],
      oberschenkel_l: [-50, 0, 6], oberschenkel_r: [-50, 0, -6],
      unterschenkel_l: [100, 0, 0], unterschenkel_r: [100, 0, 0],
    },
  },
  // Seitlage: das Becken dreht die Figur um die Längsachse auf die rechte
  // Seite, die Kippung legt sie dann hin.
  rolle_seite: {
    lage: 'stuetz',
    neigung: [86, 86],
    dauer: 1800,
    hinweis: 'In Seitlage, Arm über dem Kopf, langsam über die Rolle schieben.',
    start: {
      becken: [0, 90, 0],
      oberarm_r: [0, 0, -168], oberarm_l: [0, 0, 10],
      oberschenkel_l: [-30, 0, 0], unterschenkel_l: [60, 0, 0],
    },
    ende: {
      becken: [0, 90, 0],
      oberarm_r: [0, 0, -176], oberarm_l: [0, 0, 10],
      oberschenkel_l: [-30, 0, 0], unterschenkel_l: [60, 0, 0],
    },
  },
  seitstuetz: {
    lage: 'stuetz',
    neigung: [80, 74],
    dauer: 2200,
    hinweis: 'Auf dem Unterarm, Becken heben, bis der Körper eine Linie ist.',
    start: {
      becken: [0, 90, 0], lende: [0, 0, 8],
      oberarm_r: [0, 0, -84], unterarm_r: [-90, 0, 0],
      oberarm_l: [0, 0, 6],
    },
    ende: {
      becken: [0, 90, 0],
      oberarm_r: [0, 0, -88], unterarm_r: [-90, 0, 0],
      oberarm_l: [0, 0, 6],
    },
  },
  seitstuetz_knie: {
    lage: 'stuetz',
    neigung: [74, 68],
    dauer: 2200,
    hinweis: 'Auf Unterarm und Knien, Hüfte heben bis Knie, Hüfte und Schulter eine Linie sind.',
    start: {
      becken: [0, 90, 0], lende: [0, 0, 8],
      oberarm_r: [0, 0, -84], unterarm_r: [-90, 0, 0],
      oberarm_l: [0, 0, 6],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
    },
    ende: {
      becken: [0, 90, 0],
      oberarm_r: [0, 0, -88], unterarm_r: [-90, 0, 0],
      oberarm_l: [0, 0, 6],
      unterschenkel_l: [90, 0, 0], unterschenkel_r: [90, 0, 0],
    },
  },
  burpee: {
    lage: 'stehend',
    dauer: 900,
    hinweis: 'Hocke, Hände auf den Boden, in den Stütz und zurück, dann hochspringen.',
    start: {
      oberarm_l: [0, 0, 160], oberarm_r: [0, 0, -160],
      fuss_l: [30, 0, 0], fuss_r: [30, 0, 0],
    },
    ende: {
      becken: [40, 0, 0], brustkorb: [14, 0, 0],
      oberschenkel_l: [-150, 0, 14], oberschenkel_r: [-150, 0, -14],
      unterschenkel_l: [140, 0, 0], unterschenkel_r: [140, 0, 0],
      fuss_l: [-20, 0, 0], fuss_r: [-20, 0, 0],
      oberarm_l: [-80, 0, 8], oberarm_r: [-80, 0, -8],
    },
  },
};

/** Lage der Figur im Raum, je Ausgangsstellung. */
export const LAGEN: Record<string, { drehung: [number, number, number]; hoehe: number }> = {
  stehend: { drehung: [0, 0, 0], hoehe: 0 },
  liegend_rueck: { drehung: [-90, 0, 0], hoehe: -8.4 },
  liegend_bauch: { drehung: [90, 0, 0], hoehe: -8.4 },
  haengend: { drehung: [0, 0, 0], hoehe: 0 },
  sitzend: { drehung: [0, 0, 0], hoehe: -1.6 },
  stuetz: { drehung: [-72, 0, 0], hoehe: -6.2 },
};

/** Die Kippung bei Fortschritt t (0..1), oder die feste der Lage. */
export function neigungBei(bew: Bewegung, t: number): number {
  if (bew.neigung) return bew.neigung[0] + (bew.neigung[1] - bew.neigung[0]) * t;
  return LAGEN[bew.lage ?? 'stehend'].drehung[0];
}

export function bewegungFuer(muster: string | null | undefined): Bewegung | null {
  if (!muster) return null;
  return BEWEGUNGEN[muster] ?? null;
}
