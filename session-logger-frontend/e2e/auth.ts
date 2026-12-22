import { execFileSync } from "node:child_process";
import { expect, type APIRequestContext } from "@playwright/test";
import { HOME_PATH, LOG_SESSION_PATH } from "../src/config/paths";

// Local Supabase only.
export const TEST_USER = { email: "e2e@example.com", password: "local-e2e-password" };

// Paths that need a signed-in user.
export const GUARDED_PATHS = [HOME_PATH, LOG_SESSION_PATH];

/** Log the test user in to local Supabase. */
export async function logIn(request: APIRequestContext): Promise<{ token: string; userId: string }> {
  const status = execFileSync("npx", ["--yes", "supabase", "status", "-o", "json"], {
    cwd: new URL("../..", import.meta.url),
    encoding: "utf8",
  });
  const { API_URL, PUBLISHABLE_KEY } = JSON.parse(status) as { API_URL: string; PUBLISHABLE_KEY: string };

  const response = await request.post(`${API_URL}/auth/v1/token?grant_type=password`, {
    headers: { apikey: PUBLISHABLE_KEY },
    data: TEST_USER,
  });
  expect(response.status(), await response.text()).toBe(200);
  const { access_token, user } = (await response.json()) as { access_token: string; user: { id: string } };
  return { token: access_token, userId: user.id };
}
