import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import Uebungsbild from '../components/Uebungsbild';
import { api } from '../api';
import type { Exercise, Geraet, RecommendationsResponse, ExerciseRecommendation } from '../types';

const CATEGORIES = ['Brust', 'Rücken', 'Schultern', 'Arme', 'Beine', 'Rumpf', 'Cardio', 'Dehnung', 'Mobilität'];
const OHNE_GERAET = '_ohne';
const EQUIPMENT = ['Langhantel', 'Kurzhantel', 'Kabelzug', 'Maschine', 'Körpergewicht', 'Band', 'Kettlebell'];

export default function ExercisesPage() {
  const navigate = useNavigate();
  const [exercises, setExercises] = useState<Exercise[]>([]);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [recs, setRecs] = useState<ExerciseRecommendation[]>([]);
  // Standard: nur, was mit der eingetragenen Ausrüstung geht. Der Rest ist
  // einen Tipp entfernt und wird gezählt, damit nichts still fehlt.
  const [nurMachbar, setNurMachbar] = useState(true);
  const [geraete, setGeraete] = useState<Geraet[]>([]);
  const [braucht, setBraucht] = useState<string[]>([]);
  // Filter nach Gerät: '' alle, OHNE_GERAET nur ohne Gerät, sonst eine Gerätekennung.
  // Geht über ``benoetigt``, nicht über ``equipment`` (das kennt nur sieben Kategorien
  // und führt Medizinball, Dip-Barren und Klimmzugstange unter Körpergewicht).
  const [geraetFilter, setGeraetFilter] = useState('');

  useEffect(() => {
    api.get<RecommendationsResponse>('/progress/recommendations')
      .then(r => setRecs(r.recommendations))
      .catch(() => {});
  }, []);

  useEffect(() => {
    api.get<Geraet[]>('/profil/geraete').then(setGeraete).catch(() => {});
  }, []);

  useEffect(() => { load(); }, [search, category]);

  async function load() {
    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (category) params.set('category', category);
    params.set('limit', '500');
    const data = await api.get<Exercise[]>(`/exercises?${params}`);
    setExercises(data);
  }

  function brauchtUmschalten(id: string) {
    setBraucht((b) => (b.includes(id) ? b.filter((x) => x !== id) : [...b, id]));
  }

  async function handleCreate(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    await api.post('/exercises', {
      name: fd.get('name'),
      category: fd.get('category'),
      equipment: fd.get('equipment'),
      is_compound: fd.get('is_compound') === 'on',
      primary_muscles: (fd.get('muscles') as string).split(',').map(s => s.trim()).filter(Boolean),
      benoetigt: braucht,
    });
    setBraucht([]);
    setShowForm(false);
    load();
  }

  // Build recommended exercise ID set
  const recIds = new Set(recs.map(r => r.exercise_id));
  const recMap = new Map(recs.map(r => [r.exercise_id, r]));

  // Nur Geräte anbieten, die im Katalog vorkommen; die Liste kennt nur wählbare
  // Geräte, Boden, Wand und Stuhl zählen also als "ohne Gerät".
  const waehlbar = new Map(geraete.map((g) => [g.id, g]));
  const anzahl = new Map<string, number>();
  for (const e of exercises) {
    for (const g of new Set(e.benoetigt ?? [])) if (waehlbar.has(g)) anzahl.set(g, (anzahl.get(g) ?? 0) + 1);
  }
  const ohneGeraet = (e: Exercise) => !(e.benoetigt ?? []).some((g) => waehlbar.has(g));
  const gruppen = new Map<string, Geraet[]>();
  for (const g of geraete) {
    if (!anzahl.has(g.id)) continue;
    gruppen.set(g.gruppe, [...(gruppen.get(g.gruppe) ?? []), g]);
  }
  const gefiltert = !geraetFilter ? exercises
    : geraetFilter === OHNE_GERAET ? exercises.filter(ohneGeraet)
    : exercises.filter((e) => (e.benoetigt ?? []).includes(geraetFilter));

  // Sort: recommended first, then active (is_selected), then deactivated
  const nichtMachbar = gefiltert.filter((e) => e.machbar === false).length;
  const sichtbar = nurMachbar ? gefiltert.filter((e) => e.machbar !== false) : gefiltert;
  const sortedExercises = [...sichtbar].sort((a, b) => {
    const aRec = recIds.has(a.id) ? 0 : 1;
    const bRec = recIds.has(b.id) ? 0 : 1;
    if (aRec !== bRec) return aRec - bRec;
    const aActive = a.is_selected !== false ? 0 : 1;
    const bActive = b.is_selected !== false ? 0 : 1;
    if (aActive !== bActive) return aActive - bActive;
    return (a.machbar === false ? 1 : 0) - (b.machbar === false ? 1 : 0);
  });

  return (
    <div className="page fade-in">
      <div className="flex-between mb-16">
        <h1>Übungen</h1>
        <button className="btn-primary btn-sm" onClick={() => setShowForm(!showForm)}>
          {showForm ? 'Abbrechen' : '+ Neu'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="card mb-16">
          <div className="form-group">
            <label>Name</label>
            <input name="name" required />
          </div>
          <div className="row">
            <div className="form-group">
              <label>Kategorie</label>
              <select name="category" required>
                {CATEGORIES.map(c => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label>Equipment</label>
              <select name="equipment" required>
                {EQUIPMENT.map(e => <option key={e} value={e}>{e}</option>)}
              </select>
            </div>
          </div>
          <div className="form-group">
            <label>Braucht</label>
            <div className="braucht-wahl">
              {geraete.map((g) => (
                <label key={g.id} className={`geraet ${braucht.includes(g.id) ? 'hat' : ''}`}>
                  <input type="checkbox" checked={braucht.includes(g.id)} onChange={() => brauchtUmschalten(g.id)} />
                  <span className="geraet-haken" aria-hidden="true" />
                  <span className="geraet-name">{g.name}</span>
                </label>
              ))}
            </div>
            <div className="klein gedaempft">Nichts angehakt heißt: geht ohne Gerät.</div>
          </div>
          <div className="form-group">
            <label>Muskeln (kommagetrennt)</label>
            <input name="muscles" placeholder="z.B. Brust, Trizeps" />
          </div>
          <div className="form-group">
            <label>
              <input type="checkbox" name="is_compound" style={{ width: 'auto', marginRight: 8 }} />
              Compound-Übung
            </label>
          </div>
          <button type="submit" className="btn-primary" style={{ width: '100%' }}>Erstellen</button>
        </form>
      )}

      <input
        placeholder="Suchen..."
        value={search}
        onChange={e => setSearch(e.target.value)}
        className="mb-8"
      />

      <div className="geraete-schalter">
        <button
          className={nurMachbar ? 'btn-primary btn-sm' : 'btn-secondary btn-sm'}
          aria-pressed={nurMachbar}
          onClick={() => setNurMachbar(true)}
        >
          Mit meinen Geräten
        </button>
        <button
          className={!nurMachbar ? 'btn-primary btn-sm' : 'btn-secondary btn-sm'}
          aria-pressed={!nurMachbar}
          onClick={() => setNurMachbar(false)}
        >
          Alle{nichtMachbar > 0 ? ` (+${nichtMachbar})` : ''}
        </button>
        <Link className="klein" to="/profil">Geräte ändern</Link>
      </div>

      <select
        aria-label="Nach Gerät filtern"
        value={geraetFilter}
        onChange={(e) => setGeraetFilter(e.target.value)}
        className="mb-8"
      >
        <option value="">Jedes Gerät</option>
        <option value={OHNE_GERAET}>Ohne Gerät ({exercises.filter(ohneGeraet).length})</option>
        {[...gruppen].map(([gruppe, liste]) => (
          <optgroup key={gruppe} label={gruppe}>
            {liste.map((g) => (
              <option key={g.id} value={g.id}>{g.name} ({anzahl.get(g.id)})</option>
            ))}
          </optgroup>
        ))}
      </select>

      <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap', marginBottom: 12 }}>
        <button
          className={!category ? 'btn-primary btn-sm' : 'btn-secondary btn-sm'}
          onClick={() => setCategory('')}
        >
          Alle
        </button>
        {CATEGORIES.map(c => (
          <button
            key={c}
            className={c === category ? 'btn-primary btn-sm' : 'btn-secondary btn-sm'}
            onClick={() => setCategory(c)}
          >
            {c}
          </button>
        ))}
      </div>

      {sortedExercises.map(ex => {
        const isRecommended = recIds.has(ex.id);
        const rec = recMap.get(ex.id);
        const isDeactivated = ex.is_selected === false;

        return (
          <div
            key={ex.id}
            className={`uebung-zeile${isRecommended ? ' empfohlen' : ''}`}
            onClick={() => navigate(`/exercises/${ex.id}`)}
            style={{ opacity: isDeactivated ? 0.5 : 1 }}
          >
            <Uebungsbild bild={ex.animation} groesse={72} />
            <div className="uebung-zeile-text">
              <strong>{ex.name}</strong>
              {isRecommended && rec && (
                <div className="uebung-zeile-grund">{rec.reason}</div>
              )}
              <div className="uebung-zeile-meta">
                <span>{ex.category}</span>
                <span>{ex.geraet || ex.equipment}</span>
                {ex.is_compound && <span className="grund">Grundübung</span>}
              </div>
              {ex.machbar === false && ex.fehlt_namen.length > 0 && (
                <div className="fehlt-hinweis">fehlt: {ex.fehlt_namen.join(', ')}</div>
              )}
            </div>
          </div>
        );
      })}
      {sortedExercises.length === 0 && <div className="empty">Keine Übungen gefunden</div>}
    </div>
  );
}
