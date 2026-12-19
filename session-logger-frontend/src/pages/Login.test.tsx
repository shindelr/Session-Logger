import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";
import { supabase } from "@/lib/supabase/client";
import Login from "./Login";

const credentials = { email: "surfer@example.com", password: "hang-ten-123" };

// Signs in with the typed credentials, then goes to the home page.
test("signing in goes to /", async () => {
  const signIn = vi
    .spyOn(supabase.auth, "signInWithPassword")
    .mockResolvedValue({ data: { user: null, session: null }, error: null } as never);
  vi.stubGlobal("location", { search: "", href: "" });
  const user = userEvent.setup();
  render(<Login />);

  await user.type(screen.getByLabelText(/email/i), credentials.email);
  await user.type(screen.getByLabelText(/password/i), credentials.password);
  await user.click(screen.getByRole("button", { name: "Sign in" }));

  expect(signIn).toHaveBeenCalledWith(credentials);
  await waitFor(() => expect(location.href).toBe("/"));
});
