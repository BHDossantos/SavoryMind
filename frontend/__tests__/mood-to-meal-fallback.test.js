import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import MoodToMealPage from "../src/pages/discover/mood";
import { api } from "../src/services/api";

jest.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key) => key, i18n: { language: "en" } }),
}));
jest.mock("../src/services/api", () => ({ api: { moodToMeal: jest.fn() } }));
jest.mock("../src/lib/analytics", () => ({ track: jest.fn() }));

test("a demo response does not mislead the guest and the same answers can be retried", async () => {
  api.moodToMeal
    .mockResolvedValueOnce({ source: "stub", recommendation: { dish: "Demo cacio e pepe", share_title: "Demo result" }, restaurants: [{ slug: "demo", restaurant_name: "Demo restaurant" }] })
    .mockResolvedValueOnce({ source: "ai", recommendation: { dish: "Real result dish", share_title: "Generated result" }, restaurants: [] });

  render(<MoodToMealPage />);
  for (const name of [/moodPage.moodCozy/, /moodPage.expFast/, /moodPage.budgetMid/, /moodPage.dietVegan/, /moodPage.continue/, /moodPage.atHome/, /moodPage.tellMe/]) {
    fireEvent.click(screen.getByRole("button", { name }));
  }
  expect(await screen.findByRole("alert")).toHaveTextContent("moodPage.errGeneric");
  expect(screen.queryByText("Demo cacio e pepe")).not.toBeInTheDocument();
  expect(screen.queryByText("Demo restaurant")).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /moodPage.share/ })).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /moodPage.tellMe/ }));
  expect(await screen.findByText("Real result dish")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /moodPage.share/ })).toBeInTheDocument();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  expect(api.moodToMeal).toHaveBeenCalledTimes(2);
  expect(api.moodToMeal.mock.calls[0][0]).toMatchObject({ at_home: true, dietary: ["vegan"] });
  expect(api.moodToMeal.mock.calls[1][0]).toEqual(api.moodToMeal.mock.calls[0][0]);
});
