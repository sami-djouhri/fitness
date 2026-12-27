import { useEffect, useRef, useState } from 'react';
import type { Uebungsbild as Bild } from '../types';

/**
 * Die Übung als kurze Schleife der 3D-Figur: ein Bildstreifen, per CSS hin
 * und zurück abgespielt (werkzeug/uebungsbilder, Stil `.uebungsbild` in
 * warm.css). Kein three.js, kein WebGL: in einer Liste mit zweihundert
 * Zeilen wäre ein Modell je Zeile nicht zu machen.
 *
 * Geladen und bewegt wird erst, wenn das Bild ins Blickfeld kommt. Sonst
 * holte die Übungsliste beim Öffnen alle Streifen auf einmal, und jede
 * unsichtbare Zeile liefe als Animation mit.
 */
export default function Uebungsbild({ bild, groesse, still = false, className = '' }: {
  bild: Bild | null | undefined;
  /** Kantenlänge in CSS-Pixeln; ohne Angabe füllt das Bild die Breite. */
  groesse?: number;
  still?: boolean;
  className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [sichtbar, setSichtbar] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el || !bild) return;
    if (typeof IntersectionObserver === 'undefined') { setSichtbar(true); return; }
    const beobachter = new IntersectionObserver(
      ([eintrag]) => setSichtbar(eintrag.isIntersecting), { rootMargin: '120px' });
    beobachter.observe(el);
    return () => beobachter.disconnect();
  }, [bild]);

  const stil: React.CSSProperties = groesse ? { width: groesse, height: groesse, flexShrink: 0 } : { width: '100%' };
  if (!bild) return <div ref={ref} className={`uebungsbild leer-bild ${className}`} style={stil} aria-hidden />;

  return (
    <div
      ref={ref}
      role="img"
      aria-label="Bewegungsablauf der Übung"
      className={`uebungsbild ${still || !sichtbar ? 'still' : ''} ${className}`}
      style={{
        ...stil,
        backgroundImage: sichtbar ? `url(${bild.url})` : undefined,
        ['--rahmen' as string]: bild.rahmen,
        ['--dauer' as string]: `${bild.dauer_ms / 2}ms`,
        animationTimingFunction: `steps(${bild.rahmen - 1})`,
        // Angehalten zeigt das Bild die Mitte der Bewegung, nicht den Stand.
        backgroundPosition: still ? '50% 0' : undefined,
      }}
    />
  );
}
