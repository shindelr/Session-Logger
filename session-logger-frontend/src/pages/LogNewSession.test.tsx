import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axios from "axios";
import { expect, test, vi } from "vitest";
import LogNewSession from "./LogNewSession";

const spot = { id: 7, spot_name: "Otter Rock" };
const session = { date: "2026-12-01", time_in: "08:30", time_out: "10:00", rating: 4 };

// Posts the filled-in form to the API.
test("logs a session", async () => {
  vi.spyOn(window, "alert").mockImplementation(() => {});
  vi.spyOn(axios, "get").mockResolvedValue({ data: [spot] });
  const post = vi.spyOn(axios, "post").mockResolvedValue({ data: {} });
  const user = userEvent.setup();
  render(<LogNewSession />);

  await user.click(screen.getByRole("combobox", { name: /where'd ya surf/i }));
  await user.click(await screen.findByRole("option", { name: spot.spot_name }));
  await user.type(screen.getByLabelText(/what day/i), session.date);
  await user.type(screen.getByLabelText(/get in/i), session.time_in);
  await user.type(screen.getByLabelText(/get out/i), session.time_out);
  await user.click(screen.getByRole("radio", { name: `${session.rating} stars` }));
  await user.click(screen.getByRole("button", { name: /submit/i }));

  expect(post).toHaveBeenCalledWith("/api/sessions", { location_id: spot.id, ...session });
});

// Tells the user when the spot list can't load.
test("shows an error when spots fail to load", async () => {
  vi.spyOn(axios, "get").mockRejectedValue(new Error("Network Error"));
  render(<LogNewSession />);

  expect((await screen.findByRole("alert")).textContent).toMatch(/couldn't load spots/i);
});
