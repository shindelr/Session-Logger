import { expect, test } from "@playwright/test";
import { logIn, TEST_USER } from "./auth";

// Signs in through the UI, then logs a session through the real API, database and Supabase Auth.
test("logs a session", async ({ page, request }) => {
  const { userId } = await logIn(request);
  page.on("dialog", (dialog) => dialog.accept());
  await page.goto("/auth/login");

  await page.getByLabel(/email/i).fill(TEST_USER.email);
  await page.getByLabel(/password/i).fill(TEST_USER.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/log-new-session$/);
  await expect(page.getByText("Log a session")).toBeVisible();

  await page.getByRole("combobox", { name: /where'd ya surf/i }).click();
  await page.getByRole("option", { name: "Otter Rock" }).click();
  await page.getByLabel(/what day/i).fill("2026-12-01");
  await page.getByLabel(/get in/i).fill("08:30");
  await page.getByLabel(/get out/i).fill("10:00");
  await page.getByRole("radio", { name: "4 stars" }).click();

  const saved = page.waitForResponse("**/api/sessions");
  await page.getByRole("button", { name: /submit/i }).click();

  const response = await saved;
  expect(response.status()).toBe(201);
  expect(await response.json()).toMatchObject({ id: expect.any(Number), rating: 4, user_id: userId });
});
