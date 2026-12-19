import { useEffect, useState } from 'react';
import { api } from '../api';
import ProgressChart from './ProgressChart';

interface Massdefinition { id: string; name: string; anleitung: string; seite: string; bereich: string }
interface MassStand { wert_cm: number; datum: string; vorher_cm: number | null; vorher_datum: string | null }
interface Koerpermasse {
  allgemein: string; definitionen: Massdefinition[]; aktuell: Record<string, MassStand>;
  figur: Record<string, number>;
}

const cm = (v: number) => `${v.toLocaleString('de-DE', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} cm`;
const lies = (s: string | undefined) => {
  const v = parseFloat((s ?? '').replace(',', '.'));
  return Number.isFinite(v) && v >= 10 && v <= 250 ? v : null;
};

/** `onFigur`: die Faktoren für das Körpermodell, nach dem Laden und nach jedem Durchgang. */
export default function KoerpermasseBereich({ onFigur }: { onFigur?: (f: Record<string, number>) => void } = {}) {
  const [daten, setDaten] = useState<Koerpermasse | null>(null);
  const [fehler, setFehler] = useState<string | null>(null);
  // null = kein Durchgang, -1 = Einleitung, 0..n-1 = Mass, n = Abschluss
  const [schritt, setSchritt] = useState<number | null>(null);
  const [eingaben, setEingaben] = useState<Record<string, string>>({});
  const [speichert, setSpeichert] = useState(false);
  const [offen, setOffen] = useState<string | null>(null);
  const [verlauf, setVerlauf] = useState<{ datum: string; wert_cm: number }[] | null>(null);

  useEffect(() => {
    if (!offen) { setVerlauf(null); return; }
    let gilt = true;
    setVerlauf(null);
    api.get<{ datum: string; wert_cm: number }[]>(`/body/masse/verlauf?mass=${encodeURIComponent(offen)}`)
      .then((v) => { if (gilt) setVerlauf(v); })
      .catch((e) => { if (gilt) setFehler(String(e)); });
    return () => { gilt = false; };
  }, [offen, daten]);

  useEffect(() => {
    api.get<Koerpermasse>('/body/masse').then(setDaten).catch((e) => setFehler(String(e)));
  }, []);
  useEffect(() => { if (daten) onFigur?.(daten.figur ?? {}); }, [daten, onFigur]);

  if (fehler) return <div className="card mb-16"><h3>Maße</h3><p className="warnung">{fehler}</p></div>;
  if (!daten) return null;

  const defs = daten.definitionen;
  const gueltig = Object.fromEntries(
    Object.entries(eingaben).map(([k, v]) => [k, lies(v)]).filter(([, v]) => v !== null),
  ) as Record<string, number>;

  async function speichern() {
    setSpeichert(true);
    try {
      const heute = new Date().toLocaleDateString('sv-SE');
      setDaten(await api.put<Koerpermasse>('/body/masse', { datum: heute, werte: gueltig }));
      setSchritt(null);
      setEingaben({});
    } catch (e) {
      setFehler(String(e));
    } finally {
      setSpeichert(false);
    }
  }

  if (schritt !== null) {
    const ende = schritt >= defs.length;
    const d = !ende && schritt >= 0 ? defs[schritt] : null;
    const text = d ? eingaben[d.id] ?? '' : '';
    return (
      <div className="card mb-16">
        <h3>
          {schritt < 0 ? 'Maße nehmen' : ende ? 'Fertig' : `${schritt + 1}/${defs.length} · ${d!.name}`}
        </h3>
        {schritt < 0 && <p>{daten.allgemein} Du brauchst ein Maßband. Jedes Maß lässt sich überspringen.</p>}
        {d && (
          <>
            <p>{d.anleitung}</p>
            <input
              type="number" inputMode="decimal" step="0.1" autoFocus
              value={text}
              placeholder={daten.aktuell[d.id] ? `zuletzt ${cm(daten.aktuell[d.id].wert_cm)}` : 'cm'}
              onChange={(e) => setEingaben({ ...eingaben, [d.id]: e.target.value })}
              onKeyDown={(e) => { if (e.key === 'Enter') setSchritt(schritt + 1); }}
            />
            {text && lies(text) === null && <p className="warnung klein">Zwischen 10 und 250 cm</p>}
          </>
        )}
        {ende && <p>{Object.keys(gueltig).length ? `${Object.keys(gueltig).length} Maße werden gespeichert.` : 'Nichts eingetragen.'}</p>}
        <div className="flex-between" style={{ marginTop: 12 }}>
          <div>
            {schritt > 0 && <button className="btn-sm" onClick={() => setSchritt(schritt - 1)}>Zurück</button>}{' '}
            <button className="btn-sm" onClick={() => { setSchritt(null); setEingaben({}); }}>Abbrechen</button>
          </div>
          {ende ? (
            <button className="btn-primary" disabled={speichert || !Object.keys(gueltig).length} onClick={speichern}>Speichern</button>
          ) : (
            <button className="btn-primary" onClick={() => setSchritt(schritt + 1)}>
              {schritt < 0 ? 'Los' : text ? 'Weiter' : 'Überspringen'}
            </button>
          )}
        </div>
      </div>
    );
  }

  const gemessen = defs.filter((d) => daten.aktuell[d.id]);
  return (
    <div className="card mb-16">
      <div className="flex-between">
        <h3>Maße</h3>
        <button className="btn-primary btn-sm" onClick={() => setSchritt(-1)}>
          {gemessen.length ? 'Neu messen' : 'Jetzt messen'}
        </button>
      </div>
      {!gemessen.length && <p className="gedaempft">Noch nichts gemessen. Ein Durchgang dauert etwa fünf Minuten.</p>}
      {gemessen.map((d) => {
        const a = daten.aktuell[d.id];
        const diff = a.vorher_cm != null ? a.wert_cm - a.vorher_cm : null;
        return (
          <div key={d.id}>
          <div className="flex-between" role="button" tabIndex={0} style={{ cursor: 'pointer', minHeight: 36 }}
               aria-expanded={offen === d.id}
               onClick={() => setOffen(offen === d.id ? null : d.id)}
               onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setOffen(offen === d.id ? null : d.id); } }}>
            <span>{offen === d.id ? '▾' : '▸'} {d.name}</span>
            <span>
              {cm(a.wert_cm)}
              {diff != null && (
                <span className="klein gedaempft"> {diff >= 0 ? '+' : '−'}{Math.abs(diff).toLocaleString('de-DE', { maximumFractionDigits: 1 })}</span>
              )}
            </span>
          </div>
          {offen === d.id && (
            verlauf === null ? <p className="klein gedaempft">Lädt …</p>
            : verlauf.length < 2 ? <p className="klein gedaempft">Für eine Kurve braucht es mindestens zwei Messungen.</p>
            : <ProgressChart data={verlauf} xKey="datum" hoehe={180} lines={[{ key: 'wert_cm', color: 'var(--primary)', name: `${d.name} (cm)` }]} />
          )}
          </div>
        );
      })}
    </div>
  );
}
