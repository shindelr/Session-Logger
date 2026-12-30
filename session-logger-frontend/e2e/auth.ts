import { execFileSync } from "node:child_process";
import { expect, type APIRequestContext, type Page } from "@playwright/test";
import { HOME_PATH, LOG_SESSION_PATH, LOGIN_PATH } from "../src/config/paths";

// Local Supabase only.
export const TEST_USER = { email: "e2e@example.com", password: "local-e2e-password" };

// Paths that need a signed-in user.
export const GUARDED_PATHS = [HOME_PATH, LOG_SESSION_PATH];

// Addresses and keys of local Supabase.
function supabaseStatus() {
  const status = execFileSync("npx", ["--yes", "supabase", "status", "-o", "json"], {
    cwd: new URL("../..", import.meta.url),
    encoding: "utf8",
  });
  return JSON.parse(status) as Record<"API_URL" | "PUBLISHABLE_KEY" | "SECRET_KEY" | "MAILPIT_URL", string>;
}

/** Email a new user an invitation, and return their ID, address and link. */
export async function invite(request: APIRequestContext) {
  const { API_URL, SECRET_KEY } = supabaseStatus();
  const email = `invite-${Date.now()}@example.com`;

  const sent = await request.post(`${API_URL}/auth/v1/invite`, {
    headers: { apikey: SECRET_KEY },
    data: { email },
  });
  expect(sent.status(), await sent.text()).toBe(200);

  const { id } = (await sent.json()) as { id: string };

  return { id, email, link: await emailedLink(request, email) };
}

/** The link in the newest email to an address. */
export async function emailedLink(request: APIRequestContext, email: string) {
  const { MAILPIT_URL } = supabaseStatus();
  const found = await request.get(`${MAILPIT_URL}/api/v1/search`, { params: { query: `to:${email}` } });
  const { messages } = (await found.json()) as { messages: { ID: string }[] };
  const message = await request.get(`${MAILPIT_URL}/api/v1/message/${messages[0].ID}`);
  const { HTML } = (await message.json()) as { HTML: string };
  const link = HTML.match(/href="([^"]+)"/)![1].replaceAll("&amp;", "&");
  return link;
}

/** Remove a user from local Auth. */
export async function deleteUser(request: APIRequestContext, id: string) {
  const { API_URL, SECRET_KEY } = supabaseStatus();
  const response = await request.delete(`${API_URL}/auth/v1/admin/users/${id}`, { headers: { apikey: SECRET_KEY } });
  expect(response.status(), await response.text()).toBe(200);
}

/** Try to sign up directly through the public API. */
export async function signUp(request: APIRequestContext, email: string) {
  const { API_URL, PUBLISHABLE_KEY } = supabaseStatus();
  return request.post(`${API_URL}/auth/v1/signup`, {
    headers: { apikey: PUBLISHABLE_KEY },
    data: { email, password: "uninvited-password" },
  });
}

/** Log the test user in to local Supabase. */
export async function logIn(request: APIRequestContext): Promise<{ token: string; userId: string }> {
  const { API_URL, PUBLISHABLE_KEY } = supabaseStatus();

  const response = await request.post(`${API_URL}/auth/v1/token?grant_type=password`, {
    headers: { apikey: PUBLISHABLE_KEY },
    data: TEST_USER,
  });
  expect(response.status(), await response.text()).toBe(200);
  const { access_token, user } = (await response.json()) as { access_token: string; user: { id: string } };
  return { token: access_token, userId: user.id };
}

/** Sign a user, by default the test user, in through the UI. */
export async function signIn(page: Page, user = TEST_USER) {
  await page.goto(LOGIN_PATH);
  await page.getByLabel(/email/i).fill(user.email);
  await page.getByLabel(/password/i).fill(user.password);
  await page.getByRole("button", { name: "Sign in" }).click();
}
