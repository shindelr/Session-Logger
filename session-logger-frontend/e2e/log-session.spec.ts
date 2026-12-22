import { expect, test, type Page } from "@playwright/test";
import { LOG_SESSION_PATH, LOGIN_PATH } from "../src/config/paths";
import { GUARDED_PATHS, logIn, TEST_USER } from "./auth";

// Opens a time field and turns each wheel up from its first option.
async function pickTime(page: Page, field: RegExp, turns: Record<string, string[]>) {
  await page.getByRole("button", { name: field }).click();
  const picker = page.getByRole("group", { name: field });
  for (const [wheel, keys] of Object.entries(turns)) {
    for (const key of ["Home", ...keys]) {
      await picker.getByRole("spinbutton", { name: wheel }).press(key);
    }
  }
  await page.keyboard.press("Escape");
}

// Signs the test user in through the UI.
async function signIn(page: Page) {
  await page.goto(LOGIN_PATH);
  await page.getByLabel(/email/i).fill(TEST_USER.email);
  await page.getByLabel(/password/i).fill(TEST_USER.password);
  await page.getByRole("button", { name: "Sign in" }).click();
}

// Signed-out visitors land on the login page.
test("redirects to login when signed out", async ({ page }) => {
  for (const path of GUARDED_PATHS) {
    await page.goto(path);
    await expect(page).toHaveURL(LOGIN_PATH);
  }
});

// The session survives opening each page and reloading it.
test("shows the log page when signed in", async ({ page }) => {
  await signIn(page);
  await expect(page).toHaveURL(LOG_SESSION_PATH);

  for (const path of GUARDED_PATHS) {
    await page.goto(path);
    await page.reload();
    await expect(page).toHaveURL(LOG_SESSION_PATH);
    await expect(page.getByText("Log a session")).toBeVisible();
  }
});

// Signed-in users skip the login page.
test("redirects from login when signed in", async ({ page }) => {
  await signIn(page);
  await expect(page).toHaveURL(LOG_SESSION_PATH);

  await page.goto(LOGIN_PATH);
  await expect(page).toHaveURL(LOG_SESSION_PATH);
  await expect(page.getByText("Log a session")).toBeVisible();
});

// Signed-out visitors can use the login page.
test("stays on login when signed out", async ({ page }) => {
  await page.goto(LOGIN_PATH);

  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  await expect(page).toHaveURL(LOGIN_PATH);
});

// Signs in through the UI, then logs a session through the real API, database and Supabase Auth.
test("logs a session", async ({ page, request }) => {
  const { userId } = await logIn(request);
  page.on("dialog", (dialog) => dialog.accept());
  await signIn(page);
  await expect(page).toHaveURL(LOG_SESSION_PATH);
  await expect(page.getByText("Log a session")).toBeVisible();

  await page.getByRole("combobox", { name: /where'd ya surf/i }).click();
  await page.getByRole("option", { name: "Otter Rock" }).click();
  // The 1st of this month is never in the future.
  await page.getByRole("button", { name: /what day/i }).click();
  await page.getByRole("button", { name: / 1st, / }).first().click();
  await page.keyboard.press("Escape");
  await pickTime(page, /get in/i, { Hours: Array(7).fill("ArrowUp"), Minutes: Array(6).fill("PageUp"), "AM or PM": [] });
  await pickTime(page, /get out/i, { Hours: Array(9).fill("ArrowUp"), Minutes: [], "AM or PM": [] });
  await page.getByRole("radio", { name: "4 stars" }).click();

  const saved = page.waitForResponse("**/api/sessions");
  await page.getByRole("button", { name: /submit/i }).click();

  const response = await saved;
  expect(response.status()).toBe(201);
  expect(await response.json()).toMatchObject({ id: expect.any(Number), rating: 4, user_id: userId });
});
