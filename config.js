// Public Supabase settings for accounts (shared with Anime Party: one "Party" account works on both sites).
// The publishable key is meant to be in the page; row-level security rules in the database decide what each signed-in player may read and write.
window.AP_SUPABASE = { url: "https://gundcfofsoabntdmbwiv.supabase.co", key: "sb_publishable_oU3N3utxmXIlnns62vd2Bg_prus29PN" };
// Accounts need the database changes in supabase/petri.sql (applied Dec 22, 2026).
window.PP_ACCOUNTS = true;
// Google sign-in button (Google Identity Services). Public client ID; Google only accepts it on the site's listed origins.
window.AP_GOOGLE_CLIENT = "494505091051-vlcfturnto269gv2rr2km2hauv33oe8r.apps.googleusercontent.com";
