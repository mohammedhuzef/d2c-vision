import { createClient } from '@supabase/supabase-js';

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL || '';
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY || '';

if (!supabaseUrl || !supabaseAnonKey) {
  console.warn(
    '[SupabaseClient] Warning: VITE_SUPABASE_URL or VITE_SUPABASE_ANON_KEY is not defined in frontend/.env'
  );
}

/**
 * Supabase client initialized exclusively with the public anon key.
 * Never use the secret service_role key in client-side code.
 */
export const supabase = createClient(supabaseUrl, supabaseAnonKey, {
  auth: {
    persistSession: true,
    autoRefreshToken: true,
    detectSessionInUrl: true,
    storage: window.localStorage,
  },
});

/**
 * Returns the active user's Supabase JWT access token if signed in and email is verified.
 * Unverified users must not call the FastAPI backend.
 */
export async function getAccessToken(): Promise<string | null> {
  try {
    const { data: { session } } = await supabase.auth.getSession();
    if (!session || !session.user) return null;

    // Ensure email is verified before sending bearer token to backend
    const isEmailVerified = !!(session.user.email_confirmed_at || session.user.confirmed_at);
    if (!isEmailVerified) {
      return null;
    }

    return session?.access_token || null;
  } catch {
    return null;
  }
}
