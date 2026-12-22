// Public Supabase settings for accounts (shared with Anime Party: one "Party" account works on both sites).
// The publishable key is meant to be in the page; row-level security rules in the database decide what each signed-in player may read and write.
window.AP_SUPABASE = { url: "https://gundcfofsoabntdmbwiv.supabase.co", key: "sb_publishable_oU3N3utxmXIlnns62vd2Bg_prus29PN" };
// Accounts stay switched off until the database has Petri Party's tables (supabase/petri.sql).
window.PP_ACCOUNTS = false;
