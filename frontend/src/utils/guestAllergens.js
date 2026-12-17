/**
 * Extra "avoid" chips for the public guest meal pick (/discover/mood and
 * /discover/menu). The wedge pages already offer vegetarian, vegan,
 * gluten-free and no-alcohol; guests with a dairy or nut allergy had no
 * way to say so before getting a dish suggestion.
 *
 * The ids match the ones onboarding already renders (dairy_free,
 * nut_free), so a guest's choice carries over into the profile via
 * stashWedgeTaste/consumeWedgeTaste without any backend change. The
 * backend passes the dietary list straight into the recommendation
 * prompt, which already says to respect dietary restrictions strictly.
 *
 * Labels live here (not in the locale JSON files) so this feature does
 * not collide with other open changes to those files. Unknown languages
 * fall back to English.
 */

const LABELS = {
  dairy_free: {
    it: "Senza lattosio",
    en: "Dairy-free",
    es: "Sin lácteos",
    fr: "Sans lactose",
    pt: "Sem lacticínios",
  },
  nut_free: {
    it: "Senza frutta a guscio",
    en: "Nut-free",
    es: "Sin frutos secos",
    fr: "Sans fruits à coque",
    pt: "Sem frutos secos",
  },
};

// Shown under the chips: an AI pick is a suggestion, not an allergen
// declaration, so a guest with a serious allergy must still check with
// the restaurant.
const SAFETY_NOTE = {
  it: "Allergia grave? Conferma sempre gli ingredienti con il ristorante.",
  en: "Serious allergy? Always confirm the ingredients with the restaurant.",
  es: "¿Alergia grave? Confirma siempre los ingredientes con el restaurante.",
  fr: "Allergie sévère ? Vérifiez toujours les ingrédients avec le restaurant.",
  pt: "Alergia grave? Confirme sempre os ingredientes com o restaurante.",
};

export const GUEST_ALLERGEN_IDS = Object.keys(LABELS);

function baseLang(language) {
  return String(language || "en").toLowerCase().split("-")[0];
}

export function guestAllergenChips(language) {
  const lang = baseLang(language);
  return GUEST_ALLERGEN_IDS.map((id) => ({
    id,
    label: LABELS[id][lang] || LABELS[id].en,
  }));
}

export function allergenSafetyNote(language) {
  const lang = baseLang(language);
  return SAFETY_NOTE[lang] || SAFETY_NOTE.en;
}
