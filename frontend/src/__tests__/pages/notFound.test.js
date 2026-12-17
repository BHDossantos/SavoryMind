/**
 * 404 page: a logged-out visitor gets a way back to the public home page,
 * not a sign-in form.
 */
import React from "react";
import { render, screen } from "@testing-library/react";
import NotFound from "../../pages/404";

const mockUseAuth = jest.fn();
jest.mock("../../context/AuthContext", () => ({ useAuth: () => mockUseAuth() }));

test("logged-out visitor is sent back to the home page", () => {
  mockUseAuth.mockReturnValue({ user: null });
  render(<NotFound />);
  expect(screen.getByRole("heading", { level: 1 })).toBeInTheDocument();
  expect(screen.getByRole("link")).toHaveAttribute("href", "/");
});

test("signed-in restaurant user is sent back to their dashboard", () => {
  mockUseAuth.mockReturnValue({ user: { account_type: "restaurant" } });
  render(<NotFound />);
  expect(screen.getByRole("link")).toHaveAttribute("href", "/dashboard");
});
