import { expect, test } from "@playwright/test";
import { LOG_SESSION_PATH, LOGIN_PATH } from "../src/config/paths";
import { signIn } from "./auth";

// Signing out lands on login, and guarded pages stay closed.
test("signs out to the login page", async ({ page }) => {
  await signIn(page);
  await expect(page).toHaveURL(LOG_SESSION_PATH);

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(LOGIN_PATH);

  await page.goto(LOG_SESSION_PATH);
  await expect(page).toHaveURL(LOGIN_PATH);
});

// Signed-out visitors see no sign out button.
test("hides sign out when signed out", async ({ page }) => {
  await page.goto(LOGIN_PATH);

  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Sign out" })).toHaveCount(0);
});
