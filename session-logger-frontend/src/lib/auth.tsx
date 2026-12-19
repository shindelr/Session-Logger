import { supabase } from "@/lib/supabase/client";

/** Signed-in user's access token. */
export const getAccessToken = async (): Promise<string | undefined> =>
  (await supabase.auth.getSession()).data.session?.access_token;
