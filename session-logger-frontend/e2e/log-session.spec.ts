import { expect, test } from "@playwright/test";

// Logs a session through the real API and database.
test("logs a session", async ({ page }) => {
  page.on("dialog", (dialog) => dialog.accept());
  await page.goto("/");

  await page.getByRole("combobox", { name: /where'd ya surf/i }).click();
  await page.getByRole("option").first().click();
  await page.getByLabel(/what day/i).fill("2026-12-01");
  await page.getByLabel(/get in/i).fill("08:30");
  await page.getByLabel(/get out/i).fill("10:00");
  await page.getByRole("radio", { name: "4 stars" }).click();

  const saved = page.waitForResponse("**/api/sessions");
  await page.getByRole("button", { name: /submit/i }).click();

  const response = await saved;
  expect(response.status()).toBe(201);
  expect(await response.json()).toMatchObject({ id: expect.any(Number), rating: 4 });
});
