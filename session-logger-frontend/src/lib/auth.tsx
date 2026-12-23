import type { Session } from "@supabase/supabase-js";
import { useEffect, useState, type ReactNode } from "react";
import { Navigate, useLocation } from "react-router";
import { FORGOT_PASSWORD_PATH, LOG_SESSION_PATH, LOGIN_PATH, SIGN_UP_PATH } from "@/config/paths";
import { supabase } from "@/lib/supabase/client";

/** Signed-in user's access token. */
// eslint-disable-next-line react-refresh/only-export-components -- auth lives in one file
export const getAccessToken = async (): Promise<string | undefined> =>
  (await supabase.auth.getSession()).data.session?.access_token;

/** Redirects based on sign-in state. */
export const RequireAuth = ({ children }: { children: ReactNode }) => {
  // undefined until Supabase has read the stored session.
  const [session, setSession] = useState<Session | null>();
  const { pathname, search } = useLocation();

  useEffect(() => {
    const { data } = supabase.auth.onAuthStateChange((_event, next) => setSession(next));
    return () => data.subscription.unsubscribe();
  }, []);

  if (pathname === FORGOT_PASSWORD_PATH) return children;
  // Invited users have no session yet, so the emailed token lets them in.
  if (pathname === SIGN_UP_PATH) {
    return new URLSearchParams(search).has("token_hash") ? children : <Navigate to={LOGIN_PATH} replace />;
  }
  if (session === undefined) return null;
  if (pathname === LOGIN_PATH) return session ? <Navigate to={LOG_SESSION_PATH} replace /> : children;
  return session ? children : <Navigate to={LOGIN_PATH} replace />;
};
