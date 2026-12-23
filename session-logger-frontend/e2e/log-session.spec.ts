import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import { FORGOT_PASSWORD_PATH, LOG_SESSION_PATH, LOGIN_PATH, SIGN_UP_PATH } from "../src/config/paths";
import { deleteUser, emailedLink, GUARDED_PATHS, invite, logIn, signUp, TEST_USER } from "./auth";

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

// Signs a user, by default the test user, in through the UI.
async function signIn(page: Page, user = TEST_USER) {
  await page.goto(LOGIN_PATH);
  await page.getByLabel(/email/i).fill(user.email);
  await page.getByLabel(/password/i).fill(user.password);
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

const invitedIds: string[] = [];

test.afterEach(async ({ request }) => {
  for (const id of invitedIds.splice(0)) await deleteUser(request, id);
});

// Opens the emailed invitation link on the test app, whose port differs from the Site URL.
async function openInvite(page: Page, request: APIRequestContext) {
  const { id, email, link } = await invite(request);
  invitedIds.push(id);
  const { pathname, search } = new URL(link);
  await page.goto(pathname + search);
  return email;
}

// The invitation link lands on the create account page.
test("opens the create account page from an invitation", async ({ page, request }) => {
  await openInvite(page, request);

  await expect(page).toHaveURL(new RegExp(`${SIGN_UP_PATH}\\?token_hash=`));
  await expect(page.getByRole("button", { name: "Create account" })).toBeVisible();
});

// Fills the new password twice, submits, and accepts the notice that leads to login.
async function setPassword(page: Page, password: string, button: string, message: RegExp) {
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByLabel("Confirm password").fill(password);
  const notice = page.waitForEvent("dialog");
  // Not awaited: the click waits on the dialog, which is accepted below.
  const submitted = page.getByRole("button", { name: button }).click();
  const dialog = await notice;
  expect(dialog.message()).toMatch(message);
  await dialog.accept();
  await submitted;
  await expect(page).toHaveURL(LOGIN_PATH);
}

// A new account can be created, then used to log in.
test("creates an account and logs in with it", async ({ page, request }) => {
  const email = await openInvite(page, request);
  const password = "new-account-password";

  await setPassword(page, password, "Create account", /account created/i);

  await signIn(page, { email, password });
  await expect(page).toHaveURL(LOG_SESSION_PATH);
});

// A forgotten password is replaced through an emailed link.
test("changes a forgotten password", async ({ page, request }) => {
  const email = await openInvite(page, request);
  await setPassword(page, "forgotten-password", "Create account", /account created/i);

  await page.getByRole("link", { name: /forgot your password/i }).click();
  await expect(page).toHaveURL(FORGOT_PASSWORD_PATH);
  await page.getByLabel(/email/i).fill(email);
  await page.getByRole("button", { name: "Send reset link" }).click();
  await expect(page.getByText(/check your email/i)).toBeVisible();

  const { pathname, search } = new URL(await emailedLink(request, email));
  expect(pathname).toBe(SIGN_UP_PATH);
  await page.goto(pathname + search);
  const password = "changed-password";
  await setPassword(page, password, "Change password", /password changed/i);

  await signIn(page, { email, password });
  await expect(page).toHaveURL(LOG_SESSION_PATH);
});

// Accounts come from invitations only.
test("rejects sign-up through the API", async ({ request }) => {
  const response = await signUp(request, `uninvited-${Date.now()}@example.com`);
  const body = await response.json();
  if (response.ok()) invitedIds.push(body.user.id);

  expect(body).toMatchObject({ error_code: "signup_disabled" });
});
