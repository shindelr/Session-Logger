import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axios from "axios";
import { expect, test, vi } from "vitest";
import { supabase } from "@/lib/supabase/client";
import LogNewSession from "./LogNewSession";

const spot = { id: 7, spot_name: "Otter Rock" };
const session = { date: "2026-12-01", time_in: "08:30", time_out: "13:00", rating: 4 };

// Opens a time field and turns each wheel up from its first option.
async function pickTime(user: ReturnType<typeof userEvent.setup>, field: RegExp, turns: Record<string, string>) {
  await user.click(screen.getByRole("button", { name: field }));
  const picker = screen.getByRole("group", { name: field });
  for (const [wheel, keys] of Object.entries(turns)) {
    within(picker).getByRole("spinbutton", { name: wheel }).focus();
    await user.keyboard(`{Home}${keys}`);
  }
}

// Posts the filled-in form to the API with the user's token.
test("logs a session", async () => {
  vi.spyOn(window, "alert").mockImplementation(() => {});
  vi.spyOn(axios, "get").mockResolvedValue({ data: [spot] });
  vi.spyOn(supabase.auth, "getSession").mockResolvedValue({
    data: { session: { access_token: "test-token" } },
    error: null,
  } as never);
  const post = vi.spyOn(axios, "post").mockResolvedValue({ data: {} });
  const user = userEvent.setup();
  render(<LogNewSession />);

  await user.click(screen.getByRole("combobox", { name: /where'd ya surf/i }));
  await user.click(await screen.findByRole("option", { name: spot.spot_name }));
  await user.type(screen.getByLabelText(/what day/i), session.date);
  await pickTime(user, /get in/i, { Hours: "{ArrowUp>7}", Minutes: "{PageUp>6}", "AM or PM": "" });
  await pickTime(user, /get out/i, { Hours: "", Minutes: "", "AM or PM": "{End}" });
  await user.click(screen.getByRole("radio", { name: `${session.rating} stars` }));
  await user.click(screen.getByRole("button", { name: /submit/i }));

  expect(post).toHaveBeenCalledWith(
    "/api/sessions",
    { location_id: spot.id, ...session },
    { headers: { Authorization: "Bearer test-token" } },
  );
});

// Defaults to the last two hours, and closes a picker when another opens.
test("opens time pickers at default times", async () => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(2026, 11, 1, 14, 30));
  vi.spyOn(axios, "get").mockResolvedValue({ data: [spot] });
  const user = userEvent.setup();
  render(<LogNewSession />);
  const timeIn = screen.getByRole("button", { name: /get in/i });
  const timeOut = screen.getByRole("button", { name: /get out/i });

  await user.click(timeIn);
  expect(timeIn.textContent).toBe("12:30 PM");
  await user.click(timeOut);
  expect(timeOut.textContent).toBe("2:30 PM");
  expect(screen.queryByRole("group", { name: /get in/i })).toBeNull();
  await user.click(document.body);
  expect(screen.queryByRole("group", { name: /get out/i })).toBeNull();
  vi.useRealTimers();
});

// Tells the user when the spot list can't load.
test("shows an error when spots fail to load", async () => {
  vi.spyOn(axios, "get").mockRejectedValue(new Error("Network Error"));
  render(<LogNewSession />);

  expect((await screen.findByRole("alert")).textContent).toMatch(/couldn't load spots/i);
});
