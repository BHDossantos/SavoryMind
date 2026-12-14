/**
 * ProductTour — a click-through demo of the three steps on /come-funziona.
 *
 * Replaces the "Video demo in arrivo" placeholder: the site's CTAs promise
 * a demo, so visitors now get one they can click through right away, with
 * no sign-up. Booking tools that reviewers call "easy to set up" show the
 * product before asking for anything; this is our version of that.
 *
 * Every screen is a designed recreation with illustrative numbers, always
 * under the "Esempio dimostrativo" badge — never presented as a real
 * restaurant. The figures line up with the demo trattoria on
 * /case-studies (about €1.240/month found). Step 3 reuses CarlosCard so
 * the coaching plan looks exactly like the one on the homepage.
 *
 * When Bruno supplies the real video asset it can sit above or beside this.
 */
import { useState } from "react";
import CarlosCard from "./CarlosCard";

const STEPS = [
  { id: "upload", n: "1", label: "Carichi le vendite" },
  { id: "estimate", n: "2", label: "Vedi le perdite in euro" },
  { id: "coaching", n: "3", label: "Lo staff riceve il piano" },
];

const COLUMNS = ["Data", "Piatto", "Quantità", "Importo"];

const ESTIMATE = [
  { label: "Porzioni eccessive", low: "€480", high: "€640", width: "w-[45%]" },
  { label: "Sprechi alimentari", low: "€390", high: "€520", width: "w-[36%]" },
  { label: "Tempo dello staff", low: "€180", high: "€270", width: "w-[19%]" },
];

function DemoBadge() {
  return (
    <span className="text-[11px] font-bold uppercase tracking-wide bg-stone-100 text-stone-500 border border-stone-200 rounded-full px-2.5 py-1">
      Esempio dimostrativo
    </span>
  );
}

function UploadScreen() {
  return (
    <div className="bg-white rounded-3xl border border-stone-200 shadow-xl p-6 sm:p-7 max-w-md mx-auto">
      <div className="flex items-center justify-between gap-3">
        <p className="font-extrabold text-stone-900">Import vendite</p>
        <DemoBadge />
      </div>
      <div className="mt-5 rounded-2xl border-2 border-dashed border-brand-200 bg-brand-50 px-5 py-6 text-center">
        <p className="text-3xl" aria-hidden="true">📄</p>
        <p className="font-bold text-stone-900 mt-2">vendite_novembre.csv</p>
        <p className="text-sm text-stone-500">1.842 righe · caricato in 4 secondi</p>
      </div>
      <p className="text-[11px] font-bold uppercase tracking-widest text-stone-400 mt-5 mb-2">
        Colonne riconosciute da sole
      </p>
      <ul className="flex flex-wrap gap-2">
        {COLUMNS.map((c) => (
          <li key={c} className="text-[13px] font-semibold bg-green-50 text-green-800 border border-green-200 rounded-full px-3 py-1">
            ✓ {c}
          </li>
        ))}
      </ul>
      <p className="text-xs text-stone-400 mt-4">
        Nessun export? Rispondi alle 12 domande dell&rsquo;audit guidato e parti lo stesso.
      </p>
    </div>
  );
}

function EstimateScreen() {
  return (
    <div className="bg-white rounded-3xl border border-stone-200 shadow-xl p-6 sm:p-7 max-w-md mx-auto">
      <div className="flex items-center justify-between gap-3">
        <p className="font-extrabold text-stone-900">Stima delle perdite</p>
        <DemoBadge />
      </div>
      <p className="text-[11px] font-bold uppercase tracking-widest text-brand-700/70 mt-5">Stai perdendo circa</p>
      <p className="text-3xl font-extrabold tracking-tight text-stone-900 tabular-nums mt-1">
        €1.050 – €1.430 <span className="text-base font-semibold text-stone-500">al mese</span>
      </p>
      <ul className="mt-5 space-y-3">
        {ESTIMATE.map((e) => (
          <li key={e.label}>
            <div className="flex items-baseline justify-between gap-3">
              <span className="text-sm font-semibold text-stone-800">{e.label}</span>
              <span className="text-sm font-bold text-stone-900 tabular-nums">
                {e.low} – {e.high}
              </span>
            </div>
            <div className="mt-1.5 h-2 rounded-full bg-stone-100" aria-hidden="true">
              <div className={`h-2 rounded-full bg-brand-500 ${e.width}`} />
            </div>
          </li>
        ))}
      </ul>
      <p className="text-xs text-stone-400 mt-4">Ogni cifra è spiegata: vedi sempre da dove viene.</p>
    </div>
  );
}

export default function ProductTour() {
  const [active, setActive] = useState(0);
  const step = STEPS[active];

  const onKeyDown = (e) => {
    if (e.key === "ArrowRight") setActive((i) => (i + 1) % STEPS.length);
    if (e.key === "ArrowLeft") setActive((i) => (i - 1 + STEPS.length) % STEPS.length);
  };

  return (
    <div className="rounded-3xl bg-gradient-to-br from-stone-900 to-stone-800 border border-stone-700 shadow-2xl px-4 py-6 sm:px-8 sm:py-8">
      <p className="text-center text-white text-xl font-extrabold">Prova la demo interattiva</p>
      <p className="text-center text-stone-400 text-base mt-1">
        Tre passaggi, dall&rsquo;export vendite al primo piano di coaching. Nessuna registrazione.
      </p>

      <div
        role="tablist"
        aria-label="Passaggi della demo"
        onKeyDown={onKeyDown}
        className="mt-6 grid grid-cols-1 sm:grid-cols-3 gap-2"
      >
        {STEPS.map((s, i) => {
          const selected = i === active;
          return (
            <button
              key={s.id}
              type="button"
              role="tab"
              id={`tour-tab-${s.id}`}
              aria-selected={selected}
              aria-controls={`tour-panel-${s.id}`}
              tabIndex={selected ? 0 : -1}
              onClick={() => setActive(i)}
              className={`flex items-center gap-2.5 rounded-2xl px-4 py-3 text-left text-[15px] font-bold transition-colors ${
                selected ? "bg-brand-600 text-white" : "bg-white/5 text-stone-300 hover:bg-white/10"
              }`}
            >
              <span
                className={`inline-flex w-7 h-7 flex-shrink-0 items-center justify-center rounded-lg text-sm font-extrabold ${
                  selected ? "bg-white text-brand-700" : "bg-white/10 text-white"
                }`}
              >
                {s.n}
              </span>
              {s.label}
            </button>
          );
        })}
      </div>

      <div
        role="tabpanel"
        id={`tour-panel-${step.id}`}
        aria-labelledby={`tour-tab-${step.id}`}
        className="mt-6"
      >
        {step.id === "upload" && <UploadScreen />}
        {step.id === "estimate" && <EstimateScreen />}
        {step.id === "coaching" && <CarlosCard lang="it" showCaption={false} />}
      </div>

      <div className="mt-6 flex items-center justify-center gap-3">
        <button
          type="button"
          onClick={() => setActive((i) => i - 1)}
          disabled={active === 0}
          className="px-4 py-2 rounded-xl text-sm font-bold text-stone-300 hover:text-white disabled:opacity-30 transition-colors"
        >
          ← Indietro
        </button>
        <button
          type="button"
          onClick={() => setActive((i) => i + 1)}
          disabled={active === STEPS.length - 1}
          className="px-5 py-2 rounded-xl text-sm font-bold bg-white text-stone-900 hover:bg-stone-100 disabled:opacity-30 transition-colors"
        >
          Avanti →
        </button>
      </div>
    </div>
  );
}
