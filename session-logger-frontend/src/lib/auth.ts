import type { Session } from "@supabase/supabase-js";
import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase/client";

/** Signed-in user's access token. */
export const getAccessToken = async (): Promise<string | undefined> =>
  (await supabase.auth.getSession()).data.session?.access_token;

/** Current session; undefined until Supabase has read the stored one. */
export const useSession = () => {
  const [session, setSession] = useState<Session | null>();
  useEffect(() => {
    const { data } = supabase.auth.onAuthStateChange((_event, next) => setSession(next));
    return () => data.subscription.unsubscribe();
  }, []);
  return session;
};

/** Ends the session; RequireAuth then redirects to login. */
export const signOut = () => supabase.auth.signOut();
