import { execFileSync } from "node:child_process";
import { expect, type APIRequestContext } from "@playwright/test";

// Local Supabase only.
export const TEST_USER = { email: "e2e@example.com", password: "local-e2e-password" };

/** Log the test user in to local Supabase. */
export async function accessToken(request: APIRequestContext): Promise<string> {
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
  return ((await response.json()) as { access_token: string }).access_token;
}
