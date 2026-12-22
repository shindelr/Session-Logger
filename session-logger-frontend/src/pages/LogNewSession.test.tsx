import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import axios from "axios";
import { afterEach, expect, test, vi } from "vitest";
import { supabase } from "@/lib/supabase/client";
import LogNewSession from "./LogNewSession";

const spot = { id: 7, spot_name: "Otter Rock" };
const session = { date: "2026-12-05", time_in: "08:30", time_out: "13:00", rating: 4 };

afterEach(() => {
  vi.useRealTimers();
});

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
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(2026, 11, 1, 14, 30));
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
  await user.click(screen.getByRole("button", { name: /what day/i }));
  await user.click(screen.getByRole("button", { name: /December 5th, 2026/ }));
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
});

// Defaults to today, and closes the calendar on a tap elsewhere.
test("opens the date picker on today", async () => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(2026, 11, 1, 14, 30));
  vi.spyOn(axios, "get").mockResolvedValue({ data: [spot] });
  const user = userEvent.setup();
  render(<LogNewSession />);
  const date = screen.getByRole("button", { name: /what day/i });

  expect(date.textContent).toBe("December 1st, 2026");
  await user.click(date);
  expect(screen.getByRole("grid")).toBeTruthy();
  await user.click(document.body);
  expect(screen.queryByRole("grid")).toBeNull();
});

// Flips AM/PM when the hours scroll between 11 and 12.
test("rolls the hours over into the next period", async () => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(2026, 11, 1, 14, 30));
  vi.spyOn(axios, "get").mockResolvedValue({ data: [spot] });
  const user = userEvent.setup();
  render(<LogNewSession />);
  const timeIn = screen.getByRole("button", { name: /get in/i });

  await user.click(timeIn);
  screen.getByRole("spinbutton", { name: "Hours" }).focus();
  await user.keyboard("{ArrowDown}");
  expect(timeIn.textContent).toBe("11:30 AM");
  await user.keyboard("{ArrowUp}");
  expect(timeIn.textContent).toBe("12:30 PM");
});

// Flips AM/PM mid-scroll, before the wheel comes to rest.
test("flips the period while scrolling", async () => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(2026, 11, 1, 14, 30));
  vi.spyOn(axios, "get").mockResolvedValue({ data: [spot] });
  const user = userEvent.setup();
  render(<LogNewSession />);
  const timeIn = screen.getByRole("button", { name: /get in/i });
  const timeOut = screen.getByRole("button", { name: /get out/i });

  await user.click(timeIn);
  const hours = screen.getByRole("spinbutton", { name: "Hours" });
  // One row is 90px of wheel travel. Asserting at once beats the settle delay.
  fireEvent.wheel(hours, { deltaY: -90 });
  expect(timeIn.textContent).toBe("11:30 AM");
  expect(timeOut.textContent).toBe("1:30 PM");
  fireEvent.wheel(hours, { deltaY: 90 });
  expect(timeIn.textContent).toBe("12:30 PM");
});

// Get out stays two hours after get in until the user sets it.
test("defaults get out to two hours after get in", async () => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(2026, 11, 1, 10, 30));
  vi.spyOn(axios, "get").mockResolvedValue({ data: [spot] });
  const user = userEvent.setup();
  render(<LogNewSession />);
  const timeOut = screen.getByRole("button", { name: /get out/i });

  await pickTime(user, /get in/i, { Hours: "{ArrowUp>7}", Minutes: "{PageUp>8}", "AM or PM": "" });
  expect(timeOut.textContent).toBe("10:40 AM");
  await pickTime(user, /get out/i, { Hours: "{ArrowUp>8}" });
  expect(timeOut.textContent).toBe("9:40 AM");
  await pickTime(user, /get in/i, { Hours: "{ArrowUp>5}" });
  expect(timeOut.textContent).toBe("9:40 AM");
});

// Tells the user when the spot list can't load.
test("shows an error when spots fail to load", async () => {
  vi.spyOn(axios, "get").mockRejectedValue(new Error("Network Error"));
  render(<LogNewSession />);

  expect((await screen.findByRole("alert")).textContent).toMatch(/couldn't load spots/i);
});
