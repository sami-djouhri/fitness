import { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import Koerpermodell, { type Faerbung } from '../../src/components/Koerpermodell';
import '../../src/styles/global.css';
import '../../src/styles/warm.css';

interface Daten { werte: Record<string, number>; faerbung: Faerbung; ausgewaehlt: string | null }

declare global {
  interface Window {
    figur?: (d: Daten) => void;
    Fitness?: { muskel: (id: string) => void; bereit: () => void };
  }
}

function Figur() {
  const [daten, setDaten] = useState<Daten>({ werte: {}, faerbung: 'abdeckung', ausgewaehlt: null });
  const [hoehe, setHoehe] = useState(window.innerHeight);
  useEffect(() => {
    window.figur = (d) => setDaten(d);
    const groesse = () => setHoehe(window.innerHeight);
    window.addEventListener('resize', groesse);
    window.Fitness?.bereit();
    return () => window.removeEventListener('resize', groesse);
  }, []);
  return (
    <Koerpermodell
      werte={daten.werte}
      faerbung={daten.faerbung}
      ausgewaehlt={daten.ausgewaehlt}
      onMuskelKlick={(id) => window.Fitness?.muskel(id)}
      hoehe={hoehe}
      ohneLeiste
    />
  );
}

createRoot(document.getElementById('wurzel')!).render(<Figur />);
