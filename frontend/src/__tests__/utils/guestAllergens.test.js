/**
 * guestAllergens: extra "avoid" chips on the public guest meal pick.
 * Pins down: ids match onboarding's, labels follow the language with an
 * English fallback, and the safety note is always present.
 */
import {
  GUEST_ALLERGEN_IDS,
  guestAllergenChips,
  allergenSafetyNote,
} from "../../utils/guestAllergens";

test("offers dairy-free and nut-free, using onboarding's ids", () => {
  expect(GUEST_ALLERGEN_IDS).toEqual(["dairy_free", "nut_free"]);
});

test("labels follow the visitor's language", () => {
  expect(guestAllergenChips("it").map((c) => c.label)).toEqual([
    "Senza lattosio",
    "Senza frutta a guscio",
  ]);
  expect(guestAllergenChips("en-GB").map((c) => c.label)).toEqual(["Dairy-free", "Nut-free"]);
});

test("unknown or missing language falls back to English", () => {
  expect(guestAllergenChips("de").map((c) => c.label)).toEqual(["Dairy-free", "Nut-free"]);
  expect(guestAllergenChips(undefined)[0]).toEqual({ id: "dairy_free", label: "Dairy-free" });
});

test("safety note is localised and never empty", () => {
  expect(allergenSafetyNote("it")).toMatch(/ristorante/);
  expect(allergenSafetyNote("xx")).toMatch(/restaurant/);
});
