/**
 * CommissionCalculator — "what do booking commissions cost you today?"
 *
 * Restaurant owners who left commission-based booking platforms say the
 * per-diner fee is what pushed them out, so we let them do the sum with
 * their own invoice: today's cost vs the SavoryMind plan.
 *
 * Honest by design:
 *  - the SavoryMind side is the WORST case: we assume every one of those
 *    diners came through SavoryMind, so each table pays the per-party fee;
 *  - if SavoryMind comes out more expensive with the numbers entered, we
 *    say so plainly instead of hiding it;
 *  - no competitor is named and no competitor price is asserted — the
 *    visitor types the fee from their own invoice (the starting values are
 *    labelled as an example).
 *
 * Plan price and per-party fee come from PricingTiers, so the numbers can
 * never drift from the pricing card. Pure client-side maths: nothing is
 * sent anywhere and nothing is saved.
 */
import { useState } from "react";
import { fmtEur } from "../restaurant/LossReveal";
import { TIERS, PER_PARTY_FEE } from "./PricingTiers";

const DEFAULTS = { covers: "400", fee: "2", party: "2,5", platformMonthly: "0" };

const STRINGS = {
  it: {
    eyebrow: "Confronto commissioni",
    title: "Quanto ti costano oggi le commissioni sulle prenotazioni?",
    intro:
      "Prendi l'ultima fattura della tua piattaforma di prenotazione e inserisci i tuoi numeri. Il calcolo resta sul tuo schermo: non salviamo nulla.",
    fields: {
      covers: { label: "Coperti al mese prenotati dalla piattaforma", hint: "Persone, non tavoli." },
      fee: { label: "Commissione per coperto (€)", hint: "La cifra per persona che trovi in fattura." },
      party: { label: "Persone per tavolo, in media", hint: "Di solito tra 2 e 3." },
      platformMonthly: { label: "Canone mensile della piattaforma (€)", hint: "0 se non paghi un canone." },
    },
    example: "Valori di esempio: sostituiscili con quelli della tua fattura.",
    today: "Oggi paghi",
    withUs: "Con SavoryMind, nel caso peggiore",
    perMonth: "al mese",
    breakdown: (plan, tables, fee) =>
      `Piano €${plan} + €${fee} × ${tables} tavoli, come se tutti questi clienti arrivassero da SavoryMind. I clienti che prenotano dal tuo sito, da Google o da Instagram costano €0.`,
    save: (m, y) => `Risparmi circa ${m} al mese, ${y} l'anno.`,
    more: (m) =>
      `Con questi numeri SavoryMind costa ${m} in più al mese. In cambio hai anche perdite e sprechi, menu e margini e il report settimanale, inclusi nel piano.`,
    even: "Con questi numeri il costo è lo stesso, e in più hai perdite, menu e margini inclusi nel piano.",
    invalid: "Inserisci numeri validi per vedere il confronto.",
  },
  en: {
    eyebrow: "Commission check",
    title: "What do booking commissions cost you today?",
    intro:
      "Grab your booking platform's latest invoice and enter your own numbers. The maths stays on your screen: nothing is saved.",
    fields: {
      covers: { label: "Diners per month booked through the platform", hint: "People, not tables." },
      fee: { label: "Commission per diner (€)", hint: "The per-person amount on your invoice." },
      party: { label: "Average people per table", hint: "Usually between 2 and 3." },
      platformMonthly: { label: "Platform monthly fee (€)", hint: "0 if you pay no monthly fee." },
    },
    example: "Example values: replace them with the numbers on your invoice.",
    today: "Today you pay",
    withUs: "With SavoryMind, worst case",
    perMonth: "per month",
    breakdown: (plan, tables, fee) =>
      `Plan €${plan} + €${fee} × ${tables} tables, as if every one of these diners came through SavoryMind. Diners who book from your website, Google or Instagram cost €0.`,
    save: (m, y) => `You save about ${m} a month, ${y} a year.`,
    more: (m) =>
      `With these numbers SavoryMind costs ${m} more per month. In return you also get losses and waste, menu and margins and the weekly report, included in the plan.`,
    even: "With these numbers the cost is the same, and you also get losses, menu and margins included in the plan.",
    invalid: "Enter valid numbers to see the comparison.",
  },
};

