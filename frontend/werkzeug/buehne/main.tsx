/**
 * Probebühne für das Körpermodell: rendert die Figur mit erfundenen Werten,
 * ohne Dienst und ohne echte Daten. Parameter über die Adresszeile:
 *   ?faerbung=frische|abdeckung  &muster=<bewegungsmuster>  &dreh=<grad>
 *   &neigung=<grad>  &phase=<0..1>
 *
 * Streifenmodus (?streifen=<bilder>&groesse=<px>): stellt
 * ``window.streifenRendern`` bereit, das werkzeug/uebungsbilder/rendern.mjs
 * je Übung aufruft und das den Streifen als WebP-Data-URL zurückgibt.
 */
import { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import Koerpermodell from '../../src/components/Koerpermodell';
import { dargestellteMuskeln } from '../../src/koerper/muskelformen';
import '../../src/styles/global.css';
import '../../src/styles/warm.css';

const q = new URLSearchParams(location.search);
const faerbung = (q.get('faerbung') ?? 'frische') as 'frische' | 'abdeckung';
const streifen = Number(q.get('streifen') ?? 0);
const groesse = Number(q.get('groesse') ?? 256);

let werte: Record<string, number> = {};
if (q.get('werte')) {
  werte = JSON.parse(q.get('werte')!);
} else {
  let i = 0;
  for (const id of dargestellteMuskeln()) {
    // Feste Pseudowerte, damit zwei Läufe dasselbe Bild ergeben.
    werte[id] = ((i * 37) % 100) / 100;
    i++;
  }
}

const zweiRahmen = () => new Promise<void>((r) => requestAnimationFrame(() => requestAnimationFrame(() => r())));

interface Auftrag { muster: string; werte: Record<string, number>; dreh: number; neigung: number }

declare global {
  interface Window { streifenRendern?: (a: Auftrag) => Promise<string> }
}

/**
 * Bleibt für alle Streifen offen: ``window.streifenRendern`` setzt Muster,
 * Werte und Blick und gibt den fertigen Streifen zurück. Je Streifen eine
 * neue Seite kostete jedes Mal Haut, Shader und Aufbau neu.
 */
function Streifen() {
  const [phase, setPhase] = useState(0);
  const [auftrag, setAuftrag] = useState<Auftrag>({
    muster: q.get('muster') ?? 'beugen_knie', werte,
    dreh: Number(q.get('dreh') ?? 30), neigung: Number(q.get('neigung') ?? 3),
  });
  useEffect(() => {
    window.streifenRendern = async (a: Auftrag) => {
      const buehne = document.querySelector<HTMLElement>('.koerpermodell-buehne');
      while (buehne?.dataset.bereit !== '1') await zweiRahmen();
      setAuftrag(a);
      setPhase(0);
      await zweiRahmen();
      const quelle = buehne!.querySelector('canvas')!;
      const blatt = document.createElement('canvas');
      blatt.width = groesse * streifen;
      blatt.height = groesse;
      const k = blatt.getContext('2d')!;
      for (let i = 0; i < streifen; i++) {
        setPhase(i / (streifen - 1));
        await zweiRahmen();
        k.drawImage(quelle, i * groesse, 0, groesse, groesse);
      }
      return blatt.toDataURL('image/webp', 0.86);
    };
  }, []);
  return (
    <div style={{ width: groesse }}>
      <Koerpermodell werte={auftrag.werte} faerbung="abdeckung" muster={auftrag.muster} hoehe={groesse}
        startDrehung={auftrag.dreh} startNeigung={auftrag.neigung} phase={phase} nurBuehne />
    </div>
  );
}

declare global {
  interface Window { karte?: unknown; karteFehler?: string }
}

// Kartenmodus (?karte=1): keine React-Bühne, nur die flache Karte für die App.
if (q.get('karte')) {
  import('./karte').then((m) => m.karteRendern(Number(q.get('breite') ?? 360), Number(q.get('hoehe') ?? 720)))
    .then((k) => { window.karte = k; })
    .catch((e) => { window.karteFehler = String(e?.stack ?? e); });
} else createRoot(document.getElementById('wurzel')!).render(
  streifen > 0 ? <Streifen /> : (
    <Koerpermodell werte={werte} faerbung={faerbung} muster={q.get('muster')} hoehe={640}
      startDrehung={Number(q.get('dreh') ?? 0)} startNeigung={Number(q.get('neigung') ?? 3)}
      phase={q.get('phase') === null ? null : Number(q.get('phase'))} />
  ),
);
