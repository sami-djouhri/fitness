import { useEffect, useState } from 'react';
import { api } from '../api';
import ProgressChart from './ProgressChart';

type Seite = 'links' | 'rechts';
interface Seitenuebung {
  exercise_id: number; name: string; einheit: 'kg' | 'wdh' | 's';
  links: number; rechts: number; abstand_prozent: number;
  schwache_seite: Seite | null;
  verlauf: { datum: string; links: number; rechts: number }[];
}
interface Seitenstand { wochen: number; gleich_bis_prozent: number; tendenz: Seite | null; uebungen: Seitenuebung[] }

const EINHEIT: Record<string, string> = { kg: 'kg 1RM', wdh: 'Wdh', s: 's' };
const zahl = (v: number) => v.toLocaleString('de-DE', { maximumFractionDigits: 1 });

export default function Seitenvergleich() {
  const [stand, setStand] = useState<Seitenstand | null>(null);
  const [offen, setOffen] = useState<number | null>(null);

  useEffect(() => {
    api.get<Seitenstand>('/analyse/seiten').then(setStand).catch(() => setStand(null));
  }, []);

  if (!stand) return null;
  return (
    <div className="card mb-16">
      <h3>Links und rechts</h3>
      {!stand.uebungen.length ? (
        <p className="gedaempft">
          Noch kein Vergleich. Einseitige Übungen werden im Training je Seite angelegt,
          die schwächere Seite zuerst. Sobald beide Seiten erfasst sind, steht der Abstand hier.
        </p>
      ) : (
        <>
          <p className="klein gedaempft">
            Bestwert je Seite der letzten {stand.wochen} Wochen. Unter {zahl(stand.gleich_bis_prozent)} % Abstand gelten beide als gleich.
            {stand.tendenz && <> Insgesamt ist <strong>{stand.tendenz}</strong> öfter die schwächere Seite.</>}
          </p>
          {stand.uebungen.map((u) => (
            <div key={u.exercise_id}>
              <div className="flex-between" role="button" tabIndex={0} style={{ cursor: 'pointer', minHeight: 44, padding: '4px 0' }}
                   aria-expanded={offen === u.exercise_id}
                   onClick={() => setOffen(offen === u.exercise_id ? null : u.exercise_id)}
                   onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setOffen(offen === u.exercise_id ? null : u.exercise_id); } }}>
                <span>{offen === u.exercise_id ? '▾' : '▸'} {u.name}</span>
                <span style={{ textAlign: 'right', whiteSpace: 'nowrap', marginLeft: 8 }}>
                  L {zahl(u.links)} · R {zahl(u.rechts)} <span className="klein gedaempft">{EINHEIT[u.einheit]}</span>
                  <br />
                  <span className={u.schwache_seite ? 'klein warnung' : 'klein gedaempft'}>
                    {u.schwache_seite ? `${u.schwache_seite} ${zahl(u.abstand_prozent)} % schwächer` : 'gleich'}
                  </span>
                </span>
              </div>
              {offen === u.exercise_id && (
                u.verlauf.length < 2
                  ? <p className="klein gedaempft">Für eine Kurve braucht es zwei Trainings mit beiden Seiten.</p>
                  : <ProgressChart data={u.verlauf} xKey="datum" hoehe={180} lines={[
                      { key: 'links', color: 'var(--primary)', name: `Links (${EINHEIT[u.einheit]})` },
                      { key: 'rechts', color: 'var(--warning)', name: `Rechts (${EINHEIT[u.einheit]})` },
                    ]} />
              )}
            </div>
          ))}
        </>
      )}
    </div>
  );
}
