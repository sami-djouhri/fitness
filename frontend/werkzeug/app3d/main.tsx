import { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import Koerpermodell, { type Faerbung } from '../../src/components/Koerpermodell';
import '../../src/styles/global.css';
import '../../src/styles/warm.css';

interface Daten {
  werte: Record<string, number>; faerbung: Faerbung; ausgewaehlt: string | null;
  gruppe?: string[];
  /** Breitenfaktoren aus `/api/body/masse` (seit 0.12.0 der App); fehlt bei älteren Fassungen. */
  figur?: Record<string, number>;
}

declare global {
  interface Window {
    figur?: (d: Daten) => void;
    Fitness?: { muskel: (id: string) => void; bereit: () => void };
  }
}

/** Die App gibt die Maße schon beim Laden mit (`#figur=<json>`), damit die Figur nur einmal entsteht. */
function figurAusAnker(): Record<string, number> | undefined {
  const m = /figur=([^&]*)/.exec(window.location.hash);
  if (!m) return undefined;
  try {
    return JSON.parse(decodeURIComponent(m[1]));
  } catch {
    return undefined;
  }
}

function Figur() {
  const [daten, setDaten] = useState<Daten>({
    werte: {}, faerbung: 'abdeckung', ausgewaehlt: null, figur: figurAusAnker(),
  });
  const [hoehe, setHoehe] = useState(window.innerHeight);
  useEffect(() => {
    window.figur = (d) => setDaten(d);
    const groesse = () => setHoehe(window.innerHeight);
    window.addEventListener('resize', groesse);
    return () => window.removeEventListener('resize', groesse);
  }, []);
  return (
    <Koerpermodell
      werte={daten.werte}
      faerbung={daten.faerbung}
      ausgewaehlt={daten.ausgewaehlt}
      hervorgehoben={daten.gruppe}
      onMuskelKlick={(id) => window.Fitness?.muskel(id)}
      hoehe={hoehe}
      figur={daten.figur ?? null}
      ohneLeiste
      // Erst melden, wenn wirklich etwas zu sehen ist. Vorher meldete die
      // Seite beim Start, und eine leere Fläche hielt den Rückfall der App
      // auf die flache Karte auf.
      onGezeichnet={() => window.Fitness?.bereit()}
    />
  );
}

createRoot(document.getElementById('wurzel')!).render(<Figur />);