const ORDER = ["covers", "fee", "party", "platformMonthly"];

function toNumber(raw) {
  const s = (raw ?? "").toString().replace(",", ".").trim();
  if (s === "") return 0;
  const n = Number(s);
  return Number.isFinite(n) && n >= 0 ? n : NaN;
}

export function compareCosts({ covers, fee, party, platformMonthly }) {
  const plan = TIERS[0].monthly;
  const partySize = party >= 1 ? party : 1;
  const tables = Math.ceil(covers / partySize);
  const today = platformMonthly + covers * fee;
  const withUs = plan + PER_PARTY_FEE * tables;
  return { plan, tables, today, withUs, diff: today - withUs };
}

export default function CommissionCalculator({ lang = "it" }) {
  const s = STRINGS[lang] || STRINGS.it;
  const [vals, setVals] = useState(DEFAULTS);
  const set = (k, v) => setVals((p) => ({ ...p, [k]: v }));

  const nums = {
    covers: toNumber(vals.covers),
    fee: toNumber(vals.fee),
    party: toNumber(vals.party),
    platformMonthly: toNumber(vals.platformMonthly),
  };
  const valid = Object.values(nums).every((n) => !Number.isNaN(n));
  const r = valid ? compareCosts(nums) : null;
  const eur = (n) => fmtEur(n, lang);

  return (
    <div className="rounded-3xl border border-stone-200 bg-white shadow-sm p-6 sm:p-8">
      <p className="text-sm font-bold uppercase tracking-widest text-brand-600">{s.eyebrow}</p>
      <h2 className="font-serif text-2xl md:text-3xl font-bold text-stone-900 mt-2 leading-snug">{s.title}</h2>
      <p className="text-base text-stone-600 leading-relaxed mt-3">{s.intro}</p>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-5 mt-6">
        {ORDER.map((key) => {
          const f = s.fields[key];
          const id = `commission-${key}`;
          return (
            <div key={key}>
              <label htmlFor={id} className="block text-sm font-semibold text-stone-700 mb-1">
                {f.label}
              </label>
              <input
                id={id}
                type="text"
                inputMode="decimal"
                value={vals[key]}
                onChange={(e) => set(key, e.target.value)}
                className="w-full border border-stone-200 rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand-400"
              />
              <p className="text-xs text-stone-400 mt-1">{f.hint}</p>
            </div>
          );
        })}
      </div>
      <p className="text-xs text-stone-400 mt-3">{s.example}</p>

      {r ? (
        <div className="mt-6" aria-live="polite">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="bg-stone-50 border border-stone-200 rounded-2xl px-5 py-4">
              <p className="text-sm font-semibold text-stone-500">{s.today}</p>
              <p className="text-2xl md:text-3xl font-extrabold text-stone-900 tabular-nums mt-1">
                {eur(r.today)} <span className="text-base font-bold text-stone-500">{s.perMonth}</span>
              </p>
            </div>
            <div className="bg-brand-50 border border-brand-200 rounded-2xl px-5 py-4">
              <p className="text-sm font-semibold text-brand-700/80">{s.withUs}</p>
              <p className="text-2xl md:text-3xl font-extrabold text-brand-700 tabular-nums mt-1">
                {eur(r.withUs)} <span className="text-base font-bold text-brand-600/70">{s.perMonth}</span>
              </p>
            </div>
          </div>
          <p className="text-xs text-stone-500 leading-relaxed mt-3">
            {s.breakdown(r.plan, r.tables, PER_PARTY_FEE)}
          </p>
          <p className="text-base font-bold text-stone-900 mt-4">
            {r.diff > 0 ? s.save(eur(r.diff), eur(r.diff * 12)) : r.diff < 0 ? s.more(eur(-r.diff)) : s.even}
          </p>
        </div>
      ) : (
        <p className="text-sm text-red-600 mt-6">{s.invalid}</p>
      )}
    </div>
  );
}
