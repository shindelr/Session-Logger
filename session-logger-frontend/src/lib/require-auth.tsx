import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router";
import { FORGOT_PASSWORD_PATH, LOG_SESSION_PATH, LOGIN_PATH, SIGN_UP_PATH } from "@/config/paths";
import { useSession } from "@/lib/auth";

/** Redirects based on sign-in state. */
export const RequireAuth = ({ children }: { children: ReactNode }) => {
  const session = useSession();
  const { pathname, search } = useLocation();

  if (pathname === FORGOT_PASSWORD_PATH) return children;
  // Invited users have no session yet, so the emailed token lets them in.
  if (pathname === SIGN_UP_PATH) {
    return new URLSearchParams(search).has("token_hash") ? children : <Navigate to={LOGIN_PATH} replace />;
  }
  if (session === undefined) return null;
  if (pathname === LOGIN_PATH) return session ? <Navigate to={LOG_SESSION_PATH} replace /> : children;
  return session ? children : <Navigate to={LOGIN_PATH} replace />;
};
